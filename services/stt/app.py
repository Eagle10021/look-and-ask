"""Speech-to-text service: voice recognition. Owner: M2 (Sabit).

    GET  /health
    POST /transcribe   multipart field `audio`
                       ->  {"text": "...", "duration_s": float, "ms": int, "model": str,
                            "device": str, "bytes": int}

Runs faster-whisper (OpenAI Whisper on CTranslate2). The model loads once, in the background when
the service starts, so the first question does not wait for it. It runs on the NVIDIA GPU (float16)
when `cuda: true` is set in config/config.yaml and on the CPU (int8) otherwise. `stt_model` in
config/config.yaml picks the size: tiny, base, small (default, fits a 6 GB GPU) or medium.

Any format FFmpeg reads works (wav, webm, mp3, m4a, ogg): faster-whisper decodes it with PyAV.
A recording with no speech returns {"text": ""}, and the orchestrator then asks the user to record
again. An empty upload or a file that is not audio is a 400.

On Windows, faster-whisper needs the cuBLAS and cuDNN DLLs from requirements/stt-cuda.txt on the
DLL search path; add_cuda_dlls() below adds them.
"""
from __future__ import annotations

import io
import os
import sys
import threading
import time
from contextlib import asynccontextmanager
from pathlib import Path

import av
import numpy as np
from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool

from services.common import config

cfg = config.load()


def add_cuda_dlls() -> None:
    """Puts the pip-installed NVIDIA DLLs (nvidia-cublas-cu12, nvidia-cudnn-cu12) on the search path."""
    if sys.platform != "win32" or not cfg["cuda"]:
        return
    nvidia = Path(sys.prefix) / "Lib" / "site-packages" / "nvidia"
    for bin_dir in nvidia.glob("*/bin"):
        os.add_dll_directory(str(bin_dir))
        os.environ["PATH"] = f"{bin_dir}{os.pathsep}{os.environ['PATH']}"


add_cuda_dlls()
# imported after add_cuda_dlls() so CTranslate2 finds the CUDA libraries
from faster_whisper import WhisperModel, decode_audio  # noqa: E402

MODEL_SIZE = cfg.get("stt_model") or "small"
DEVICE = "cuda" if cfg["cuda"] else "cpu"
COMPUTE_TYPE = "float16" if cfg["cuda"] else "int8"
SAMPLE_RATE = 16000  # what Whisper expects; decode_audio resamples to it
MAX_SECONDS = 120    # a spoken question is a few seconds; longer uploads are refused

# Words from the course material and the sample questions. Whisper reads this as earlier text, so
# it leans toward these spellings ("ACK" rather than "act", "Brightspace" rather than "bright space").
INITIAL_PROMPT = ("A student asks about a lab handout, a slide, a diagram or a table. "
                  "TCP, SYN, ACK, FIN, CPU, RAM, memory, bus, Brightspace, multimeter, resistor, "
                  "voltage, breadboard, greenhouse gas emissions, CO2, degrees Celsius.")

_model: WhisperModel | None = None
_model_error: str | None = None
_model_lock = threading.Lock()


def get_model() -> WhisperModel:
    """Loads the model on first use (the startup warm-up normally does this). Downloads it into the
    Hugging Face cache the first time (small: about 480 MB). A failed load is retried on the next call."""
    global _model, _model_error
    with _model_lock:
        if _model is None:
            try:
                _model = WhisperModel(MODEL_SIZE, device=DEVICE, compute_type=COMPUTE_TYPE)
                _model_error = None
            except Exception as e:
                _model_error = f"{type(e).__name__}: {e}"
                raise
        return _model


def warm_up() -> None:
    """Loads the model and runs it on a second of silence, once without the voice filter (loads the
    CUDA libraries) and once with it (loads the filter's own model), so the first real question is
    as fast as the rest."""
    silence = np.zeros(SAMPLE_RATE, dtype=np.float32)
    try:
        for vad in (False, True):
            segments, _ = get_model().transcribe(silence, language="en", vad_filter=vad)
            list(segments)  # transcription runs lazily, as the segments are read
    except Exception as e:
        print(f"stt: model warm-up failed: {type(e).__name__}: {e}", file=sys.stderr, flush=True)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # in the background: the service answers /health while the model loads
    threading.Thread(target=warm_up, daemon=True).start()
    yield


app = FastAPI(title="Look & Ask: speech-to-text", lifespan=lifespan)


class BadAudio(Exception):
    """The upload cannot be used as a question; becomes a 400."""


def read_audio(data: bytes) -> np.ndarray:
    """Decodes any audio file to 16 kHz mono float32 samples."""
    try:
        return decode_audio(io.BytesIO(data), sampling_rate=SAMPLE_RATE)
    except (av.error.FFmpegError, ValueError) as e:  # e.g. InvalidDataError for a non-audio file
        raise BadAudio("The upload is not a readable audio file.") from e


def transcribe_audio(model: WhisperModel, samples: np.ndarray,
                     initial_prompt: str | None = INITIAL_PROMPT) -> str:
    """The service's Whisper settings; scripts/stt_eval.py calls this with other model sizes."""
    segments, _ = model.transcribe(
        samples,
        language="en",           # a fixed language avoids wrong-language guesses on short clips
        vad_filter=True,         # skip silence and background noise
        initial_prompt=initial_prompt,
        condition_on_previous_text=False,
    )
    return " ".join(s.text.strip() for s in segments).strip()


def run_stt(data: bytes) -> dict:
    samples = read_audio(data)
    duration = len(samples) / SAMPLE_RATE
    if duration > MAX_SECONDS:
        raise BadAudio(f"The recording is {duration:.0f} s long; ask a question under {MAX_SECONDS} s.")
    text = transcribe_audio(get_model(), samples) if len(samples) else ""
    return {"text": text, "duration_s": round(duration, 2)}


@app.get("/health")
def health() -> dict:
    return {"service": "stt", "ok": _model_error is None, "cuda": cfg["cuda"], "model": MODEL_SIZE,
            "device": DEVICE, "compute_type": COMPUTE_TYPE, "model_loaded": _model is not None,
            "error": _model_error}


@app.post("/transcribe")
async def transcribe(audio: UploadFile) -> dict:
    data = await audio.read()
    if not data:
        raise HTTPException(400, "The audio upload is empty.")
    start = time.perf_counter()
    try:
        result = await run_in_threadpool(run_stt, data)
    except BadAudio as e:
        raise HTTPException(400, str(e)) from e
    except Exception as e:
        raise HTTPException(503, f"The Whisper model could not run ({MODEL_SIZE} on {DEVICE}): "
                                 f"{type(e).__name__}: {e}. With cuda: true, check the NVIDIA driver "
                                 "or set cuda: false in config/config.yaml.") from e
    return {**result, "ms": round((time.perf_counter() - start) * 1000), "model": MODEL_SIZE,
            "device": DEVICE, "bytes": len(data)}
