"""Compares Whisper model sizes and devices on the recorded sample questions and writes
docs/report/stt-eval.md.

    python -m scripts.stt_eval                        tiny, base, small, medium; GPU and CPU
    python -m scripts.stt_eval --models base small    fewer models
    python -m scripts.stt_eval --devices cpu          CPU only
    python -m scripts.stt_eval path/to/recordings --out other.md

The GPU is used only with `cuda: true` in config/config.yaml (that also loads the CUDA libraries).
Models download into the Hugging Face cache on first use (tiny 75 MB up to medium 1.5 GB).

Every recording goes through the service's own settings (services.stt.app.transcribe_audio). The
transcript is compared with the question written in samples/test-plan.md: word error rate ignoring
case, punctuation and "3" versus "three", and the key phrases the answer depends on (which computer,
which step, which value). On the first device, every model also gets harder audio (another recording
talking underneath, and white noise), and the service's model runs again without the course-term
prompt.

Your own recordings: put an audio file and a .txt file with the same name holding the question
(for example my-question.wav and my-question.txt) in the samples folder.
"""
from __future__ import annotations

import argparse
import gc
import platform
import re
import subprocess
import sys
import time
from dataclasses import dataclass
from importlib.metadata import version
from pathlib import Path

import numpy as np
from faster_whisper import WhisperModel
from faster_whisper.utils import download_model

from services.stt import app as stt

ROOT = Path(__file__).resolve().parents[1]
AUDIO_SUFFIXES = {".mp3", ".wav", ".webm", ".m4a", ".ogg", ".flac"}
COMPUTE_TYPES = {"cuda": "float16", "cpu": "int8"}
DEVICE_NAMES = {"cuda": "GPU", "cpu": "CPU"}
# Harder audio, tried on the first device: (label, kind, signal-to-noise ratio in dB)
CONDITIONS = [
    ("background speech, 10 dB", "speech", 10),
    ("background speech, 5 dB", "speech", 5),
    ("background speech, 0 dB", "speech", 0),
    ("white noise, 0 dB", "white", 0),
    ("white noise, -5 dB", "white", -5),
    ("white noise, -10 dB", "white", -10),
]

# recording -> (test cases, question from samples/test-plan.md, key phrases the answer depends on)
EXPECTED = {
    "tcp-connection.mp3": ("TC01", "What does computer A send to computer B in step three?",
                           ["computer a send to computer b", "step 3"]),
    "tcp-step2.mp3": ("TC02", "What does computer B send to computer A in step two?",
                      ["computer b send to computer a", "step 2"]),
    "tcp-termination.mp3": ("TC03", "What does computer B send to computer A in step three?",
                            ["computer b send to computer a", "step 3"]),
    "computer-system.mp3": ("TC06", "What connects the CPU to the memory?", ["cpu", "memory"]),
    "ice-cream-table.mp3": ("TC07", "What are the ice cream sales at 25.1 degrees Celsius?",
                            ["ice cream sales", "25 1", "celsius"]),
    "ghg-table.mp3": ("TC08", "According to the table, what were Canada's greenhouse gas emissions "
                              "in 1990?", ["canada", "greenhouse gas emissions", "1990"]),
    "ghg-chart.mp3": ("TC09", "What does the horizontal axis represent?", ["horizontal axis"]),
    "computer-lab.mp3": ("TC10, TC11", "Which website should you visit in step three?",
                         ["website", "step 3"]),
}
NUMBER_WORDS = {"one": "1", "two": "2", "three": "3", "four": "4", "five": "5"}


@dataclass
class Clip:
    name: str
    cases: str
    question: str
    key_phrases: list[str]
    samples: np.ndarray
    synthetic: bool  # carries ElevenLabs content credentials (made with text-to-speech)


@dataclass
class Run:
    label: str
    texts: dict[str, str]
    ms: dict[str, int]
    load_s: float | None = None


# ------------------------------------------------------------------ scoring

def words(text: str) -> list[str]:
    return [NUMBER_WORDS.get(w, w) for w in re.findall(r"[a-z0-9]+", text.lower())]


def word_errors(ref: list[str], hyp: list[str]) -> int:
    """Word-level edit distance: words substituted, missing or added."""
    row = list(range(len(hyp) + 1))
    for i, r in enumerate(ref, 1):
        diag, row[0] = row[0], i
        for j, h in enumerate(hyp, 1):
            cur = min(row[j] + 1, row[j - 1] + 1, diag + (r != h))
            diag, row[j] = row[j], cur
    return row[-1]


