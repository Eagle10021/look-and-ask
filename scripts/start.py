"""One-command start: writes config/config.yaml for the chosen mode, checks the model server,
starts this laptop's services and opens the web page.

    python -m scripts.start                  single laptop, everything here (default)
    python -m scripts.start two rtx3060      two-laptops layout, this laptop is rtx3060 (or apu)
    python -m scripts.start three rtx5070    three-laptops layout, this laptop is apu, rtx3060 or rtx5070
    python -m scripts.start --keep           keep the existing config/config.yaml
    options: --cuda (Whisper on the NVIDIA GPU)  --no-browser
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import threading
import time
import webbrowser

import httpx
import yaml

from services import launch
from services.common import config

LAYOUTS = {"single": "single-device", "two": "two-laptops", "three": "three-laptops"}
CONFIG_FILE = config.CONFIG_DIR / "config.yaml"


def write_config(mode: str, device: str, cuda: bool) -> None:
    layout = LAYOUTS[mode]
    layout_cfg = yaml.safe_load((config.CONFIG_DIR / f"{layout}.yaml").read_text(encoding="utf-8"))
    if device not in layout_cfg["devices"]:
        raise SystemExit(f"'{device}' is not a device of {layout}: {', '.join(layout_cfg['devices'])}")
    data = {"layout": layout, "this_device": device, "cuda": cuda}
    old = yaml.safe_load(CONFIG_FILE.read_text(encoding="utf-8")) if CONFIG_FILE.exists() else {}
    for key in ("hosts", "backend", "tesseract_cmd", "timeout_s", "stt_model"):
        if old and key in old:
            data[key] = old[key]          # keep addresses and other local settings
    CONFIG_FILE.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")
    print(f"Wrote {CONFIG_FILE.name}: layout {layout}, this laptop {device}")


def start_ollama_container(base: str) -> None:
    """Starts a stopped Docker container named 'ollama' when nothing answers on the model server URL."""
    try:
        httpx.get(f"{base}/models", timeout=2)
        return
    except httpx.HTTPError:
        pass
    if shutil.which("docker") and subprocess.call(["docker", "start", "ollama"], stdout=subprocess.DEVNULL,
                                                  stderr=subprocess.DEVNULL) == 0:
        print("Started the 'ollama' Docker container.", flush=True)
        time.sleep(4)


def check_model_server(cfg: dict) -> None:
    """Warns early when this laptop should run the LLM but the model server is missing."""
    if "llm_vision" not in config.local_services(cfg):
        return
    base = cfg["backend"]["base_url"].rstrip("/")
    start_ollama_container(base)
    try:
        ids = [m["id"] for m in httpx.get(f"{base}/models", timeout=3).json().get("data", [])]
    except (httpx.HTTPError, ValueError):
        print(f"\nWARNING: no model server at {base}.")
        print("  Install Ollama (https://ollama.com) or start its Docker container, then run:  "
              f"ollama pull {cfg['backend']['model']}")
        print("  The page will open, but answers fail until it runs.\n")
        return
    wanted = {cfg["backend"]["model"], cfg["backend"].get("vision_model")} - {None}
    missing = [m for m in wanted if m not in ids]
    if missing and shutil.which("ollama"):
        for m in missing:
            print(f"Downloading model {m} (first run only)...", flush=True)
            subprocess.call(["ollama", "pull", m])
    elif missing:
        print(f"WARNING: the model server lacks: {', '.join(missing)}")


def ensure_piper_voice() -> None:
    """Downloads the Piper voice for Read answer aloud on first run (about 60 MB)."""
    voice = config.ROOT / "models" / "piper" / "en_US-lessac-medium.onnx"
    if voice.is_file():
        return
    print("Downloading the Piper voice (first run only)...", flush=True)
    if subprocess.call([sys.executable, "-m", "piper.download_voices", "--data-dir",
                        str(voice.parent), voice.stem]) != 0:
        print("WARNING: Piper voice download failed; Read answer aloud will show setup steps.")


def open_page_when_ready(cfg: dict) -> None:
    url = config.url_of(cfg, "webui")
    for _ in range(120):
        try:
            if httpx.get(url, timeout=2).status_code == 200:
                webbrowser.open(url)
                print(f"\nLook & Ask is ready: {url}\n", flush=True)
                return
        except httpx.HTTPError:
            pass
        time.sleep(1)


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    flags = {a for a in sys.argv[1:] if a.startswith("--")}
    mode = args[0] if args else "single"
    if mode not in LAYOUTS:
        raise SystemExit(__doc__)
    if "--keep" not in flags:
        device = args[1] if len(args) > 1 else "local"
        if mode == "single":
            device = "local"
        elif len(args) < 2:
            raise SystemExit(f"Say which laptop this is, e.g.  start {mode} rtx3060")
        write_config(mode, device, "--cuda" in flags)
    cfg = config.load()
    check_model_server(cfg)
    if "webui" in config.local_services(cfg):
        ensure_piper_voice()
    if "webui" in config.local_services(cfg) and "--no-browser" not in flags:
        threading.Thread(target=open_page_when_ready, args=(cfg,), daemon=True).start()
    launch.run(cfg)


if __name__ == "__main__":
    main()
