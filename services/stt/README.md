# Speech-to-text guide (M2, Sabit)

Goal: turn a recorded spoken question into text (voice recognition), and prepare the network setup
for the three-laptop demo.

## Part 1: the service

### Tools and what each is for

| Tool | Used for |
|---|---|
| **faster-whisper** (`faster-whisper==1.2.1`, in `requirements/stt.txt`) | Runs OpenAI Whisper efficiently. Model `small` fits 6 GB VRAM and also runs on CPU with `int8`. |
| `WhisperModel("small", device=..., compute_type=...)` | `cuda` plus `float16` on an NVIDIA GPU, `cpu` plus `int8` otherwise. The stub comment shows the exact call. |
| **NVIDIA cuBLAS and cuDNN** (`requirements/stt-cuda.txt`) | GPU libraries for Windows. `add_cuda_dlls()` in `app.py` already puts them on the DLL search path; install them with `python -m services.launch --install` when `cuda: true`. |
| `model.transcribe(..., language="en", vad_filter=True)` | Fixed language avoids wrong-language guesses; the built-in voice activity filter skips silence and noise. |
| `initial_prompt=` | A short list of course terms ("multimeter, resistor, voltage, breadboard") that nudges Whisper toward technical words. Addresses the risk "Whisper mishears technical terms". |
| **FastAPI** | The service wrapper (already written). |
| Audacity or a phone voice recorder | Records short test questions to try different accents, distances and background noise. |

### What to build

1. **Load the model once** when the service starts, not on every request. Loading takes seconds.
2. **`/transcribe`.** Read the upload, run `model.transcribe` on a `BytesIO` of the bytes, join the
   segment texts and return `{"text": text}`. Browser recordings arrive as `.wav` or `.webm`;
   faster-whisper decodes both.
3. **Compare model sizes** (`base`, `small`, `medium`) on a few recordings and write down speed and
   mistakes. The numbers go into the final report.
4. **CPU fallback.** Confirm the service still works with `cuda: false`.
5. **Remove `"stub": True`** from real responses.

### Contract

```
POST /transcribe   multipart field `audio`  ->  {"text": "..."}
GET  /health
```

## Part 2: three-laptop network setup (week 12)

Layout `three-laptops`: speech-to-text runs on the RTX 5070 laptop (Yasar's), the LLM and vision on
the RTX 3060 laptop, and the orchestrator, OCR and web UI on the APU laptop.

| Task | How |
|---|---|
| Put the laptops on one network | Gigabit switch or shared LAN, or Tailscale names instead of IPs. |
| Tell each laptop the real addresses | `hosts:` in each laptop's own `config/config.yaml` (not in Git). Copy from `config/config.example.yaml`, or let `installer\install.bat` write it. |
| Open the ports on Windows | Firewall rules for 8000, 8002, 8003 and 7860 (the installer page can add them). Port 8001 on the 3060 laptop must be reachable from the APU laptop. |
| Check each service from another laptop | `curl http://<host>:<port>/health`, or the **Check services** button in the web UI. |
| Print the layout | `./run.sh --list` or `.\run.ps1 -List` on every laptop. |
| Measure | The web UI shows per-step timings in each layout; record both for the report. |

Branch for the service: `stt`. Network notes can go in `docs/report` or a new `docs/network.md`.
