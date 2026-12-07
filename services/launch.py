"""Starts the services that the config places on this laptop.

    python -m services.launch            start them (Ctrl+C stops all)
    python -m services.launch --install  pip-install the requirements of those services
    python -m services.launch --list     print the layout, this laptop's services and every URL
"""
from __future__ import annotations

import signal
import subprocess
import sys
import time

from services.common import config

REQUIREMENTS = config.ROOT / "requirements"


def command_for(cfg: dict, service: str) -> list[str]:
    if service == "webui":
        return [sys.executable, "-m", "services.webui.app"]
    return [sys.executable, "-m", "uvicorn", f"services.{service}.app:app",
            "--host", "0.0.0.0", "--port", str(config.port_of(cfg, service))]


def install(cfg: dict) -> None:
    files = [REQUIREMENTS / "base.txt"]
    for service in config.local_services(cfg):
        files.append(REQUIREMENTS / f"{service}.txt")
        if service == "webui":
            files.append(REQUIREMENTS / "piper.txt")      # Read answer aloud
        if service == "stt" and cfg["cuda"]:
            files.append(REQUIREMENTS / "stt-cuda.txt")
    args = [sys.executable, "-m", "pip", "install"]
    for f in files:
        args += ["-r", str(f)]
    print("Installing:", ", ".join(f.name for f in files), flush=True)
    raise SystemExit(subprocess.call(args, cwd=config.ROOT))


def show(cfg: dict) -> None:
    print(f"Layout: {cfg['layout']}   This laptop: {cfg['this_device']}")
    for service in config.SERVICES:
        device = cfg["services"][service]["device"]
        here = "  <- runs here" if service in config.local_services(cfg) else ""
        print(f"  {service:<13} {device:<9} {config.url_of(cfg, service)}{here}")
    print(f"Model server for llm_vision: {cfg['backend']['base_url']} ({cfg['backend']['model']})")


def _stop(*_) -> None:
    raise KeyboardInterrupt


def run(cfg: dict) -> None:
    services = config.local_services(cfg)
    if not services:
        raise SystemExit(f"No services are placed on '{cfg['this_device']}' in layout '{cfg['layout']}'.")
    show(cfg)
    procs = {s: subprocess.Popen(command_for(cfg, s), cwd=config.ROOT) for s in services}
    # a closed terminal window or a kill stops the children too, not just Ctrl+C
    for sig in (signal.SIGTERM, getattr(signal, "SIGBREAK", None)):
        if sig is not None:
            signal.signal(sig, _stop)
    try:
        while True:
            for name, proc in procs.items():
                if proc.poll() is not None:
                    raise SystemExit(f"{name} stopped (exit code {proc.returncode}); stopping the rest.")
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        for proc in procs.values():
            if proc.poll() is None:
                proc.terminate()
        for proc in procs.values():
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()


def main() -> None:
    cfg = config.load()
    if "--install" in sys.argv:
        install(cfg)
    elif "--list" in sys.argv:
        show(cfg)
    else:
        run(cfg)


if __name__ == "__main__":
    main()
