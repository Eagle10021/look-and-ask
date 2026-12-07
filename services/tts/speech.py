"""Generate spoken answers using Piper 1.3.0 on the web UI laptop (CPU).

The voice loads once. Audio is returned as WAV bytes; Gradio manages its playback
file. No model download happens while answering a question.
"""
from __future__ import annotations

import io
import os
import threading
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MODEL = ROOT / "models" / "piper" / "en_US-lessac-medium.onnx"
_lock = threading.Lock()
_voice = None
_voice_path = None
MAX_CHARS = 5000


def synthesize(text: str) -> bytes:
    """Return real mono PCM WAV audio; reject empty or oversized answers."""
    global _voice, _voice_path
    text = text.strip()
    if not text:
        raise ValueError("Ask a question and wait for an answer first.")
    if len(text) > MAX_CHARS:
        raise ValueError(f"The answer is too long to read aloud (maximum {MAX_CHARS} characters).")
    model = Path(os.environ.get("LOOKASK_PIPER_MODEL", str(DEFAULT_MODEL))).resolve()
    if not model.is_file() or not Path(str(model) + ".json").is_file():
        raise RuntimeError("Piper voice is missing. Run the voice download command in docs/piper/README.md.")
    try:
        from piper import PiperVoice
    except ImportError as exc:
        raise RuntimeError("Install Piper with: python -m pip install -r requirements/piper.txt") from exc
    # Serialize inference: one cached model, no shared output filename or mixed audio.
    with _lock:
        if _voice is None or _voice_path != model:
            loaded = PiperVoice.load(str(model), use_cuda=False)
            _voice, _voice_path = loaded, model
        output = io.BytesIO()
        with wave.open(output, "wb") as wav:
            _voice.synthesize_wav(text, wav)
        result = output.getvalue()
    with wave.open(io.BytesIO(result), "rb") as wav:
        if wav.getnframes() == 0:
            raise RuntimeError("Piper did not generate any audio.")
    return result


def read_answer(text: str):
    """Gradio callback: keep the written answer available if speech fails."""
    import gradio as gr
    try:
        return synthesize(text)
    except Exception as exc:
        gr.Warning(f"Could not read the answer aloud: {exc}")
        return None


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Generate an answer WAV using real Piper.")
    parser.add_argument("--text", default="According to the page, you should visit Brightspace in step three.")
    parser.add_argument("--output", default="piper-smoke.wav")
    args = parser.parse_args()
    audio = synthesize(args.text)
    Path(args.output).write_bytes(audio)
    with wave.open(io.BytesIO(audio), "rb") as wav:
        print(f"PASS: {args.output}: {wav.getnframes()/wav.getframerate():.2f} seconds, {wav.getframerate()} Hz")
