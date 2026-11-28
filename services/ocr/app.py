"""OCR service: text recognition. Owner: M3 (Abdelmounaim).

    GET  /health
    POST /ocr     multipart field `image` (+ optional form field `psm`)
                  ->  {"text": "...", "psm": int, "ms": int, "bytes": int}

Runs Tesseract (through pytesseract) on CPU, after a light clean-up of the photo: fix phone
rotation, grayscale, stretch contrast, and resize so text is a size Tesseract reads well.
An image with no readable text returns {"text": ""}; the orchestrator still has the vision
description to work with.
"""
from __future__ import annotations

import io
import shutil
import sys
import time
from pathlib import Path

import pytesseract
from fastapi import FastAPI, Form, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from PIL import Image, ImageOps, UnidentifiedImageError

from services.common import config

cfg = config.load()
app = FastAPI(title="Look & Ask: OCR")

# Page segmentation mode. 3 = automatic layout, 4 = one column, 6 = one block, 11 = sparse text.
# 11 read the most key words on the samples (slides, diagrams, tables): scripts/ocr_eval.py and
# docs/report/ocr-eval.md.
DEFAULT_PSM = 11
ALLOWED_PSM = {3, 4, 6, 11}
# Downscale huge phone photos (more pixels only cost CPU time). Small images are NOT upscaled:
# on the sample screenshots, upscaling lost words that the original size read correctly.
MAX_SIDE = 4000
PREPROCESS_STEPS = ("rotate", "gray", "contrast", "resize")

WINDOWS_DEFAULT = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")


def find_tesseract() -> str | None:
    """Tesseract location: config `tesseract_cmd`, then PATH, then the Windows default folder."""
    if cfg.get("tesseract_cmd"):
        return cfg["tesseract_cmd"]
    on_path = shutil.which("tesseract")
    if on_path:
        return on_path
    if sys.platform == "win32" and WINDOWS_DEFAULT.exists():
        return str(WINDOWS_DEFAULT)
    return None


TESSERACT = find_tesseract()
if TESSERACT:
    pytesseract.pytesseract.tesseract_cmd = TESSERACT


def tesseract_version() -> str | None:
    try:
        return str(pytesseract.get_tesseract_version())
    except (pytesseract.TesseractNotFoundError, OSError):
        return None


def preprocess(img: Image.Image, steps: tuple[str, ...] = PREPROCESS_STEPS) -> Image.Image:
    if "rotate" in steps:
        img = ImageOps.exif_transpose(img)
    if img.mode not in ("RGB", "L"):
        # drop transparency onto white so transparent PNG backgrounds do not turn black
        background = Image.new("RGB", img.size, "white")
        rgba = img.convert("RGBA")
        background.paste(rgba, mask=rgba.getchannel("A"))
        img = background
    if "gray" in steps:
        img = img.convert("L")
    if "contrast" in steps:
        img = ImageOps.autocontrast(img, cutoff=1)
    if "resize" in steps:
        if max(img.size) > MAX_SIDE:
            scale = MAX_SIDE / max(img.size)
            img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
    return img


def is_noise(line: str) -> bool:
    """Lines Tesseract invents from photo texture or diagram lines, e.g. "| =S", "==", "ae"."""
    if "�" in line:
        return True
    alnum = sum(c.isalnum() for c in line)
    if alnum < 2 and not line.strip().isalnum():
        return True
    if alnum / len(line.replace(" ", "")) < 0.5:
        return True
    # a lone short lowercase fragment ("ae", "oe", "bs") is texture; short words in capitals or
    # with digits ("Bus", "ACK", "A", "3") are kept
    word = line.strip()
    return len(word) <= 3 and word.isalpha() and word.islower()


def clean_text(text: str) -> str:
    lines = [line.strip() for line in text.splitlines()]
    return "\n".join(line for line in lines if line and not is_noise(line))


def open_image(data: bytes) -> Image.Image:
    try:
        img = Image.open(io.BytesIO(data))
        img.load()
        return img
    except (UnidentifiedImageError, OSError) as e:
        raise ValueError("The upload is not a readable image.") from e


def run_ocr(data: bytes, psm: int = DEFAULT_PSM,
            steps: tuple[str, ...] = PREPROCESS_STEPS) -> str:
    img = preprocess(open_image(data), steps)
    text = pytesseract.image_to_string(img, lang="eng", config=f"--psm {psm}")
    return clean_text(text)


@app.get("/health")
def health() -> dict:
    version = tesseract_version()
    return {"service": "ocr", "ok": version is not None, "tesseract": version,
            "tesseract_cmd": TESSERACT}


@app.post("/ocr")
async def ocr(image: UploadFile, psm: int = Form(DEFAULT_PSM)) -> dict:
    data = await image.read()
    if not data:
        raise HTTPException(400, "The image upload is empty.")
    if psm not in ALLOWED_PSM:
        raise HTTPException(400, f"psm must be one of {sorted(ALLOWED_PSM)}.")
    start = time.perf_counter()
    try:
        text = await run_in_threadpool(run_ocr, data, psm)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    except pytesseract.TesseractNotFoundError as e:
        raise HTTPException(503, "Tesseract is not installed or not found. Install it (Windows: "
                                 "installer\\install.bat or `winget install UB-Mannheim.TesseractOCR`) "
                                 "or set tesseract_cmd in config/config.yaml.") from e
    return {"text": text, "psm": psm, "ms": round((time.perf_counter() - start) * 1000),
            "bytes": len(data)}
