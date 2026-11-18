# Look & Ask

A distributed voice and vision study assistant for CST8327 (Fall 2026). A student photographs a page,
asks a spoken question about it, and gets a plain-language answer on screen. It combines text
recognition (OCR), text generation (LLM), image recognition (vision model) and voice recognition
(Whisper), each as a small HTTP service.

## Team

| | Member | Owns | GitHub |
|---|---|---|---|
| M1 | Arshdeep Sahota | LLM and vision service, repo, architecture | Eagle10021 |
| M2 | Sabit Naim | Speech-to-text, network setup | (pending) |
| M3 | Abdelmounaim (Mano) Aouf | Orchestrator, OCR | Abdelmounaim-Aouf |
| M4 | Syed Razi | Web UI, proposal and report editor | Syed-Razi |
| M5 | Yasar Yalcin | Test data, voice generation (stretch), presentation | yasaryalcin314 |

## Setup

**Windows:** double-click `installer\install.bat`. It installs Python 3.12 if needed and opens a setup
page for choosing the layout, which laptop this is and what to install (Git, Tesseract, Ollama,
LM Studio, Tailscale, the Python packages, firewall ports). **Start services** on that page, or
`.\run.ps1` at any later time, starts this laptop's part.

**Linux / macOS:** copy `config/config.example.yaml` to `config/config.yaml`, edit it, then run
`./run.sh` (it creates `.venv` and installs the right packages on first run).

`./run.sh --list` (or `.\run.ps1 -List`) shows which services run on this laptop and every URL.

## Layouts

Every laptop in a demo uses the same layout; `config/config.yaml` says which one and which laptop
this is.

| Service | Port | single-device | two-laptops | three-laptops |
|---|---|---|---|---|
| Web UI (Gradio) | 7860 | this laptop | APU | APU |
| Orchestrator | 8000 | this laptop | APU | APU |
| LLM and vision | 8001 | this laptop | RTX 3060 | RTX 3060 |
| Speech-to-text | 8002 | this laptop | RTX 3060 | RTX 5070 |
| OCR | 8003 | this laptop | APU | APU |

The LLM and vision service calls an OpenAI-compatible model server (Ollama on port 11434 by default;
llama.cpp or LM Studio work too, set under `backend:` in `config/config.yaml`).

## Services

Each service starts as a **stub** that returns fixed output, so the whole flow works from day one.
Each owner replaces their stub (search for `TODO(M<n>)` in their `app.py`):

```
services/
  common/config.py      reads the layout; url_of("ocr") etc.
  launch.py             starts this laptop's services
  llm_vision/app.py     POST /describe (image), POST /answer (question + context)   M1
  stt/app.py            POST /transcribe (audio)                                     M2
  ocr/app.py            POST /ocr (image)                                            M3
  orchestrator/app.py   POST /ask (image, audio or typed question), GET /status      M3
  webui/app.py          Gradio page that calls /ask                                  M4
```

Every service also answers `GET /health`.

## Branches

`main` holds working code only and changes through pull requests. Each member has a branch named
after their GitHub username, and each service has a feature branch: `stt`, `vision-llm`, `ocr`,
`orchestrator`, plus `documentation`.

## Folders

```
docs/        proposal, report and presentation
services/    the five services above
config/      layouts (in Git) and this laptop's config.yaml (not in Git)
installer/   Windows setup page
samples/     test photos and recorded questions
```
