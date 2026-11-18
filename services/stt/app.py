"""Speech-to-text service: voice recognition. Owner: M2 (Sabit).

    GET  /health
    POST /transcribe   multipart field `audio`  ->  {"text": "...", "stub": bool}

The stub returns a fixed question. The real version runs faster-whisper ("small" model) on the
uploaded audio, on the GPU when `cuda: true` is set in config/config.yaml.

On Windows, faster-whisper needs the cuBLAS and cuDNN DLLs from requirements/stt-cuda.txt on the
DLL search path; add_cuda_dlls() below adds them.
"""
import os
import sys
from pathlib import Path

from fastapi import FastAPI, UploadFile

from services.common import config

cfg = config.load()
app = FastAPI(title="Look & Ask: speech-to-text")


def add_cuda_dlls() -> None:
    """Puts the pip-installed NVIDIA DLLs (nvidia-cublas-cu12, nvidia-cudnn-cu12) on the search path."""
    if sys.platform != "win32" or not cfg["cuda"]:
        return
    nvidia = Path(sys.prefix) / "Lib" / "site-packages" / "nvidia"
    for bin_dir in nvidia.glob("*/bin"):
        os.add_dll_directory(str(bin_dir))
        os.environ["PATH"] = f"{bin_dir}{os.pathsep}{os.environ['PATH']}"


add_cuda_dlls()


@app.get("/health")
def health() -> dict:
    return {"service": "stt", "ok": True, "cuda": cfg["cuda"]}


@app.post("/transcribe")
async def transcribe(audio: UploadFile) -> dict:
    data = await audio.read()
    # TODO(M2): real transcription, for example (load the model once at startup, not per request):
    #   from faster_whisper import WhisperModel
    #   model = WhisperModel("small", device="cuda" if cfg["cuda"] else "cpu",
    #                        compute_type="float16" if cfg["cuda"] else "int8")
    #   segments, _ = model.transcribe(io.BytesIO(data)); text = " ".join(s.text for s in segments)
    return {"text": "What does step 3 want me to measure?", "stub": True, "bytes": len(data)}
