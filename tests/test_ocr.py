"""OCR service. Tests that need the Tesseract program are skipped when it is not installed."""
from __future__ import annotations

import io

import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw, ImageFont

from services.ocr import app as ocr

client = TestClient(ocr.app)
needs_tesseract = pytest.mark.skipif(ocr.tesseract_version() is None, reason="Tesseract not installed")


def png(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


def text_image(lines: list[str], mode: str = "RGB") -> bytes:
    img = Image.new(mode, (900, 60 + 60 * len(lines)), "white")
    draw = ImageDraw.Draw(img)
    font = ImageFont.load_default(size=36)
    for i, line in enumerate(lines):
        draw.text((30, 30 + 60 * i), line, fill="black", font=font)
    return png(img)


@needs_tesseract
def test_reads_printed_text():
    r = client.post("/ocr", files={"image": ("p.png", text_image(["Step 3: Measure the voltage", "Record it in Table 1"]))})
    assert r.status_code == 200
    text = r.json()["text"]
    assert "Measure the voltage" in text and "Table 1" in text
    assert r.json()["psm"] == ocr.DEFAULT_PSM
    assert "stub" not in r.json()


@needs_tesseract
def test_transparent_png_is_read_on_white():
    # transparent background with black text: without flattening it would turn all black
    img = Image.new("RGBA", (700, 120), (0, 0, 0, 0))
    ImageDraw.Draw(img).text((30, 30), "SYN ACK FIN", fill=(0, 0, 0, 255), font=ImageFont.load_default(size=40))
    r = client.post("/ocr", files={"image": ("t.png", png(img))})
    assert "SYN ACK FIN" in r.json()["text"]


@needs_tesseract
def test_blank_image_returns_empty_text():
    r = client.post("/ocr", files={"image": ("b.png", png(Image.new("RGB", (400, 300), "white")))})
    assert r.status_code == 200
    assert r.json()["text"] == ""


@needs_tesseract
def test_health_reports_tesseract():
    assert client.get("/health").json()["ok"] is True


def test_not_an_image_is_400():
    r = client.post("/ocr", files={"image": ("x.png", b"definitely not an image")})
    assert r.status_code == 400


def test_empty_upload_is_400():
    r = client.post("/ocr", files={"image": ("x.png", b"")})
    assert r.status_code == 400


def test_bad_psm_is_400():
    r = client.post("/ocr", files={"image": ("p.png", text_image(["hi"]))}, data={"psm": "99"})
    assert r.status_code == 400


def test_huge_photo_is_downscaled():
    img = ocr.preprocess(Image.new("RGB", (6000, 4500), "white"))
    assert max(img.size) == ocr.MAX_SIDE
    assert img.mode == "L"


def test_small_image_is_not_upscaled():
    assert ocr.preprocess(Image.new("RGB", (400, 300), "white")).size == (400, 300)


@pytest.mark.parametrize("line,noise", [
    ("| =S", True), ("==", True), ("ae", True), ("Car�", True),
    ("Bus", False), ("ACK", False), ("3", False), ("3. Visit Brightspace", False),
    ("(SEQ=100 CTL=SYN)", False), ("25.1", False),
])
def test_noise_filter(line, noise):
    assert ocr.is_noise(line) is noise
