# Web UI guide (M4, Syed)

Goal: a single page where a student uploads a photo, records or types a question, presses **Ask**
and sees the answer. The page is a thin client. It never loads a model and never talks to OCR,
vision or the LLM directly; it only calls the orchestrator.

## Tools and what each is for

| Tool | Used for |
|---|---|
| **Gradio** (`gradio==6.32.0`, already in `requirements/webui.txt`) | Builds the whole page in Python: no HTML, CSS or JavaScript needed. Check the Gradio docs for the pinned version when copying examples, because older tutorials use removed arguments. |
| `gr.Blocks`, `gr.Row`, `gr.Column` | Page layout: inputs on the left, results on the right (already in `app.py`). |
| `gr.Image(type="filepath")` | Photo upload, and the phone camera when the page is opened from a phone. |
| `gr.Audio(sources=["microphone", "upload"], type="filepath")` | Records the spoken question in the browser, or takes a prepared `.wav` from `samples/`. |
| `gr.Textbox` | Typed question, answer, transcript, OCR text, image description and timings. |
| `gr.Button(...).click(fn, inputs, outputs)` | Connects a button to a Python function. |
| `gr.Error("message")` | Shows a readable error banner instead of a stack trace. |
| `gr.Accordion` | Hides secondary information (service status) until needed. |
| **httpx** (in `requirements/base.txt`) | Sends the files to the orchestrator `POST /ask`. |
| **Browser developer tools** (F12, Network tab) | Checks what was sent and how long the request took when something fails. |

## Already in place

`services/webui/app.py` runs end to end against the stub services: upload, record or type, Ask,
then transcript, OCR text, image description, answer and per-step timings. A **Check services**
button reads the orchestrator `GET /status`.

## What to build

1. **Editable transcript (main task, from the risk table: "Whisper mishears technical terms").**
   Add a **Transcribe** button. It sends only the recording to the speech-to-text service
   (`config.url_of(cfg, "stt")` + `/transcribe`, multipart field `audio`) and writes the text into
   the `typed` textbox. The student fixes any wrong word, then presses **Ask**. The orchestrator
   already treats a typed question as a replacement for the audio.
2. **Loading feedback.** A real answer can take many seconds. Gradio shows a progress indicator
   on the output components while the function runs; confirm it is visible and the **Ask** button
   cannot be pressed twice.
3. **Readable results.** Put the answer first and large. Show the timings as a small line, because
   the demo compares single-laptop and three-laptop timings.
4. **Errors.** Test with one service stopped (for example stop OCR). The orchestrator returns 502
   with the failing service name; the page should show that message, not a blank result.
5. **Phone and tablet use (optional).** The page launches with `server_name="0.0.0.0"`, so another
   device on the same network can open `http://<laptop-ip>:7860` and use its camera and microphone.
   Browsers only allow microphone access on `localhost` or HTTPS; test this early.
6. **Presentation polish last.** Title, short instructions, a sample photo from `samples/` as a
   Gradio example (`gr.Examples`) so the demo starts with one click.

## Do not change

The orchestrator contract, because the other services depend on it:

```
POST /ask   multipart: image (file), audio (file, optional), question (text, optional)
        ->  {"transcript", "ocr_text", "description", "answer", "timings_ms", "layout"}
```

If the page needs another field, ask M3 (orchestrator owner) to add it.

## Run and test

```
./run.sh                           # Linux: starts what config/config.yaml places on this laptop
.\run.ps1                          # Windows
python -m services.webui.app       # only the page (the orchestrator must be reachable)
```

Open `http://127.0.0.1:7860`. With every service running as a stub, the full flow works with no
GPU. Use the photo and recording from `samples/` once M5 adds them.

Branch: `Syed-Razi`. Open a pull request into `main` when the page works.
