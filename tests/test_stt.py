"""Speech-to-text service. Most tests use a fake Whisper model and run in milliseconds. Tests that
run the real model are skipped when it is not downloaded yet (start the STT service once to
download it); on a CPU they take about 1.5 s per recording."""
from __future__ import annotations

import io
import re
import threading
import wave
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from faster_whisper.utils import download_model
from fastapi.testclient import TestClient

from services.common import config
from services.stt import app as stt

SAMPLES = Path(__file__).resolve().parents[1] / "samples"
client = TestClient(stt.app)  # not used as a context manager, so the startup warm-up does not run


def model_downloaded() -> bool:
    try:
        download_model(stt.MODEL_SIZE, local_files_only=True)
        return True
    except Exception:
        return False


needs_model = pytest.mark.skipif(not model_downloaded(),
                                 reason=f"Whisper '{stt.MODEL_SIZE}' model not downloaded "
                                        "(start the STT service once to download it)")

# The recorded questions in samples/, as written in samples/test-plan.md
SAMPLE_QUESTIONS = {
    "computer-lab.mp3": "Which website should you visit in step three?",
    "computer-system.mp3": "What connects the CPU to the memory?",
    "ghg-chart.mp3": "What does the horizontal axis represent?",
    "ghg-table.mp3": "According to the table, what were Canada's greenhouse gas emissions in 1990?",
    "ice-cream-table.mp3": "What are the ice cream sales at 25.1 degrees Celsius?",
    "tcp-connection.mp3": "What does computer A send to computer B in step three?",
    "tcp-step2.mp3": "What does computer B send to computer A in step two?",
    "tcp-termination.mp3": "What does computer B send to computer A in step three?",
}
NUMBER_WORDS = {"one": "1", "two": "2", "three": "3"}


def words(text: str) -> list[str]:
    """Compares meaning, not formatting: case, punctuation and "3" versus "three" are ignored."""
    return [NUMBER_WORDS.get(w, w) for w in re.findall(r"[a-z0-9]+", text.lower())]


def wav(samples: np.ndarray, rate: int = 16000) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes((np.clip(samples, -1, 1) * 32767).astype(np.int16).tobytes())
    return buf.getvalue()


def seconds(n: float, rate: int = 16000) -> np.ndarray:
    return np.zeros(int(n * rate))


def post(data: bytes, name: str = "question.wav"):
    return client.post("/transcribe", files={"audio": (name, data)})


class FakeModel:
    """Stands in for WhisperModel: returns fixed segments and records how it was called."""

    def __init__(self, texts: tuple[str, ...]):
        self.texts = texts
        self.calls: list[tuple[np.ndarray, dict]] = []

    def transcribe(self, audio, **kwargs):
        self.calls.append((audio, kwargs))
        return iter(SimpleNamespace(text=t) for t in self.texts), SimpleNamespace(language="en")


@pytest.fixture
def fake_model(monkeypatch):
    def install(*texts: str) -> FakeModel:
        model = FakeModel(texts)
        monkeypatch.setattr(stt, "get_model", lambda: model)
        return model
    return install


# ------------------------------------------------------------------ with a fake model (fast)

def test_segments_are_joined_into_one_question(fake_model):
    fake_model(" What does computer A send", " to computer B in step three? ")
    data = wav(seconds(1))
    r = post(data)
    assert r.status_code == 200
    body = r.json()
    assert body["text"] == "What does computer A send to computer B in step three?"
    assert body["duration_s"] == 1.0
    assert body["bytes"] == len(data)
    assert body["model"] == stt.MODEL_SIZE and body["device"] == stt.DEVICE
    assert isinstance(body["ms"], int)
    assert "stub" not in body


def test_audio_is_resampled_and_whisper_settings_are_used(fake_model):
    model = fake_model("Hello.")
    r = post(wav(seconds(1, rate=44100), rate=44100))  # a common recorder rate
    assert r.json()["duration_s"] == 1.0
    audio, kwargs = model.calls[0]
    assert audio.dtype == np.float32 and abs(len(audio) - stt.SAMPLE_RATE) < 100
    assert kwargs["language"] == "en"
    assert kwargs["vad_filter"] is True
    assert "ACK" in kwargs["initial_prompt"] and "Brightspace" in kwargs["initial_prompt"]


