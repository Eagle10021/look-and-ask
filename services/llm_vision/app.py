"""LLM and vision service: text generation and image recognition. Owner: M1 (Arshdeep).

    GET  /health
    POST /describe   multipart field `image`                          ->  {"description": "..."}
    POST /answer     JSON {"question", "ocr_text", "description"}    ->  {"answer": "..."}

Both call an OpenAI-compatible model server (`backend` in the layout: Ollama, llama.cpp or
LM Studio), so swapping the server only changes config. The stubs return fixed text;
build_prompt() is shared with the real version.
"""
from fastapi import FastAPI, UploadFile
from pydantic import BaseModel

from services.common import config

cfg = config.load()
app = FastAPI(title="Look & Ask: LLM and vision")


class AnswerRequest(BaseModel):
    question: str
    ocr_text: str = ""
    description: str = ""


def build_prompt(req: AnswerRequest) -> list[dict]:
    return [
        {"role": "system", "content": "You are a study assistant. Answer the student's question about "
                                      "the page they photographed, in plain language, in a few sentences."},
        {"role": "user", "content": f"Text on the page (OCR):\n{req.ocr_text}\n\n"
                                    f"Description of the image:\n{req.description}\n\n"
                                    f"Question: {req.question}"},
    ]


@app.get("/health")
def health() -> dict:
    return {"service": "llm_vision", "ok": True, "backend": cfg["backend"]["base_url"]}


@app.post("/describe")
async def describe(image: UploadFile) -> dict:
    data = await image.read()
    # TODO(M1): send the image to cfg["backend"]["vision_model"] as a base64 data URL in a
    # /chat/completions request ({"type": "image_url", "image_url": {"url": "data:image/png;base64,..."}}).
    return {"description": "A printed lab handout with numbered steps and a circuit diagram showing "
                           "a battery and two resistors, R1 and R2, in series.",
            "stub": True, "bytes": len(data)}


@app.post("/answer")
def answer(req: AnswerRequest) -> dict:
    messages = build_prompt(req)
    # TODO(M1): POST {"model": cfg["backend"]["model"], "messages": messages} to
    # f"{cfg['backend']['base_url']}/chat/completions" and return choices[0].message.content.
    return {"answer": "Step 3 asks for the voltage across resistor R2. Set the multimeter to DC volts, "
                      "put the probes on both ends of R2 and write the reading in Table 1.",
            "stub": True, "prompt_chars": sum(len(m["content"]) for m in messages)}
