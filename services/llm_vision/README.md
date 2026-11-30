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

## Done (branch `vision-llm`)

- **`/describe`.** The photo is turned upright, shrunk to at most 1600 px and sent as a JPEG data
  URL to `backend.vision_model`.
- **`/answer`.** `build_prompt()` goes to `backend.model`. Replies are limited to a few sentences and
  any `<think>` block is removed.
- **Errors.** 400 for a file that is not an image or an empty question; 502 with a message when the
  model server is down, times out, rejects the request or returns no text.
- **API key.** `backend.api_key` in `config/config.yaml`, or `LOOKASK_API_KEY`, for servers that
  need one.
- **Prompt tuning.** Temperature 0. The description prompt asks only for what is visible, because an
  open request to mention diagrams and tables made the model invent them.
- **Tests.** `tests/test_llm_vision.py` fakes the model server: `python -m pytest tests`.
- **Evaluation.** `python -m scripts.llm_eval` runs the sample images through OCR and both endpoints
  and writes [docs/report/llm-eval.md](../../docs/report/llm-eval.md).

## Known limits

- `/answer` sees only text, so an answer is only as good as the OCR text and the description.
- Questions about step numbers in diagrams can still be answered wrongly.
- The prompts were tuned on the sample images, so new photos may score lower.

## Contract (other services depend on it)

```
POST /describe   multipart field `image`                          ->  {"description": "..."}
POST /answer     JSON {"question", "ocr_text", "description"}    ->  {"answer": "..."}
GET  /health
```

## Run and test

```
ollama serve                       # if it is not already running (Docker: start the container)
ollama pull gemma3:4b
./run.sh                           # with run_here: [llm_vision] in config/config.yaml to run only this service
curl -F image=@samples/tcp-connection.png http://127.0.0.1:8001/describe
curl -X POST http://127.0.0.1:8001/answer -H 'Content-Type: application/json' \
     -d '{"question":"What does step 3 want me to measure?","ocr_text":"...","description":"..."}'
```

In three-laptop mode Ollama must listen on the network (`OLLAMA_HOST=0.0.0.0`) only if another
laptop calls it directly. Normally only this service calls Ollama, on the same laptop, so the
default is fine.

Branch: `vision-llm`.
