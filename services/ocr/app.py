"""OCR service: text recognition. Owner: M3 (Abdelmounaim).

    GET  /health
    POST /ocr     multipart field `image` (+ optional form field `psm`)
                  ->  {"text": "...", "psm": int, "ms": int, "bytes": int}

Runs Tesseract (through pytesseract) on CPU, after a light clean-up of the photo: fix phone
rotation, grayscale, stretch contrast, and resize so text is a size Tesseract reads well.
Numbered blue-ruled notebook pages also receive automatic text-region detection and
line-level OCR candidates. The candidate replaces the normal result only when it preserves
more numbered lines. No expected words or fixed image coordinates are used.
An image with no readable text returns {"text": ""}; the orchestrator still has the vision
description to work with.
"""
from __future__ import annotations

import io
import re
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np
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


def ruled_text(image):
    rgb=np.array(image.convert('RGB'))
    h,w=rgb.shape[:2]
    if max(h,w)>1600:
        scale=1600/max(h,w);rgb=cv2.resize(rgb,(round(w*scale),round(h*scale)))
    h,w=rgb.shape[:2];g=cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY)
    hsv=cv2.cvtColor(rgb,cv2.COLOR_RGB2HSV)
    blue=cv2.inRange(hsv,np.array([85,25,0]),np.array([145,255,240]))
    lines=cv2.HoughLinesP(blue,1,np.pi/1800,90,minLineLength=max(180,round(w*.18)),maxLineGap=30)
    if lines is None:return None
    rules=[]
    for x1,y1,x2,y2 in lines.reshape(-1,4):
        if abs(y2-y1)<abs(x2-x1)*.3:rules.append((int(x1),int(y1),int(x2),int(y2)))
    # A page must contain several distinct long, nearly horizontal blue lines.
    heights=sorted((y1+y2)/2 for x1,y1,x2,y2 in rules)
    distinct=[]
    for y in heights:
        if not distinct or y-distinct[-1]>12:distinct.append(y)
    if len(distinct)<6:return None
    paper=cv2.inRange(hsv,np.array([0,0,100]),np.array([179,100,255]))
    n,labels,stats,_=cv2.connectedComponentsWithStats(paper)
    if n<2:return None
    index=1+np.argmax(stats[1:,cv2.CC_STAT_AREA])
    if stats[index,cv2.CC_STAT_AREA]<h*w*.2:return None
    paper=np.uint8(labels==index)*255
    paper=cv2.morphologyEx(paper,cv2.MORPH_CLOSE,np.ones((31,31),np.uint8))
    paper=cv2.erode(paper,np.ones((15,15),np.uint8))
    lm=np.zeros_like(g)
    for x1,y1,x2,y2 in rules:cv2.line(lm,(x1,y1),(x2,y2),255,5)
    ink=np.uint8((g<90)&(paper>0))*255
    ink[(lm>0)&(g>75)]=0
    n,labels,stats,_=cv2.connectedComponentsWithStats(ink)
    components=[]
    for x,y,cw,ch,area in stats[1:]:
        if area>25 and 12<ch<140 and 4<cw<240:
            components.append(tuple(map(int,(x,y,cw,ch))))
    groups=[]
    for rect in sorted(components,key=lambda b:b[1]+b[3]/2):
        cy=rect[1]+rect[3]/2
        matching=[group for group in groups if abs(cy-np.median([r[1]+r[3]/2 for r in group]))<45]
        if matching:matching[-1].append(rect)
        else:groups.append([rect])
    tasks=[]
    valid_groups=[]
    for group in groups:
        if len(group)<3:continue
        x=min(r[0] for r in group);y=min(r[1] for r in group)
        x2=max(r[0]+r[2] for r in group);y2=max(r[1]+r[3] for r in group)
        if x2-x<150:continue
        valid_groups.append((x,y,x2,y2,group))
    # Bound the extra work on unusual/noisy uploads.
    if not 2<=len(valid_groups)<=12:return None
    for j,(x,y,x2,y2,group) in enumerate(valid_groups):
        slopes=[((b[1]+b[3])-(a[1]+a[3]))/((b[0]+b[2]/2)-(a[0]+a[2]/2))
                for a in group for b in group if b[0]-a[0]>150]
        angle=float(np.degrees(np.arctan(np.median(slopes)))) if slopes else 0.
        angle=max(-15.,min(15.,angle))
        for threshold in (90,110):
            crop=np.where(g[max(0,y-12):min(h,y2+12),max(0,x-12):min(w,x2+12)]<threshold,0,255).astype('uint8')
            for rot in (0.,angle):
                candidate=crop
                if rot:
                    matrix=cv2.getRotationMatrix2D((crop.shape[1]/2,crop.shape[0]/2),rot,1)
                    candidate=cv2.warpAffine(crop,matrix,(crop.shape[1],crop.shape[0]),borderValue=255)
                for psm in (7,13):tasks.append((j,candidate,psm))
    def recognize(task):
        j,candidate,psm=task
        d=pytesseract.image_to_data(candidate,lang='eng',config=f'--psm {psm}',output_type=pytesseract.Output.DICT,timeout=12)
        words=[(text,float(conf)) for text,conf in zip(d['text'],d['conf']) if text.strip() and float(conf)>=0]
        text=' '.join(text for text,_ in words)
        count=sum(len(text) for text,_ in words)
        confidence=sum(conf*len(text) for text,conf in words)/max(1,count)
        return j,text,confidence
    best={}
    with ThreadPoolExecutor(max_workers=4) as executor:
        for j,text,confidence in executor.map(recognize,tasks):
            if text and (j not in best or confidence>best[j][1]):best[j]=(text,confidence)
    usable=[(j,text,score) for j,(text,score) in best.items() if score>=35]
    if len(usable)<2:return None
    return '\n'.join(text for j,text,score in sorted(usable))


def numbered_lines(text: str) -> int:
    """Count preserved list structure, without expecting any particular words."""
    return sum(bool(re.match(r"^\s*[^\w\d]*\d+[.)]\s+\w", line)) for line in text.splitlines())


def run_ocr(data: bytes, psm: int = DEFAULT_PSM,
            steps: tuple[str, ...] = PREPROCESS_STEPS) -> str:
    original = open_image(data)
    img = preprocess(original, steps)
    text = clean_text(pytesseract.image_to_string(img, lang="eng", config=f"--psm {psm}"))
    # Preserve the evaluated default for diagrams, tables and ordinary photos.
    # Only use the ruled-paper candidate if it recovers more numbered lines.
    if psm == DEFAULT_PSM and steps == PREPROCESS_STEPS:
        try:
            candidate = ruled_text(ImageOps.exif_transpose(original))
        except (cv2.error, RuntimeError):
            candidate = None  # An optional enhancement must not discard the original OCR.
        if candidate:
            candidate = clean_text(candidate)
            if numbered_lines(candidate) >= 2 and numbered_lines(candidate) > numbered_lines(text):
                return candidate
    return text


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
