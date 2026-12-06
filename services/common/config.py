"""Reads the network layout and works out where each service runs.

Two files are involved:
  config/<layout>.yaml  shared layouts kept in Git (single-device, two-laptops, three-laptops):
                        which device runs each service, on which port, and the model server
  config/config.yaml    this laptop's own settings, NOT kept in Git (written by the installer, or
                        copied from config/config.example.yaml): the layout to use, which device
                        this laptop is and the address of every laptop

LOOKASK_CONFIG can point at a different local file.
"""
from __future__ import annotations

import os
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
CONFIG_DIR = ROOT / "config"
SERVICES = ("llm_vision", "stt", "ocr", "orchestrator", "webui")


def load() -> dict:
    local_path = Path(os.environ.get("LOOKASK_CONFIG", CONFIG_DIR / "config.yaml"))
    local = yaml.safe_load(local_path.read_text(encoding="utf-8")) if local_path.exists() else {}
    local = local or {}

    layout_name = local.get("layout", "single-device")
    layout_path = CONFIG_DIR / f"{layout_name}.yaml"
    if not layout_path.exists():
        raise SystemExit(f"Unknown layout '{layout_name}': {layout_path} does not exist")
    cfg = yaml.safe_load(layout_path.read_text(encoding="utf-8"))

    cfg["layout"] = layout_name
    for device, host in (local.get("hosts") or {}).items():
        if device in cfg["devices"]:
            cfg["devices"][device]["host"] = str(host)
    cfg["this_device"] = local.get("this_device", next(iter(cfg["devices"])))
    if cfg["this_device"] not in cfg["devices"]:
        raise SystemExit(f"this_device '{cfg['this_device']}' is not in layout '{layout_name}'")
    cfg["run_here"] = local.get("run_here")
    cfg["backend"].update(local.get("backend") or {})
    cfg["cuda"] = bool(local.get("cuda", False))
    cfg["stt_model"] = local.get("stt_model")
    cfg["tesseract_cmd"] = local.get("tesseract_cmd")
    cfg["timeout_s"] = local.get("timeout_s")
    return cfg


def host_of(cfg: dict, service: str) -> str:
    """Address used to reach a service; loopback when it runs on this laptop."""
    device = cfg["services"][service]["device"]
    if device == cfg["this_device"]:
        return "127.0.0.1"
    return cfg["devices"][device]["host"]


def port_of(cfg: dict, service: str) -> int:
    return int(cfg["services"][service]["port"])


def url_of(cfg: dict, service: str) -> str:
    return f"http://{host_of(cfg, service)}:{port_of(cfg, service)}"


def local_services(cfg: dict) -> list[str]:
    """Services to start on this laptop: `run_here` if set, otherwise what the layout places here."""
    if cfg.get("run_here"):
        return [s for s in SERVICES if s in cfg["run_here"]]
    return [s for s in SERVICES if cfg["services"][s]["device"] == cfg["this_device"]]