def test_zero_length_recording_is_empty_text_without_running_the_model(fake_model):
    # record pressed and stopped at once; the orchestrator turns "" into "record again"
    model = fake_model("should not be used")
    r = post(wav(seconds(0)))
    assert r.status_code == 200
    assert r.json()["text"] == ""
    assert model.calls == []


def test_too_long_recording_is_400(fake_model):
    model = fake_model("should not be used")
    r = post(wav(seconds(stt.MAX_SECONDS + 1)))
    assert r.status_code == 400
    assert f"under {stt.MAX_SECONDS} s" in r.json()["detail"]
    assert model.calls == []


def test_empty_upload_is_400():
    r = post(b"")
    assert r.status_code == 400
    assert r.json()["detail"] == "The audio upload is empty."


def test_not_audio_is_400():
    r = post(b"definitely not audio " * 50, name="question.mp3")
    assert r.status_code == 400
    assert "not a readable audio file" in r.json()["detail"]


def test_missing_audio_field_is_422():
    assert client.post("/transcribe").status_code == 422


def test_model_that_cannot_run_is_503(monkeypatch):
    def broken():
        raise RuntimeError("CUDA failed with error no CUDA-capable device is detected")
    monkeypatch.setattr(stt, "get_model", broken)
    r = post(wav(seconds(1)))
    assert r.status_code == 503
    assert "no CUDA-capable device" in r.json()["detail"]
    assert "cuda: false" in r.json()["detail"]


def test_health_reports_the_model_settings():
    body = client.get("/health").json()
    assert body["service"] == "stt" and body["ok"] is True
    # tests/test-config.yaml has no `cuda: true`, so the CPU settings apply
    assert body["model"] == stt.MODEL_SIZE and body["device"] == "cpu" and body["compute_type"] == "int8"
    assert "model_loaded" in body


def test_startup_warms_up_in_the_background(monkeypatch):
    started = threading.Event()
    monkeypatch.setattr(stt, "warm_up", started.set)
    with TestClient(stt.app) as c:
        assert started.wait(5)
        assert c.get("/health").status_code == 200


def test_stt_model_setting_comes_from_config(tmp_path, monkeypatch):
    assert config.load()["stt_model"] is None  # tests/test-config.yaml leaves the default
    local = tmp_path / "config.yaml"
    local.write_text("layout: single-device\nstt_model: base\n", encoding="utf-8")
    monkeypatch.setenv("LOOKASK_CONFIG", str(local))
    assert config.load()["stt_model"] == "base"


# ------------------------------------------------------------------ with the real model

@needs_model
@pytest.mark.parametrize("sample", SAMPLE_QUESTIONS)
def test_sample_recordings_are_transcribed(sample):
    r = post((SAMPLES / sample).read_bytes(), name=sample)
    assert r.status_code == 200
    assert words(r.json()["text"]) == words(SAMPLE_QUESTIONS[sample])


@needs_model
@pytest.mark.parametrize("samples", [
    pytest.param(seconds(3), id="silence"),
    pytest.param(np.random.default_rng(0).normal(0, 0.05, 48000), id="background-noise"),
    pytest.param(0.3 * np.sin(2 * np.pi * 440 * np.arange(48000) / 16000), id="steady-tone"),
])
def test_no_speech_gives_empty_text(samples):
    # Whisper can invent words on non-speech audio; the voice filter should stop that
    r = post(wav(samples))
    assert r.status_code == 200
    assert r.json()["text"] == ""


@needs_model
def test_warm_up_loads_the_model(monkeypatch):
    monkeypatch.setattr(stt, "_model", None)
    stt.warm_up()
    body = client.get("/health").json()
    assert body["model_loaded"] is True and body["error"] is None
