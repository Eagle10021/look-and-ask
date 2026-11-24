# Orchestrator guide (M3, Abdelmounaim)

Goal: the one service the web UI calls. It sends the photo and the question to the other services,
combines the results and returns the answer with timings.

## Tools and what each is for

| Tool | Used for |
|---|---|
| **FastAPI** | The HTTP service (already written). |
| **httpx.AsyncClient** | Calls the other services. `asyncio.gather` runs OCR, vision and speech-to-text at the same time. |
| `services/common/config.py` (`url_of(cfg, "ocr")`) | Finds each service's address from the layout, so the same code works on one laptop or three. |
| **pytest** (not yet in requirements) | Automated tests. Add `pytest` to a dev requirements file when the first test is written. |
| `time.perf_counter` | Per-step timings returned as `timings_ms`, used for the single vs. three-laptop comparison in the demo. |
| `curl` | Quick manual calls to `/ask` and `/status`. |

## Already in place

`/ask`, `/status` and `/health` are implemented. A typed (or corrected) question replaces the
audio. Failures from a service become a 502 that names the service and URL.

## What remains

1. **Test against the real services** as M1, M2 and M3 finish theirs. Run the whole flow with the
   sample photo and recording and check every field of the response.
2. **Partial failure.** Decide what happens when OCR fails but the others work. A suggested rule:
   continue with an empty OCR text and add a warning field; fail only when `/answer` or the
   question itself is missing.
3. **Timeouts.** The client timeout is 180 s. Check the first request after the model server starts
   (model load), and adjust.
4. **Tests.** A few pytest cases using the stub services: question typed, audio only, neither
   (expects 400), and a stopped service (expects 502).
5. **Timing log.** Save the `timings_ms` of each run in each layout for the report.

## Contract (the web UI depends on it)

```
GET  /status
POST /ask   multipart: image (file), audio (file, optional), question (text, optional)
        ->  {"transcript", "ocr_text", "description", "answer", "timings_ms", "layout"}
```

Add fields if needed, but do not rename or remove existing ones without telling M4.

## Run and test

```
./run.sh --list                                # shows the layout and every URL
curl http://127.0.0.1:8010/status
curl -F image=@samples/<photo>.jpg -F question="What does step 3 want me to measure?" \
     http://127.0.0.1:8010/ask
```

Branch: `orchestrator`.
