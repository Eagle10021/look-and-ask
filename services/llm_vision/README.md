# LLM and vision guide (M1, Arshdeep)

Goal: two endpoints that call one local model server. `/describe` turns a photo into a short
description (image recognition). `/answer` combines the question, the OCR text and the description
into one prompt and returns the answer (text generation).

## Tools and what each is for

| Tool | Used for |
|---|---|
| **Ollama** | Runs the models and exposes an OpenAI-compatible API at `http://127.0.0.1:11434/v1`. Pull the model once: `ollama pull gemma3:4b`. |
| **gemma3:4b** | Both jobs: it accepts images (`/describe`) and writes the answer (`/answer`). One 4B model fits in 6 GB of VRAM, so nothing has to be swapped between requests. |
| **qwen3:8b** (optional) | Candidate for `/answer` only, if answers from gemma3:4b are weak. Check whether it adds reasoning text to the output before using it. |
| **llama.cpp or LM Studio** (alternatives) | Any OpenAI-compatible server works. Set `backend:` in `config/config.yaml` (`base_url`, `model`); no code change. The APU laptop can serve through LM Studio with Vulkan as the backup host. |
| **httpx** (in `requirements/base.txt`) | Sends the `POST {base_url}/chat/completions` request. Use a long timeout, because the first request loads the model. |
| **base64** (standard library) | Encodes the photo as a data URL: `data:image/png;base64,...`. |
| **Pillow** (optional) | Shrinks very large phone photos before sending, which speeds up `/describe`. |
| **FastAPI** | The service wrapper (already written). |

## Already in place

`services/llm_vision/app.py` has both endpoints returning fixed text, and `build_prompt()` is
written and shared with the real version. Search for `TODO(M1)`.

## What to build

1. **`/describe`.** Send one `chat/completions` request to `cfg["backend"]["vision_model"]` with a
   user message containing a short instruction ("Describe this image in one paragraph; mention
   diagrams, tables and any labelled parts") and the image as an `image_url` data URL. Use the
   upload's content type for the data URL. Return `{"description": text}`.
2. **`/answer`.** Send `build_prompt(req)` as `messages` to `cfg["backend"]["model"]` and return
   `{"answer": choices[0].message.content}`.
3. **Prompt tuning.** Test with the real photos from `samples/`. Keep answers short and plain;
   tell the model to say so when the page does not contain the answer, instead of guessing.
4. **Failures.** If the model server is down, return a 502 with a clear message (the orchestrator
   passes it to the page).
5. **Keep the stub flag out of real responses.** Remove `"stub": True` once real output works.

## Contract (other services depend on it)

```
POST /describe   multipart field `image`                          ->  {"description": "..."}
POST /answer     JSON {"question", "ocr_text", "description"}    ->  {"answer": "..."}
GET  /health
```

## Run and test

```
ollama serve                       # if it is not already running
ollama pull gemma3:4b
./run.sh                           # with run_here: [llm_vision] in config/config.yaml to run only this service
curl -F image=@samples/<photo>.jpg http://127.0.0.1:8001/describe
curl -X POST http://127.0.0.1:8001/answer -H 'Content-Type: application/json' \
     -d '{"question":"What does step 3 want me to measure?","ocr_text":"...","description":"..."}'
```

In three-laptop mode Ollama must listen on the network (`OLLAMA_HOST=0.0.0.0`) only if another
laptop calls it directly. Normally only this service calls Ollama, on the same laptop, so the
default is fine.

Branch: `vision-llm`.
