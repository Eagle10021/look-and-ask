# Speech-to-text guide (M2, Sabit)

Goal: turn a recorded spoken question into text (voice recognition), and prepare the network setup
for the three-laptop demo.

## Part 1: the service

### Tools and what each is for

| Tool | Used for |
|---|---|
| **faster-whisper** (`faster-whisper==1.2.1`, in `requirements/stt.txt`) | Runs OpenAI Whisper efficiently. Model `small` fits 6 GB VRAM and also runs on CPU with `int8`. |
| `WhisperModel("small", device=..., compute_type=...)` | `cuda` plus `float16` on an NVIDIA GPU, `cpu` plus `int8` otherwise. The stub comment shows the exact call. |
| **NVIDIA cuBLAS and cuDNN** (`requirements/stt-cuda.txt`) | GPU libraries for Windows. `add_cuda_dlls()` in `app.py` already puts them on the DLL search path; install them with `python -m services.launch --install` when `cuda: true`. |
| `model.transcribe(..., language="en", vad_filter=True)` | Fixed language avoids wrong-language guesses; the built-in voice activity filter skips silence and noise. |
| `initial_prompt=` | A short list of course terms ("multimeter, resistor, voltage, breadboard") that nudges Whisper toward technical words. Addresses the risk "Whisper mishears technical terms". |
| **FastAPI** | The service wrapper (already written). |
| Audacity or a phone voice recorder | Records short test questions to try different accents, distances and background noise. |

### Done (branch `stt`)

Real speech-to-text with faster-whisper, tested on the 8 sample recordings
(`python -m scripts.stt_eval` writes [docs/report/stt-eval.md](../../docs/report/stt-eval.md);
tests in `tests/test_stt.py`). Times below are from an RTX 4050 laptop and its i5-13450HX CPU.

| Decision | Why (from the evaluation) |
|---|---|
| **`small`** model by default (`stt_model` in `config/config.yaml` to change) | Every size is word-perfect on the clean samples, so harder audio decides. With another voice talking underneath at 5 dB, `small` keeps 16/17 key phrases; `tiny` 11/17, `base` 15/17. `medium` is only slightly better (17/17) but about twice as slow on the GPU (0.35 s vs 0.17 s per question) and almost three times as slow on the CPU (3.9 s vs 1.5 s). |
| GPU `float16`, CPU `int8` fallback | `small` takes 0.17 s per question on the GPU and 1.5 s on the CPU, same transcripts. `cuda: false` works without an NVIDIA card. |
| Course-term prompt (`INITIAL_PROMPT`) | Never worse on clean audio; on the hardest audio it keeps more key phrases (10/17 vs 7/17 with equally loud background speech). |
| Voice filter (`vad_filter=True`) | Silence, noise and a steady tone return `""` instead of invented words, and the orchestrator then asks to record again. |
| `language="en"` | Short clips can be mistaken for another language; the course is in English. |
| Model loaded and warmed up at startup | The first question is as fast as the rest; `/health` answers while the model loads. |
| PyAV pinned to 18.1.1 (`requirements/stt.txt`) | faster-whisper 1.2.1 cannot decode any audio with PyAV 19. |

Known limits (for the report): the 8 samples were made with ElevenLabs text-to-speech, so they are
cleaner than a real microphone in a lab. With background speech, Whisper mixes in words from the
other voice, and one wrong word can change the question ("computer A send to computer **A**",
"step **three**" for "step two"). The web UI's **Transcribe** button lets the user check and fix the
question before asking. Not tested: real voices, accents and distance from the microphone. To add
some, put a recording and a `.txt` file with the same name holding the question into `samples/` and
run the evaluation again.

Errors: empty upload, not audio, or over 120 s → 400; model cannot run (for example CUDA missing) →
503 with a hint. Tests: `python -m pytest tests`.

### What to build

1. **Load the model once** when the service starts, not on every request. Loading takes seconds.
2. **`/transcribe`.** Read the upload, run `model.transcribe` on a `BytesIO` of the bytes, join the
   segment texts and return `{"text": text}`. Browser recordings arrive as `.wav` or `.webm`;
   faster-whisper decodes both.
3. **Compare model sizes** (`base`, `small`, `medium`) on a few recordings and write down speed and
   mistakes. The numbers go into the final report.
4. **CPU fallback.** Confirm the service still works with `cuda: false`.
5. **Remove `"stub": True`** from real responses.

### Contract

```
POST /transcribe   multipart field `audio`  ->  {"text": "..."}
GET  /health
```

## Part 2: three-laptop network setup (week 12)

Layout `three-laptops`: speech-to-text runs on the RTX 5070 laptop (Yasar's), the LLM and vision on
the RTX 3060 laptop, and the orchestrator, OCR and web UI on the APU laptop.

| Task | How |
|---|---|
| Put the laptops on one network | Gigabit switch or shared LAN, or Tailscale names instead of IPs. |
| Tell each laptop the real addresses | `hosts:` in each laptop's own `config/config.yaml` (not in Git). Copy from `config/config.example.yaml`, or let `installer\install.bat` write it. |
| Open the ports on Windows | Firewall rules for 8010, 8002, 8003 and 7860 (the installer page can add them). Port 8001 on the 3060 laptop must be reachable from the APU laptop. |
| Check each service from another laptop | `curl http://<host>:<port>/health`, or the **Check services** button in the web UI. |
| Print the layout | `./run.sh --list` or `.\run.ps1 -List` on every laptop. |
| Measure | The web UI shows per-step timings in each layout; record both for the report. |

Branch for the service: `stt`. Network notes can go in `docs/report` or a new `docs/network.md`.
