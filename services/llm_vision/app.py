"""LLM and vision service: text generation and image recognition. Owner: M1 (Arshdeep).

    GET  /health
    POST /describe   multipart field `image`                          ->  {"description": "..."}
    POST /answer     JSON {"question", "ocr_text", "description"}    ->  {"answer": "..."}

Both call an OpenAI-compatible model server (`backend` in the layout: Ollama, llama.cpp or
LM Studio), so swapping the server only changes config. A server that needs a key reads it from
`backend.api_key` in config/config.yaml or the LOOKASK_API_KEY environment variable.

Errors: 400 for a file that is not an image, 502 when the model server is down, rejects the
request or returns no text. The orchestrator passes the message on to the web page.
"""
from __future__ import annotations

import base64
import io
import os
import re

import httpx
from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from PIL import Image, ImageOps, UnidentifiedImageError
from pydantic import BaseModel

from services.common import config

cfg = config.load()
app = FastAPI(title="Look & Ask: LLM and vision")

# Slightly under the orchestrator's 180 s, so the error message from this service arrives first.
# The first request after the model server starts also loads the model.
TIMEOUT = httpx.Timeout(float(cfg.get("timeout_s") or 180.0) - 10, connect=5.0)
# Large phone photos are shrunk to this before sending. The vision model scales images down
# further itself, so more pixels only slow the request.
MAX_SIDE = 1600
# Zero temperature: answers should follow the page, not vary between runs.
TEMPERATURE = 0.0
DESCRIBE_TOKENS = 400
ANSWER_TOKENS = 300

# Tuned on samples/: an open request to "mention diagrams and tables" made the model invent them.
DESCRIBE_PROMPT = (
    "Describe what is on this page in a few sentences. Mention only what you can clearly see: do not "
    "add diagrams, tables or steps that are not there, and do not explain the topic. For a table, name "
    "the column headings without listing or counting the rows. For a chart, name both axes. If there "
    "are numbered arrows between two things, write one sentence for each number saying who sends what "
    "to whom: the arrow starts at the sender and its head points at the receiver."
)

SYSTEM_PROMPT = (
    "You are a study assistant. Answer the student's question about the page they photographed.\n"
    "You get the text read from the page by OCR and a description of the image. The OCR text is more "
    "accurate for words and numbers but can contain mistakes and mixes up the layout; the description "
    "is better for the layout, arrows and pictures.\n"
    "Rules: answer in plain language, in one to three sentences, with no headings or lists. Use only "
    "what is on the page. If the page does not contain the answer, say that the page does not show it "
    "and do not guess.\n"
    "When the question is about a numbered step, use the description's sentences in order: the first "
    "message is step one, the second is step two, and so on."
)


class AnswerRequest(BaseModel):
    question: str
    ocr_text: str = ""
    description: str = ""


def build_prompt(req: AnswerRequest) -> list[dict]:
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"Text on the page (OCR):\n{req.ocr_text.strip() or '(no text found)'}\n\n"
                                    f"Description of the image:\n{req.description.strip() or '(not available)'}\n\n"
                                    f"Question: {req.question.strip()}"},
    ]


def image_data_url(data: bytes) -> str:
    """Turns an uploaded photo into an upright, reasonably sized JPEG data URL."""
    try:
        with Image.open(io.BytesIO(data)) as source:
            image = ImageOps.exif_transpose(source)  # phone photos store rotation as metadata
            image.thumbnail((MAX_SIDE, MAX_SIDE))
            if image.mode != "RGB":
                # transparent areas become white, not black
                image = image.convert("RGBA")
                image = Image.alpha_composite(Image.new("RGBA", image.size, "white"), image).convert("RGB")
            out = io.BytesIO()
            image.save(out, "JPEG", quality=90)
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as e:
        raise HTTPException(400, "The uploaded file is not a readable image (use JPEG or PNG).") from e
    return "data:image/jpeg;base64," + base64.b64encode(out.getvalue()).decode("ascii")


def chat(model: str, messages: list[dict], max_tokens: int) -> str:
    """One /chat/completions request to the model server; returns the reply text."""
    base_url = cfg["backend"]["base_url"].rstrip("/")
    key = os.environ.get("LOOKASK_API_KEY") or cfg["backend"].get("api_key")
    try:
        r = httpx.post(f"{base_url}/chat/completions",
                       json={"model": model, "messages": messages, "max_tokens": max_tokens,
                             "temperature": TEMPERATURE},
                       headers={"Authorization": f"Bearer {key}"} if key else {},
                       timeout=TIMEOUT)
    except httpx.ConnectError as e:
        raise HTTPException(502, f"Model server at {base_url} is not reachable. Start Ollama (or the "
                                 "server set under `backend:`) and try again.") from e
    except httpx.TimeoutException as e:
        raise HTTPException(502, f"Model server at {base_url} did not answer in time.") from e
    except httpx.HTTPError as e:
        raise HTTPException(502, f"Request to the model server at {base_url} failed: {e}") from e
    if r.status_code != 200:
        raise HTTPException(502, f"Model server returned {r.status_code} for model '{model}': {r.text[:300]}")
    try:
        text = r.json()["choices"][0]["message"]["content"] or ""
    except (ValueError, KeyError, IndexError, TypeError) as e:
        raise HTTPException(502, f"Unexpected reply from the model server: {r.text[:300]}") from e
    # some reasoning models put their thinking in the reply text
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()
    if not text:
        raise HTTPException(502, f"Model '{model}' returned no text.")
    return text


def describe_image(data: bytes) -> str:
    content = [{"type": "text", "text": DESCRIBE_PROMPT},
               {"type": "image_url", "image_url": {"url": image_data_url(data)}}]
    return chat(cfg["backend"]["vision_model"], [{"role": "user", "content": content}], DESCRIBE_TOKENS)


@app.get("/health")
def health() -> dict:
    return {"service": "llm_vision", "ok": True, "backend": cfg["backend"]["base_url"]}


@app.post("/describe")
async def describe(image: UploadFile) -> dict:
    data = await image.read()
    if not data:
        raise HTTPException(400, "The uploaded image is empty.")
    return {"description": await run_in_threadpool(describe_image, data)}


@app.post("/answer")
def answer(req: AnswerRequest) -> dict:
    if not req.question.strip():
        raise HTTPException(400, "The question is empty.")
    return {"answer": chat(cfg["backend"]["model"], build_prompt(req), ANSWER_TOKENS)}
