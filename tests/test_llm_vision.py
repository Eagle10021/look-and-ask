"""LLM and vision service with the model server faked (no model needed)."""
from __future__ import annotations

import base64
import io

import httpx
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from services.llm_vision import app as llm

QUESTION = {"question": "What does A send?", "ocr_text": "A sends SYN", "description": "A TCP diagram"}


def png(size=(40, 20), mode="RGB", color="white") -> bytes:
    out = io.BytesIO()
    Image.new(mode, size, color).save(out, "PNG")
    return out.getvalue()


class FakeModelServer:
    """Stands in for httpx.post: records the request and returns a canned reply or error."""

    def __init__(self, reply="A sends SYN to B.", status=200, error=None, body=None):
        self.reply, self.status, self.error, self.body = reply, status, error, body
        self.calls: list[dict] = []

    def __call__(self, url, *, json, headers, timeout):
        self.calls.append({"url": url, "json": json, "headers": headers})
        request = httpx.Request("POST", url)
        if self.error:
            raise self.error("failed", request=request)
        body = self.body if self.body is not None else {"choices": [{"message": {"content": self.reply}}]}
        return httpx.Response(self.status, json=body, request=request)


@pytest.fixture
def model(monkeypatch):
    monkeypatch.delenv("LOOKASK_API_KEY", raising=False)

    def install(**kwargs) -> FakeModelServer:
        fake = FakeModelServer(**kwargs)
        monkeypatch.setattr(llm.httpx, "post", fake)
        return fake
    return install


@pytest.fixture
def client():
    return TestClient(llm.app)


def sent_image(call: dict) -> Image.Image:
    url = call["json"]["messages"][0]["content"][1]["image_url"]["url"]
    assert url.startswith("data:image/jpeg;base64,")
    return Image.open(io.BytesIO(base64.b64decode(url.split(",", 1)[1])))


def test_answer_sends_page_context_to_the_text_model(model, client):
    fake = model()
    r = client.post("/answer", json=QUESTION)
    assert r.status_code == 200
    assert r.json() == {"answer": "A sends SYN to B."}
    sent = fake.calls[0]["json"]
    assert fake.calls[0]["url"].endswith("/chat/completions")
    assert sent["model"] == llm.cfg["backend"]["model"]
    assert all(value in sent["messages"][1]["content"] for value in QUESTION.values())
    assert fake.calls[0]["headers"] == {}


def test_describe_sends_the_image_to_the_vision_model(model, client):
    fake = model(reply="A blank page.")
    r = client.post("/describe", files={"image": ("page.png", png(), "image/png")})
    assert r.json() == {"description": "A blank page."}
    assert fake.calls[0]["json"]["model"] == llm.cfg["backend"]["vision_model"]
    assert sent_image(fake.calls[0]).size == (40, 20)


def test_large_photo_is_shrunk(model, client):
    fake = model()
    client.post("/describe", files={"image": ("big.png", png((4000, 3000)), "image/png")})
    assert sent_image(fake.calls[0]).size == (1600, 1200)


def test_transparent_image_goes_on_white(model, client):
    fake = model()
    client.post("/describe", files={"image": ("t.png", png(mode="RGBA", color=(0, 0, 0, 0)), "image/png")})
    assert min(sent_image(fake.calls[0]).getpixel((5, 5))) > 250


@pytest.mark.parametrize("data", [b"", b"not an image"])
def test_bad_image_is_rejected_without_calling_the_model(model, client, data):
    fake = model()
    r = client.post("/describe", files={"image": ("x.png", data, "image/png")})
    assert r.status_code == 400
    assert fake.calls == []


def test_empty_question_is_rejected(model, client):
    model()
    assert client.post("/answer", json={"question": "  "}).status_code == 400


@pytest.mark.parametrize("kwargs, message", [
    ({"error": httpx.ConnectError}, "not reachable"),
    ({"error": httpx.ReadTimeout}, "in time"),
    ({"status": 404, "body": {"error": "model not found"}}, "model not found"),
    ({"body": {"unexpected": True}}, "Unexpected reply"),
    ({"reply": "  "}, "no text"),
])
def test_model_server_problems_become_502(model, client, kwargs, message):
    model(**kwargs)
    r = client.post("/answer", json=QUESTION)
    assert r.status_code == 502
    assert message in r.json()["detail"]


def test_thinking_text_is_removed(model, client):
    model(reply="<think>\nlet me see\n</think>\nA sends SYN.")
    assert client.post("/answer", json=QUESTION).json() == {"answer": "A sends SYN."}


def test_api_key_is_sent_when_set(model, client, monkeypatch):
    fake = model()
    monkeypatch.setenv("LOOKASK_API_KEY", "secret")
    client.post("/answer", json=QUESTION)
    assert fake.calls[0]["headers"] == {"Authorization": "Bearer secret"}
