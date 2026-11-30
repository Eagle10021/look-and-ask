"""Orchestrator: sends the photo and the spoken question to the AI services and builds the answer.
Owner: M3 (Abdelmounaim).

    GET  /health
    GET  /status   health of every service, with its URL from the config
    POST /ask      multipart: `image` (file), `audio` (file, optional), `question` (text, optional)
                   -> {"transcript", "ocr_text", "description", "answer", "timings_ms",
                       "layout", "warnings"}

OCR, image description and speech-to-text run in parallel; a typed (or corrected) `question`
replaces the transcript. Each step is timed so the demo can compare single- and multi-laptop modes.
"""
from __future__ import annotations

import asyncio
import json
import time
from datetime import datetime

import httpx
from fastapi import FastAPI, File, Form, HTTPException, UploadFile

from services.common import config

cfg = config.load()
app = FastAPI(title="Look & Ask: orchestrator")
# 180 s covers the first request after the model server starts (model load); `timeout_s` in
# config/config.yaml overrides it.
TIMEOUT = httpx.Timeout(float(cfg.get("timeout_s") or 180.0), connect=5.0)
LOG_DIR = config.ROOT / "logs"


async def timed(name: str, timings: dict, coro):
    start = time.perf_counter()
    try:
        return await coro
    finally:
        timings[name] = round((time.perf_counter() - start) * 1000)


async def post_file(client: httpx.AsyncClient, service: str, path: str, field: str,
                    filename: str, data: bytes) -> dict:
    url = f"{config.url_of(cfg, service)}{path}"
    try:
        r = await client.post(url, files={field: (filename, data)})
        r.raise_for_status()
        return r.json()
    except httpx.HTTPError as e:
        raise HTTPException(502, f"{service} at {url} failed: {e}") from e


@app.get("/health")
def health() -> dict:
    return {"service": "orchestrator", "ok": True}


@app.get("/status")
async def status() -> dict:
    async def check(service: str) -> dict:
        url = config.url_of(cfg, service)
        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                ok = (await client.get(f"{url}/health")).status_code == 200
        except httpx.HTTPError:
            ok = False
        return {"service": service, "url": url, "ok": ok}
    others = [s for s in config.SERVICES if s not in ("orchestrator", "webui")]
    return {"layout": cfg["layout"], "services": await asyncio.gather(*(check(s) for s in others))}


def field(result: dict | BaseException, name: str) -> str:
    """The text field of a service reply; raises if the call failed or the reply is malformed."""
    if isinstance(result, BaseException):
        raise result
    value = result.get(name)
    if not isinstance(value, str):
        raise HTTPException(502, f"reply has no '{name}' text: {str(result)[:200]}")
    return value.strip()


def error_text(e: BaseException) -> str:
    return e.detail if isinstance(e, HTTPException) else f"{type(e).__name__}: {e}"


def log_timings(timings: dict, warnings: list[str]) -> None:
    """One JSON line per request in logs/timings.jsonl, for the single vs multi-laptop comparison."""
    try:
        LOG_DIR.mkdir(exist_ok=True)
        with (LOG_DIR / "timings.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps({"time": datetime.now().isoformat(timespec="seconds"),
                                "layout": cfg["layout"], "timings_ms": timings,
                                "warnings": warnings}) + "\n")
    except OSError:
        pass  # logging must never break an answer


@app.post("/ask")
async def ask(image: UploadFile = File(...), audio: UploadFile | None = File(None),
              question: str = Form("")) -> dict:
    """Partial failure rule: the page context comes from two sources (OCR text and the vision
    description). If one of them fails the answer is still built from the other, and the reply
    carries a warning. The request fails (502) only when both fail, when speech-to-text fails
    with no typed question, or when /answer fails."""
    image_data = await image.read()
    audio_data = await audio.read() if audio else b""
    question = question.strip()
    if not image_data:
        raise HTTPException(400, "Upload a photo of the page.")
    if not question and not audio_data:
        raise HTTPException(400, "Send a recorded question (audio) or a typed question.")

    timings: dict[str, int] = {}
    warnings: list[str] = []
    start = time.perf_counter()
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        jobs = [
            timed("ocr", timings, post_file(client, "ocr", "/ocr", "image", image.filename or "image", image_data)),
            timed("vision", timings, post_file(client, "llm_vision", "/describe", "image",
                                               image.filename or "image", image_data)),
        ]
        if not question:
            jobs.append(timed("stt", timings, post_file(client, "stt", "/transcribe", "audio",
                                                         audio.filename or "audio", audio_data)))
        results = await asyncio.gather(*jobs, return_exceptions=True)

        if question:
            transcript = question
        else:
            try:
                transcript = field(results[2], "text")
            except Exception as e:
                raise HTTPException(502, f"Speech-to-text failed, so there is no question: {error_text(e)}. "
                                         "Type the question instead.") from e
            if not transcript:
                raise HTTPException(422, "No words were heard in the recording. Record again or type the question.")

        context = {}
        errors = []
        for key, result, service in (("ocr_text", results[0], "OCR"),
                                     ("description", results[1], "Image description")):
            try:
                context[key] = field(result, "text" if key == "ocr_text" else "description")
            except Exception as e:
                context[key] = ""
                errors.append(f"{service} failed: {error_text(e)}")
        if len(errors) == 2:
            raise HTTPException(502, "Could not read the photo. " + " | ".join(errors))
        warnings += [f"{e}. The answer uses only the other source." for e in errors]
        if not errors and not context["ocr_text"]:
            warnings.append("No printed text was found on the photo; the answer uses the image description only.")

        url = f"{config.url_of(cfg, 'llm_vision')}/answer"
        try:
            r = await timed("llm", timings, client.post(url, json={"question": transcript, **context}))
            r.raise_for_status()
            answer = field(r.json(), "answer")
        except (httpx.HTTPError, ValueError, HTTPException) as e:
            raise HTTPException(502, f"llm_vision at {url} failed: {error_text(e)}") from e

    timings["total"] = round((time.perf_counter() - start) * 1000)
    log_timings(timings, warnings)
    return {"transcript": transcript, "ocr_text": context["ocr_text"],
            "description": context["description"], "answer": answer, "timings_ms": timings,
            "layout": cfg["layout"], "warnings": warnings}
