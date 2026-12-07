# Look & Ask

A distributed voice and vision study assistant for CST8327 (Fall 2026). A student photographs a page,
asks a spoken question about it, and gets a plain-language answer on screen. It combines text
recognition (OCR), text generation (LLM), image recognition (vision model) and voice recognition
(Whisper), each as a small HTTP service.

## Team

| | Member | Owns | GitHub |
|---|---|---|---|
| M1 | Arshdeep Sahota | LLM and vision service, repo, architecture | Eagle10021 |
| M2 | Sabit Naim | Speech-to-text, network setup | sniM7 |
| M3 | Abdelmounaim (Mano) Aouf | Orchestrator, OCR | Abdelmounaim-Aouf |
| M4 | Syed Razi | Web UI, proposal and report editor | Syed-Razi |
| M5 | Yasar Yalcin | Test data, voice generation (stretch), presentation | yasaryalcin314 |

## Status

All five services are real (OCR, speech-to-text, LLM and vision, orchestrator, web UI), and the
web UI can read the answer aloud with Piper. The final report is in `docs/report` and the slides
are in `docs/presentation`. The checklist follows the work plan in the proposal; tick a box
in the pull request that finishes the item.

| Done | Item | Weeks | Owner | Branch |
|---|---|---|---|---|
| [x] | Repo, branches, folder structure, config files, Windows setup page | 10 | M1 | `main` |
| [x] | Proposal drafted (`docs/proposal`) | 10-11 | M1, M3, M4 | `documentation` |
| [x] | LLM and vision service: call the model server for `/describe` and `/answer` | 11-12 | M1 | `vision-llm` |
| [x] | Speech-to-text service: faster-whisper for `/transcribe` | 11-12 | M2 | `stt` |
| [x] | OCR service: real text recognition for `/ocr` | 11-12 | M3 | `Abdelmounaim-Aouf` |
| [x] | Orchestrator: run OCR, vision and speech in parallel, then ask the LLM | 11-12 | M3 | `orchestrator` |
| [x] | Web UI: Gradio page and editable transcript | 11-12 | M4 | `Syed-Razi` |
| [x] | Test samples (photos, audio clips) and test plan in `samples/` | 11 | M5 | `yasaryalcin314` |
| [ ] | Three-laptop network setup and timing tests (layouts and guide ready, not run yet) | 12 | M2 | `sabit` |
| [x] | Integration testing and fixes | 12 | M1 | `main` |
| [x] | Voice generation with Piper (stretch) | 12 | M5 | `yasaryalcin314` |
| [x] | Final report (`docs/report`) | 12-13 | M4 | `documentation` |
| [ ] | Presentation slides, demo script and video (`docs/presentation`) | 12-13 | M5 | `documentation` |

Core scope is the full flow (photo, spoken question, answer) on one laptop. The three-laptop split
and Piper voice output are stretch goals and start only after the core demo works.

### Guides for each owner

Each guide lists the tools to use, what each is for, what to build, the contract other services
depend on, and how to test.

| Owner | Guide |
|---|---|
| M1 Arshdeep: LLM and vision | [services/llm_vision/README.md](services/llm_vision/README.md) |
| M2 Sabit: speech-to-text, network setup | [services/stt/README.md](services/stt/README.md) |
| M3 Abdelmounaim: OCR | [services/ocr/README.md](services/ocr/README.md) |
| M3 Abdelmounaim: orchestrator | [services/orchestrator/README.md](services/orchestrator/README.md) |
| M4 Syed: web UI | [services/webui/README.md](services/webui/README.md) |
| M5 Yasar: test data, Piper, presentation | [samples/README.md](samples/README.md) |

## Quick start

1. Have Ollama (the LLM and vision model runs there; `start` also starts a Docker container named `ollama`) and Python 3.12.
2. `git pull` on `main`.
3. **Windows:** double-click `start.bat`. **Linux / macOS:** `./start.sh`.

That runs everything on this one laptop: it installs the packages on first run, downloads the model,
starts all five services and opens the web page. Ctrl+C stops it.

Across laptops, say which one this is: `start.bat two rtx3060`, `./start.sh three apu` (devices:
`apu`, `rtx3060`, `rtx5070`). Add `--cuda` to run Whisper on an NVIDIA GPU. See `docs/network.md`.

## Setup

**Windows:** double-click `installer\install.bat`. It installs Python 3.12 if needed and opens a setup
page for choosing the layout, which laptop this is and what to install (Git, Tesseract, Ollama,
LM Studio, Tailscale, the Python packages, firewall ports). **Start services** on that page, or
`.\run.ps1` at any later time, starts this laptop's part.

**Linux / macOS:** copy `config/config.example.yaml` to `config/config.yaml`, edit it, then run
`./run.sh` (it creates `.venv` and installs the right packages on first run).

`./run.sh --list` (or `.\run.ps1 -List`) shows which services run on this laptop and every URL.

**Two or three laptops:** [docs/network.md](docs/network.md) covers the network, the firewall, a
connection check (`python -m scripts.check_network`) and the timing runs for the report
(`python -m scripts.timing`).

## Layouts

Every laptop in a demo uses the same layout; `config/config.yaml` says which one and which laptop
this is.

| Service | Port | single-device | two-laptops | three-laptops |
|---|---|---|---|---|
| Web UI (Gradio) | 7860 | this laptop | APU | APU |
| Orchestrator | 8010 | this laptop | APU | APU |
| LLM and vision | 8001 | this laptop | RTX 3060 | RTX 3060 |
| Speech-to-text | 8002 | this laptop | RTX 3060 | RTX 5070 |
| OCR | 8003 | this laptop | APU | APU |

The LLM and vision service calls an OpenAI-compatible model server (Ollama on port 11434 by default;
llama.cpp or LM Studio work too, set under `backend:` in `config/config.yaml`).

## Services

Each service began as a stub that returned fixed output, so the whole flow worked from day one;
every stub has since been replaced by the real implementation:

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
