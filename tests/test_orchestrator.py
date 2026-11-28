"""Orchestrator /ask with the other services faked by an httpx.MockTransport (no servers needed)."""
from __future__ import annotations

import httpx
import pytest
from fastapi.testclient import TestClient

from services.orchestrator import app as orch

REAL_ASYNC_CLIENT = httpx.AsyncClient
IMAGE = ("page.png", b"fake image bytes", "image/png")
AUDIO = ("q.wav", b"fake audio bytes", "audio/wav")

OK_REPLIES = {
    "/ocr": {"text": "Step 1: A sends SYN to B"},
    "/describe": {"description": "A diagram of a TCP handshake"},
    "/transcribe": {"text": "What does A send in step one?"},
    "/answer": {"answer": "A sends SYN to B."},
}


class FakeServices:
    """Answers each service path with a canned reply, or fails it on request."""

    def __init__(self, down=(), replies=None):
        self.down = set(down)
        self.replies = {**OK_REPLIES, **(replies or {})}
        self.calls: list[str] = []
        self.answer_body: bytes = b""

    def __call__(self, request: httpx.Request) -> httpx.Response:
        path = request.url.path
        self.calls.append(path)
        if path in self.down:
            raise httpx.ConnectError("connection refused", request=request)
        if path == "/answer":
            self.answer_body = request.content
        return httpx.Response(200, json=self.replies[path])


@pytest.fixture
def services(monkeypatch, tmp_path):
    def install(**kwargs) -> FakeServices:
        fake = FakeServices(**kwargs)
        monkeypatch.setattr(orch.httpx, "AsyncClient",
                            lambda **kw: REAL_ASYNC_CLIENT(transport=httpx.MockTransport(fake), **kw))
        return fake
    monkeypatch.setattr(orch, "LOG_DIR", tmp_path)
    return install


@pytest.fixture
def client():
    return TestClient(orch.app)


def test_typed_question_skips_speech_to_text(services, client):
    fake = services()
    r = client.post("/ask", files={"image": IMAGE}, data={"question": "What does A send in step one?"})
    assert r.status_code == 200
    body = r.json()
    assert "/transcribe" not in fake.calls
    assert body["transcript"] == "What does A send in step one?"
    assert body["ocr_text"] == OK_REPLIES["/ocr"]["text"]
    assert body["description"] == OK_REPLIES["/describe"]["description"]
    assert body["answer"] == "A sends SYN to B."
    assert body["warnings"] == []
    assert body["layout"] == "single-device"
    assert {"ocr", "vision", "llm", "total"} <= body["timings_ms"].keys()
    assert b"Step 1: A sends SYN to B" in fake.answer_body


def test_typed_question_wins_over_audio(services, client):
    fake = services()
    r = client.post("/ask", files={"image": IMAGE, "audio": AUDIO}, data={"question": "Typed?"})
    assert r.status_code == 200
    assert r.json()["transcript"] == "Typed?"
    assert "/transcribe" not in fake.calls


def test_audio_only_uses_transcript(services, client):
    fake = services()
    r = client.post("/ask", files={"image": IMAGE, "audio": AUDIO})
    assert r.status_code == 200
    assert r.json()["transcript"] == OK_REPLIES["/transcribe"]["text"]
    assert "stt" in r.json()["timings_ms"]
    assert "/transcribe" in fake.calls


def test_no_question_is_400(services, client):
    fake = services()
    r = client.post("/ask", files={"image": IMAGE})
    assert r.status_code == 400
    assert fake.calls == []


def test_empty_image_is_400(services, client):
    services()
    r = client.post("/ask", files={"image": ("e.png", b"", "image/png")}, data={"question": "Q?"})
    assert r.status_code == 400


def test_ocr_down_still_answers_with_warning(services, client):
    services(down={"/ocr"})
    r = client.post("/ask", files={"image": IMAGE}, data={"question": "Q?"})
    assert r.status_code == 200
    body = r.json()
    assert body["ocr_text"] == ""
    assert body["answer"]
    assert len(body["warnings"]) == 1 and "OCR failed" in body["warnings"][0]


def test_vision_down_still_answers_with_warning(services, client):
    services(down={"/describe"})
    r = client.post("/ask", files={"image": IMAGE}, data={"question": "Q?"})
    assert r.status_code == 200
    assert r.json()["description"] == ""
    assert "Image description failed" in r.json()["warnings"][0]


def test_ocr_and_vision_down_is_502(services, client):
    fake = services(down={"/ocr", "/describe"})
    r = client.post("/ask", files={"image": IMAGE}, data={"question": "Q?"})
    assert r.status_code == 502
    assert "/answer" not in fake.calls


def test_empty_ocr_text_adds_warning(services, client):
    services(replies={"/ocr": {"text": ""}})
    r = client.post("/ask", files={"image": IMAGE}, data={"question": "Q?"})
    assert r.status_code == 200
    assert "No printed text" in r.json()["warnings"][0]


def test_stt_down_without_typed_question_is_502(services, client):
    services(down={"/transcribe"})
    r = client.post("/ask", files={"image": IMAGE, "audio": AUDIO})
    assert r.status_code == 502
    assert "Speech-to-text" in r.json()["detail"]


def test_silent_recording_is_422(services, client):
    services(replies={"/transcribe": {"text": "  "}})
    r = client.post("/ask", files={"image": IMAGE, "audio": AUDIO})
    assert r.status_code == 422


def test_llm_down_is_502(services, client):
    services(down={"/answer"})
    r = client.post("/ask", files={"image": IMAGE}, data={"question": "Q?"})
    assert r.status_code == 502
    assert "llm_vision" in r.json()["detail"]


def test_malformed_answer_is_502(services, client):
    services(replies={"/answer": {"oops": 1}})
    r = client.post("/ask", files={"image": IMAGE}, data={"question": "Q?"})
    assert r.status_code == 502


def test_timings_are_logged(services, client, tmp_path):
    services()
    client.post("/ask", files={"image": IMAGE}, data={"question": "Q?"})
    log = (tmp_path / "timings.jsonl").read_text(encoding="utf-8").strip().splitlines()
    assert len(log) == 1 and '"layout": "single-device"' in log[0]
