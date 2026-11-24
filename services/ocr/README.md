# OCR guide (M3, Abdelmounaim)

Goal: read the printed text from a photo of a page (text recognition). The text goes to the LLM as
context, so accuracy on real phone photos matters more than speed.

## Tools and what each is for

| Tool | Used for |
|---|---|
| **Tesseract** (program, installed by `installer\install.bat` on Windows or the package manager on Linux) | The OCR engine itself. On Windows the path may need setting: `tesseract_cmd` in `config/config.yaml`. |
| **pytesseract** (`requirements/ocr.txt`) | Python wrapper: `pytesseract.image_to_string(image, config="--psm 6")`. |
| **Pillow** (`requirements/ocr.txt`) | Opens the image and cleans it before OCR: `ImageOps.exif_transpose` (fixes phone rotation), grayscale, `ImageOps.autocontrast`, upscaling small images. |
| **EasyOCR** (optional, commented out in `requirements/ocr.txt`) | Alternative engine that handles angled or low-light photos better, but pulls in PyTorch and is slower on an APU. Try it only if Tesseract struggles on the sample photos. |
| **FastAPI** | The service wrapper (already written). |

The OCR service runs on the APU laptop in both multi-laptop layouts, so it must work on CPU only.

## Already in place

`services/ocr/app.py` returns fixed text. The comment next to `TODO(M3)` shows the Tesseract call.

## What to build

1. **Real OCR** with Tesseract through pytesseract, replacing the stub text.
2. **Preprocessing.** Fix rotation, convert to grayscale, boost contrast, upscale small images.
   Compare results with and without each step on the photos in `samples/`.
3. **Page segmentation modes.** Try `--psm 3` (automatic) and `--psm 6` (single block); pick the one
   that reads handouts best, and note why.
4. **Compare with EasyOCR** on the angled or dim photos if time allows, and record the winner for the
   report.
5. **Empty result.** Return `{"text": ""}` when nothing is found; the orchestrator still works because
   the vision description is a second source.
6. **Remove `"stub": True`** from real responses.

## Contract

```
POST /ocr   multipart field `image`  ->  {"text": "..."}
GET  /health
```

## Run and test

```
./run.sh                 # or .\run.ps1; set run_here: [ocr] in config/config.yaml to run only this service
curl -F image=@samples/<photo>.jpg http://127.0.0.1:8003/ocr
```

Branch: `ocr`.

## Orchestrator (also M3)

The orchestrator (`services/orchestrator/app.py`) already runs OCR, image description and
speech-to-text in parallel, builds the question, calls `/answer` and times every step. See
`services/orchestrator/README.md` for what remains.
