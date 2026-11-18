"""Web UI: the Gradio page the student uses. Owner: M4 (Syed).

Upload a photo, record (or type) a question, press Ask. The page calls the orchestrator's /ask and
shows the transcript, the OCR text, the image description, the answer and the time each step took.

    python -m services.webui.app     (or let services.launch start it)
"""
from __future__ import annotations

import json
from pathlib import Path

import gradio as gr
import httpx

from services.common import config

cfg = config.load()
ORCHESTRATOR = config.url_of(cfg, "orchestrator")


def ask(image_path: str | None, audio_path: str | None, typed_question: str):
    if not image_path:
        raise gr.Error("Upload a photo first.")
    if not audio_path and not typed_question.strip():
        raise gr.Error("Record a question or type one.")
    files = {"image": (Path(image_path).name, Path(image_path).read_bytes())}
    if audio_path:
        files["audio"] = (Path(audio_path).name, Path(audio_path).read_bytes())
    try:
        r = httpx.post(f"{ORCHESTRATOR}/ask", files=files, data={"question": typed_question},
                       timeout=240.0)
    except httpx.HTTPError as e:
        raise gr.Error(f"Could not reach the orchestrator at {ORCHESTRATOR}: {e}")
    if r.status_code != 200:
        raise gr.Error(f"Orchestrator error {r.status_code}: {r.text[:300]}")
    out = r.json()
    timings = "  ·  ".join(f"{k}: {v} ms" for k, v in out["timings_ms"].items())
    return out["transcript"], out["ocr_text"], out["description"], out["answer"], \
        f"{timings}  ({out['layout']})"


def service_status() -> str:
    try:
        r = httpx.get(f"{ORCHESTRATOR}/status", timeout=8.0)
        rows = r.json()["services"]
    except (httpx.HTTPError, ValueError, KeyError) as e:
        return f"Orchestrator at {ORCHESTRATOR} is not reachable ({e})."
    return "\n".join(f"{'OK  ' if s['ok'] else 'DOWN'}  {s['service']:<11} {s['url']}" for s in rows)


# TODO(M4): let the student correct the transcript before the answer is generated (risk table:
# "Whisper mishears technical terms"), e.g. a Transcribe button that fills `typed` first.
with gr.Blocks(title="Look & Ask") as demo:
    gr.Markdown("# Look & Ask\nPhotograph a page, ask about it out loud, get an answer.")
    with gr.Row():
        with gr.Column():
            photo = gr.Image(type="filepath", label="Photo of the page")
            voice = gr.Audio(sources=["microphone", "upload"], type="filepath", label="Spoken question")
            typed = gr.Textbox(label="Or type the question (replaces the recording)")
            go = gr.Button("Ask", variant="primary")
        with gr.Column():
            answer = gr.Textbox(label="Answer", lines=6)
            transcript = gr.Textbox(label="What you asked (transcript)")
            ocr_text = gr.Textbox(label="Text on the page (OCR)", lines=4)
            description = gr.Textbox(label="Image description", lines=3)
            timings = gr.Textbox(label="Timings")
    with gr.Accordion("Service status", open=False):
        status = gr.Textbox(show_label=False, lines=4)
        gr.Button("Check services").click(service_status, outputs=status)
    go.click(ask, inputs=[photo, voice, typed], outputs=[transcript, ocr_text, description, answer, timings])


if __name__ == "__main__":
    demo.launch(server_name="0.0.0.0", server_port=config.port_of(cfg, "webui"))
