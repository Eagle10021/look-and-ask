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

## Done (branch `Abdelmounaim-Aouf`)

Real Tesseract OCR, tested on the 8 sample images from PR #3 (`python -m scripts.ocr_eval <samples dir>`
writes `docs/report/ocr-eval.md`).

| Decision | Why (from the evaluation) |
|---|---|
| **`--psm 11`** (sparse text) by default | Most key words found (11/13). Slides, diagrams and tables are scattered labels, not paragraphs; psm 6 found only 6-7/13. A `psm` form field allows 3, 4, 6 or 11 for experiments. |
| Grayscale + `autocontrast`, rotation from EXIF | Same score as raw on clean screenshots, and safer for phone photos. |
| **No upscaling** of small images | Upscaling the small screenshots (e.g. `ice-cream-table.png`, 427 px wide) lost "25.1" and "614"; only photos over 4000 px are shrunk. |
| Noise-line filter (`is_noise`) | Handwritten/dim photos produce many garbage lines ("| =S", "ae"); they are dropped so the LLM gets cleaner context. |
| Transparent PNGs flattened onto white | Otherwise transparent backgrounds become black. |

Known limits (for the report): handwriting (TC10/TC11) is only partly read: "Brightspace" is found,
most other words are not; and `computer-system.png` labels say "Processor", not "CPU"/"memory", so
TC06 relies on the vision description. EasyOCR was not tried; Tesseract is fast enough on the APU
(~150-250 ms per image).

Errors: not an image or empty upload → 400; Tesseract missing → 503 with an install hint;
`/health` reports the Tesseract version (`ok: false` if missing). Tests: `python -m pytest tests`.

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