def has_phrase(heard: list[str], phrase: str) -> bool:
    p = words(phrase)
    return any(heard[i:i + len(p)] == p for i in range(len(heard) - len(p) + 1))


def score(clips: list[Clip], run: Run) -> dict:
    errors = ref_words = exact = keys = keys_total = 0
    for c in clips:
        ref, hyp = words(c.question), words(run.texts[c.name])
        e = word_errors(ref, hyp)
        errors += e
        ref_words += len(ref)
        exact += e == 0
        keys += sum(has_phrase(hyp, k) for k in c.key_phrases)
        keys_total += len(c.key_phrases)
    ms = list(run.ms.values())
    return {"wer": f"{100 * errors / ref_words:.1f}%", "exact": f"{exact}/{len(clips)}",
            "keys": f"{keys}/{keys_total}", "mean_ms": round(sum(ms) / len(ms)), "max_ms": max(ms)}


# ------------------------------------------------------------------ running Whisper

def load_clips(folder: Path) -> list[Clip]:
    clips = []
    for f in sorted(folder.iterdir()):
        if f.suffix.lower() not in AUDIO_SUFFIXES:
            continue
        if f.name in EXPECTED:
            cases, question, keys = EXPECTED[f.name]
        elif f.with_suffix(".txt").exists():
            cases, question, keys = "own", f.with_suffix(".txt").read_text(encoding="utf-8").strip(), []
        else:
            continue
        data = f.read_bytes()
        clips.append(Clip(f.name, cases, question, keys, stt.read_audio(data), b"Eleven Labs" in data))
    return clips


def mix(samples: np.ndarray, noise: np.ndarray, snr_db: float) -> np.ndarray:
    """Adds `noise` at a signal-to-noise ratio measured over the whole recording."""
    gain = np.sqrt(np.mean(samples ** 2) / (np.mean(noise ** 2) * 10 ** (snr_db / 10)))
    return (samples + gain * noise).astype(np.float32)


def degrade(clips: list[Clip], i: int, kind: str, snr_db: float) -> np.ndarray:
    s = clips[i].samples
    if kind == "white":
        return mix(s, np.random.default_rng(i).normal(0, 1, len(s)), snr_db)
    # other recordings played underneath, like someone asking a different question nearby
    others = [clips[(i + k) % len(clips)].samples for k in range(1, len(clips))]
    return mix(s, np.resize(np.concatenate(others), len(s)), snr_db)


def transcribe_all(model: WhisperModel, clips: list[Clip], label: str,
                   prompt: str | None = stt.INITIAL_PROMPT, condition: tuple | None = None) -> Run:
    run = Run(label, {}, {})
    for i, c in enumerate(clips):
        audio = c.samples if condition is None else degrade(clips, i, condition[1], condition[2])
        start = time.perf_counter()
        run.texts[c.name] = stt.transcribe_audio(model, audio, initial_prompt=prompt)
        run.ms[c.name] = round((time.perf_counter() - start) * 1000)
    s = score(clips, run)
    print(f"  {label:<48} WER {s['wer']:>6}  exact {s['exact']:>5}  key phrases {s['keys']:>5}  "
          f"{s['mean_ms']:>5} ms per question", flush=True)
    return run


def load_model(size: str, device: str, warm_up: np.ndarray) -> tuple[WhisperModel, float]:
    path = download_model(size)  # outside the timing: a download is not load time
    start = time.perf_counter()
    model = WhisperModel(path, device=device, compute_type=COMPUTE_TYPES[device])
    load_s = time.perf_counter() - start
    stt.transcribe_audio(model, warm_up)  # first run loads the CUDA libraries and the voice filter
    return model, load_s


# ------------------------------------------------------------------ report

def gpu_name() -> str:
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"],
                             capture_output=True, text=True, timeout=10)
        return out.stdout.strip().splitlines()[0]
    except (OSError, subprocess.SubprocessError, IndexError):
        return "NVIDIA GPU"


def cpu_name() -> str:
    if sys.platform == "win32":
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                                r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
                return winreg.QueryValueEx(key, "ProcessorNameString")[0].strip()
        except OSError:
            pass
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or "unknown CPU"


