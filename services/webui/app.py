"""Web UI: the Gradio page the student uses. Owner: M4 (Syed).

Upload a photo, record (or type) a question, press Ask. The page calls the orchestrator's /ask and
shows the answer, the transcript, the OCR text, the image description and the time each step took.

Whisper can mishear technical terms, so **Transcribe** sends only the recording to speech-to-text
and puts the text in the question box; the student fixes any wrong word, then presses **Ask**. A
typed question replaces the recording in the orchestrator.

    python -m services.webui.app     (or let services.launch start it)
"""
from __future__ import annotations

from pathlib import Path

import gradio as gr
import httpx

from services.common import config
from services.tts.speech import read_answer

cfg = config.load()
ORCHESTRATOR = config.url_of(cfg, "orchestrator")
STT = config.url_of(cfg, "stt")
SAMPLES = config.ROOT / "samples"

CSS = """
#answer textarea { font-size: 1.3rem; line-height: 1.5; }
#timings { font-size: 0.85rem; opacity: 0.75; }
"""

INSTRUCTIONS = """# Look & Ask
Photograph a page, ask about it out loud, get an answer.

1. Upload or take a **photo** of the page.
2. **Record** your question (or upload a recording), or type it.
3. Optional: press **Transcribe** to check what was heard and fix any wrong word.
4. Press **Ask**.
"""


def error_message(r: httpx.Response) -> str:
    """The orchestrator puts the failing service in `detail`; show that instead of raw JSON."""
    try:
        detail = r.json().get("detail", r.text)
    except ValueError:
        detail = r.text
    return str(detail)[:300] or f"HTTP {r.status_code}"


def file_part(path: str) -> tuple[str, bytes]:
    return Path(path).name, Path(path).read_bytes()


def transcribe(audio_path: str | None) -> str:
    if not audio_path:
        raise gr.Error("Record or upload a question first.")
    try:
        r = httpx.post(f"{STT}/transcribe", files={"audio": file_part(audio_path)}, timeout=180.0)
    except httpx.HTTPError as e:
        raise gr.Error(f"Could not reach speech-to-text at {STT}: {e}", duration=None)
    if r.status_code != 200:
        raise gr.Error(f"Speech-to-text error {r.status_code}: {error_message(r)}", duration=None)
    return r.json()["text"]


def ask(image_path: str | None, audio_path: str | None, typed_question: str):
    if not image_path:
        raise gr.Error("Upload a photo first.")
    if not audio_path and not typed_question.strip():
        raise gr.Error("Record a question or type one.")
    files = {"image": file_part(image_path)}
    if audio_path:
        files["audio"] = file_part(audio_path)
    try:
        r = httpx.post(f"{ORCHESTRATOR}/ask", files=files, data={"question": typed_question},
                       timeout=240.0)
    except httpx.HTTPError as e:
        raise gr.Error(f"Could not reach the orchestrator at {ORCHESTRATOR}: {e}", duration=None)
    if r.status_code != 200:
        raise gr.Error(f"Orchestrator error {r.status_code}: {error_message(r)}", duration=None)
    out = r.json()
    timings = "  ·  ".join(f"{k}: {v} ms" for k, v in out["timings_ms"].items())
    return (out["answer"], out["transcript"], out["ocr_text"], out["description"],
            f"Timings ({out['layout']}): {timings}")


def service_status() -> str:
    try:
        r = httpx.get(f"{ORCHESTRATOR}/status", timeout=8.0)
        rows = r.json()["services"]
    except (httpx.HTTPError, ValueError, KeyError) as e:
        return f"Orchestrator at {ORCHESTRATOR} is not reachable ({e})."
    return "\n".join(f"{'OK  ' if s['ok'] else 'DOWN'}  {s['service']:<11} {s['url']}" for s in rows)


def lock():
    """Disable both buttons while a request runs, so Ask cannot be pressed twice."""
    return gr.Button(interactive=False), gr.Button(interactive=False)


def unlock():
    return gr.Button(interactive=True), gr.Button(interactive=True)


def examples() -> list[list]:
    """Sample photo + recording pairs from samples/ (added by M5) for a one-click demo."""
    pairs = [("tcp-connection.png", "tcp-connection.mp3"),
             ("tcp-connection.png", "tcp-step2.mp3"),
             ("tcp-termination.png", "tcp-termination.mp3")]
    return [[str(SAMPLES / img), str(SAMPLES / audio), ""] for img, audio in pairs
            if (SAMPLES / img).exists() and (SAMPLES / audio).exists()]


with gr.Blocks(title="Look & Ask") as demo:
    gr.Markdown(INSTRUCTIONS)
    with gr.Row():
        with gr.Column():
            photo = gr.Image(type="filepath", label="Photo of the page")
            voice = gr.Audio(sources=["microphone", "upload"], type="filepath", label="Spoken question")
            typed = gr.Textbox(label="Question (typed, or fixed after Transcribe; replaces the recording)")
            with gr.Row():
                transcribe_btn = gr.Button("Transcribe")
                go = gr.Button("Ask", variant="primary")
        with gr.Column():
            answer = gr.Textbox(label="Answer", lines=6, elem_id="answer")
            # Piper answer narration (M5)
            speak = gr.Button("Read answer aloud")
            spoken_answer = gr.Audio(label="Spoken answer (Piper)", interactive=False)
            timings = gr.Markdown(elem_id="timings")
            transcript = gr.Textbox(label="Question used (transcript)")
            ocr_text = gr.Textbox(label="Text on the page (OCR)", lines=4)
            description = gr.Textbox(label="Image description", lines=3)
    if sample_rows := examples():
        gr.Examples(sample_rows, inputs=[photo, voice, typed], label="Samples (click one to load it)")
    with gr.Accordion("Service status", open=False):
        status = gr.Textbox(show_label=False, lines=4)
        gr.Button("Check services").click(service_status, outputs=status)

    speak.click(read_answer, inputs=answer, outputs=spoken_answer, concurrency_limit=1)
    # Clear the previous recording when a new answer arrives or inputs change.
    answer.change(lambda: None, outputs=spoken_answer, queue=False)
    photo.change(lambda: None, outputs=spoken_answer, queue=False)
    voice.change(lambda: None, outputs=spoken_answer, queue=False)
    typed.change(lambda: None, outputs=spoken_answer, queue=False)
    buttons = [transcribe_btn, go]
    # .then (not .success) so the buttons come back even when the request fails
    transcribe_btn.click(lock, outputs=buttons).then(
        transcribe, inputs=voice, outputs=typed).then(unlock, outputs=buttons)
    go.click(lock, outputs=buttons).then(
        ask, inputs=[photo, voice, typed],
        outputs=[answer, transcript, ocr_text, description, timings]).then(unlock, outputs=buttons)


if __name__ == "__main__":
    demo.launch(server_name="0.0.0.0", server_port=config.port_of(cfg, "webui"), css=CSS)
