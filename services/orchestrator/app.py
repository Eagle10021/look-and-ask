"""Orchestrator: sends the photo and the spoken question to the AI services and builds the answer.
Owner: M3 (Abdelmounaim).

    GET  /health
    GET  /status   health of every service, with its URL from the config
    POST /ask      multipart: `image` (file), `audio` (file, optional), `question` (text, optional)
                   -> {"transcript", "ocr_text", "description", "answer", "timings_ms"}

OCR, image description and speech-to-text run in parallel; a typed (or corrected) `question`
replaces the transcript. Each step is timed so the demo can compare single- and multi-laptop modes.
"""
from __future__ import annotations

import asyncio
import time

import httpx
from fastapi import FastAPI, File, Form, HTTPException, UploadFile

from services.common import config

cfg = config.load()
app = FastAPI(title="Look & Ask: orchestrator")
TIMEOUT = httpx.Timeout(180.0, connect=5.0)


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


@app.post("/ask")
async def ask(image: UploadFile = File(...), audio: UploadFile | None = File(None),
              question: str = Form("")) -> dict:
    image_data = await image.read()
    audio_data = await audio.read() if audio else b""
    if not question.strip() and not audio_data:
        raise HTTPException(400, "Send a recorded question (audio) or a typed question.")

    timings: dict[str, int] = {}
    start = time.perf_counter()
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        jobs = [
            timed("ocr", timings, post_file(client, "ocr", "/ocr", "image", image.filename or "image", image_data)),
            timed("vision", timings, post_file(client, "llm_vision", "/describe", "image",
                                               image.filename or "image", image_data)),
        ]
        if not question.strip():
            jobs.append(timed("stt", timings, post_file(client, "stt", "/transcribe", "audio",
                                                         audio.filename or "audio", audio_data)))
        results = await asyncio.gather(*jobs)
        ocr_text = results[0]["text"]
        description = results[1]["description"]
        transcript = question.strip() or results[2]["text"]

        url = f"{config.url_of(cfg, 'llm_vision')}/answer"
        try:
            r = await timed("llm", timings, client.post(url, json={
                "question": transcript, "ocr_text": ocr_text, "description": description}))
            r.raise_for_status()
        except httpx.HTTPError as e:
            raise HTTPException(502, f"llm_vision at {url} failed: {e}") from e

    timings["total"] = round((time.perf_counter() - start) * 1000)
    return {"transcript": transcript, "ocr_text": ocr_text, "description": description,
            "answer": r.json()["answer"], "timings_ms": timings, "layout": cfg["layout"]}