def cell(text: str) -> str:
    return " ".join(text.split()).replace("|", "\\|") or "(nothing)"


def result(clips: list[Clip], run: Run) -> str:
    s = score(clips, run)
    return f"{s['wer']} ({s['keys']})"


def report(clips: list[Clip], clean: list[Run], conditions: list[tuple],
           harder: dict[tuple[str, str], Run], prompt_off: dict[str, Run],
           devices: list[str], models: list[str]) -> list[str]:
    """clean: every model on every device. harder: (condition, model) -> run on the first device.
    prompt_off: "clean" or a condition -> run of the service's model without the prompt."""
    audio_s = sum(len(c.samples) for c in clips) / stt.SAMPLE_RATE
    hardware = []
    if "cuda" in devices:
        hardware.append(f"GPU: {gpu_name()} (float16)")
    if "cpu" in devices:
        hardware.append(f"CPU: {cpu_name()} (int8)")
    synthetic = sum(c.synthetic for c in clips)
    first = DEVICE_NAMES[devices[0]]
    service = f"{stt.MODEL_SIZE}, {DEVICE_NAMES[stt.DEVICE]}"
    by_label = {r.label: r for r in clean}

    lines = [
        "# Speech-to-text evaluation (M2)", "",
        f"faster-whisper {version('faster-whisper')} on {len(clips)} recorded questions "
        f"({audio_s:.0f} s of audio). {'. '.join(hardware)}. Generated by `python -m scripts.stt_eval`.", "",
        "Each recording goes through the service's own settings: English, voice filter, course-term "
        "prompt. **WER** (word error rate) = words wrong, missing or added, divided by the words in the "
        "question from `samples/test-plan.md`, ignoring case, punctuation and \"3\" versus \"three\". "
        "**Exact** = transcripts with no word errors. **Key phrases** = the parts the answer depends "
        "on: which computer sends to which, the step number, the value asked about. **Per question** = "
        "mean time to transcribe one recording, after a warm-up run. **Load** = time to load the model "
        "from disk (the service does this once, at startup).", "",
    ]
    if synthetic:
        lines += [
            f"**Limit:** {synthetic} of the {len(clips)} recordings carry ElevenLabs content credentials "
            "(C2PA), so they were made with text-to-speech: one clear voice and no room noise. A question "
            "spoken into a laptop microphone in a lab is harder; the harder-audio section below adds "
            "noise and a second voice to see how each model copes.", "",
        ]

    lines += ["## Model size and device (clean recordings)", "",
              "| Model | Device | Load (s) | Per question (ms) | Slowest (ms) | WER | Exact | Key phrases |",
              "|---|---|---|---|---|---|---|---|"]
    for run in clean:
        s = score(clips, run)
        size, device = run.label.split(", ")
        name = f"**{size}** (service)" if run.label == service else size
        lines.append(f"| {name} | {device} | {run.load_s:.1f} | {s['mean_ms']} | {s['max_ms']} | "
                     f"{s['wer']} | {s['exact']} | {s['keys']} |")
    lines.append("")

    if harder:
        lines += [f"## Harder audio ({first})", "",
                  "Each cell is the WER, with the key phrases heard correctly in brackets. *Background "
                  "speech* plays the other sample recordings underneath, like another student asking "
                  "something nearby; *white noise* is a steady hiss. The dB value is how much louder the "
                  "question is than the noise: 10 dB = noise clearly quieter, 0 dB = both equally loud, "
                  "-10 dB = noise louder. WER can pass 100% when Whisper adds words that were not said.", "",
                  "| Audio | " + " | ".join(models) + " |", "|---|" + "---|" * len(models),
                  "| clean | " + " | ".join(result(clips, by_label[f"{m}, {first}"]) for m in models) + " |"]
        for label, _, _ in conditions:
            lines.append(f"| {label} | " + " | ".join(result(clips, harder[(label, m)]) for m in models) + " |")
        lines.append("")

    if prompt_off:
        lines += [f"## Course-term prompt ({stt.MODEL_SIZE}, {first})", "",
                  "The service gives Whisper a short list of course terms (SYN, ACK, FIN, CPU, "
                  "Brightspace...) so it leans toward those spellings. Same cells as above.", "",
                  "| Audio | Prompt on (service) | Prompt off |", "|---|---|---|",
                  f"| clean | {result(clips, by_label[f'{stt.MODEL_SIZE}, {first}'])} | "
                  f"{result(clips, prompt_off['clean'])} |"]
        for label, _, _ in conditions:
            lines.append(f"| {label} | {result(clips, harder[(label, stt.MODEL_SIZE)])} | "
                         f"{result(clips, prompt_off[label])} |")
        lines.append("")

    shown = [r for r in clean if r.label.endswith(first)]
    lines += [f"## Transcripts (clean recordings, {first})", "",
              "\"exact\" = no word errors (case, punctuation and \"3\" versus \"three\" ignored).", "",
              "| Recording | Test cases | Question | " + " | ".join(r.label.split(", ")[0] for r in shown) + " |",
              "|---|---|---|" + "---|" * len(shown)]
    for c in clips:
        cells = ["exact" if word_errors(words(c.question), words(r.texts[c.name])) == 0
                 else cell(r.texts[c.name]) for r in shown]
        lines.append(f"| `{c.name}` | {c.cases} | {c.question} | " + " | ".join(cells) + " |")
    lines.append("")

    checked = [(r.label, r) for r in clean]
    checked += [(f"{stt.MODEL_SIZE}, {first}, {label}", harder[(label, stt.MODEL_SIZE)])
                for label, _, _ in conditions if (label, stt.MODEL_SIZE) in harder]
    mistakes = []
    for label, run in checked:
        for c in clips:
            heard = words(run.texts[c.name])
            errors = word_errors(words(c.question), heard)
            if errors:
                lost = [k for k in c.key_phrases if not has_phrase(heard, k)]
                mistakes.append(f"| {label} | `{c.name}` | {cell(run.texts[c.name])} | {errors} | "
                                f"{', '.join(lost) or 'none'} |")
    lines += [f"## Every transcript with a word error (clean runs, and {stt.MODEL_SIZE} on harder audio)", ""]
    if mistakes:
        lines += ["| Run | Recording | Heard | Word errors | Key phrases lost |", "|---|---|---|---|---|",
                  *mistakes]
    else:
        lines.append("None.")
    lines.append("")
    return lines


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("samples", nargs="?", default=str(ROOT / "samples"))
    p.add_argument("--models", nargs="+", default=["tiny", "base", "small", "medium"])
    p.add_argument("--devices", nargs="+", choices=["cuda", "cpu"],
                   default=["cuda", "cpu"] if stt.cfg["cuda"] else ["cpu"])
    p.add_argument("--out", default=str(ROOT / "docs" / "report" / "stt-eval.md"))
    args = p.parse_args()
    if "cuda" in args.devices and not stt.cfg["cuda"]:
        sys.exit("The GPU needs `cuda: true` in config/config.yaml (that also loads the CUDA libraries).")
    clips = load_clips(Path(args.samples))
    if not clips:
        sys.exit(f"No recordings with a known question in {args.samples}.")
    # background speech needs a second recording
    conditions = [c for c in CONDITIONS if c[1] != "speech" or len(clips) > 1]
    print(f"{len(clips)} recordings, models {', '.join(args.models)}, devices {', '.join(args.devices)}")

    clean: list[Run] = []
    harder: dict[tuple[str, str], Run] = {}
    prompt_off: dict[str, Run] = {}
    for device in args.devices:
        # an untimed first load, so the first model's load time does not include starting CUDA
        model, _ = load_model(args.models[0], device, clips[0].samples)
        del model
        gc.collect()
        for size in args.models:
            label = f"{size}, {DEVICE_NAMES[device]}"
            model, load_s = load_model(size, device, clips[0].samples)
            run = transcribe_all(model, clips, label)
            run.load_s = load_s
            clean.append(run)
            if device == args.devices[0]:  # harder audio on the first device only
                for cond in conditions:
                    harder[(cond[0], size)] = transcribe_all(model, clips, f"{label}, {cond[0]}",
                                                             condition=cond)
                if size == stt.MODEL_SIZE:
                    prompt_off["clean"] = transcribe_all(model, clips, f"{label}, prompt off", prompt=None)
                    for cond in conditions:
                        prompt_off[cond[0]] = transcribe_all(model, clips, f"{label}, {cond[0]}, prompt off",
                                                             prompt=None, condition=cond)
            del model
            gc.collect()

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    lines = report(clips, clean, conditions, harder, prompt_off, args.devices, args.models)
    out.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print(f"\nWrote {out}")


if __name__ == "__main__":
    main()
