"""OCR service: text recognition. Owner: M3 (Abdelmounaim).

    GET  /health
    POST /ocr     multipart field `image`  ->  {"text": "...", "stub": bool}

The stub returns fixed text so the rest of the system can be tested. The real version runs
Tesseract (pytesseract) or EasyOCR on the uploaded image.
"""
from fastapi import FastAPI, UploadFile

from services.common import config

cfg = config.load()
app = FastAPI(title="Look & Ask: OCR")


@app.get("/health")
def health() -> dict:
    return {"service": "ocr", "ok": True}


@app.post("/ocr")
async def ocr(image: UploadFile) -> dict:
    data = await image.read()
    # TODO(M3): real OCR, for example:
    #   import io, pytesseract; from PIL import Image
    #   if cfg["tesseract_cmd"]: pytesseract.pytesseract.tesseract_cmd = cfg["tesseract_cmd"]
    #   text = pytesseract.image_to_string(Image.open(io.BytesIO(data)))
    text = ("Lab 4, Step 3: Measure the voltage across R2 with the multimeter set to DC volts. "
            "Record the value in Table 1.")
    return {"text": text, "stub": True, "bytes": len(data)}
