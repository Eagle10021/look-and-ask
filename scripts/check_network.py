"""Checks that this laptop can reach the Look & Ask services it needs, and how fast.

    python -m scripts.check_network              uses the layout in config/config.yaml
    python -m scripts.check_network --tries 10   more round trips for the latency figure

Run it on every laptop once all the services are started; see docs/network.md. For each service in
the layout it opens a TCP connection to the port, calls it a few times and prints the median round
trip. A failure comes with the usual cause. Services on other laptops that nothing on this laptop
calls are still shown, but do not count as failures (for example the RTX 5070 laptop never calls
the orchestrator). It also prints the address other laptops should use for this one.

Exit code 0 when every connection this laptop needs works, 1 otherwise.
"""
from __future__ import annotations

import argparse
import json
import socket
import statistics
import time

import httpx

from services.common import config

# which services each service calls
CALLS = {"orchestrator": ["ocr", "llm_vision", "stt"], "webui": ["orchestrator", "stt"]}
PATHS = {"webui": "/"}  # Gradio has no /health; its page is enough

TIMEOUT_HINT = ("no reply: wrong address, the port is closed in that laptop's firewall (or its network "
                "is set to Public), or this network keeps laptops apart (common on campus Wi-Fi)")
REFUSED_HINT = "that laptop replied, but nothing listens on the port: start its services (run.ps1 / run.sh)"
NAME_HINT = "the name does not resolve: check the spelling, or that Tailscale runs on both laptops"
UNREACHABLE_HINT = "no route to that address: are both laptops on the same network?"
LOCAL_HINT = r"not running on this laptop: start its services (.\run.ps1 or ./run.sh)"


def tcp_check(host: str, port: int, timeout: float) -> tuple[str | None, float | None]:
    """(problem, connect time in ms)."""
    start = time.perf_counter()
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return None, (time.perf_counter() - start) * 1000
    except socket.gaierror:
        return NAME_HINT, None
    except ConnectionRefusedError:
        return REFUSED_HINT, None
    except (socket.timeout, TimeoutError):
        return TIMEOUT_HINT, None
    except OSError as e:
        unreachable = getattr(e, "winerror", None) in (10051, 10065) or e.errno in (101, 113)
        return UNREACHABLE_HINT if unreachable else f"{type(e).__name__}: {e}", None


def http_check(url: str, tries: int) -> tuple[str | None, float | None, str]:
    """(problem, median round trip in ms, note from the reply)."""
    times, body = [], None
    try:
        with httpx.Client(timeout=5.0, trust_env=False) as client:
            for _ in range(tries):
                start = time.perf_counter()
                r = client.get(url)
                times.append((time.perf_counter() - start) * 1000)
                r.raise_for_status()
                body = r
    except httpx.HTTPStatusError as e:
        return f"HTTP {e.response.status_code} from {url}", None, ""
    except httpx.HTTPError as e:
        return f"{type(e).__name__}: {e}", None, ""
    note = ""
    if "json" in body.headers.get("content-type", ""):
        data = body.json()
        if data.get("ok") is False:
            note = "running, but reports a problem: " + json.dumps(data)
        elif data.get("model_loaded") is False:
            note = "running; the Whisper model is still loading"
    return None, statistics.median(times), note


def model_server_check(cfg: dict) -> tuple[bool, str]:
    """The model server is only reachable from its own laptop, so this runs where llm_vision runs."""
    backend = cfg["backend"]
    try:
        r = httpx.get(f"{backend['base_url'].rstrip('/')}/models", timeout=5.0, trust_env=False)
        r.raise_for_status()
        ids = {m.get("id") for m in r.json().get("data", [])}
    except (httpx.HTTPError, ValueError) as e:
        return False, (f"FAIL: not reachable at {backend['base_url']} ({type(e).__name__}); start "
                       "Ollama (`ollama serve`, or the tray app) or the model server set under backend:")
    missing = sorted({backend["model"], backend["vision_model"]} - ids)
    if missing:
        return False, f"FAIL: running, but missing {', '.join(missing)}; `ollama pull {missing[0]}`"
    return True, f"OK ({backend['model']} available)"


def address_towards(host: str) -> str | None:
    """This laptop's address on the route to `host` (no packet is sent)."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect((host, 9))
            return s.getsockname()[0]
    except OSError:
        return None


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--tries", type=int, default=5, help="round trips per service (default 5)")
    p.add_argument("--timeout", type=float, default=3.0, help="seconds to wait for a connection")
    args = p.parse_args()

    cfg = config.load()
    me = cfg["this_device"]
    local = config.local_services(cfg)
    needed = set(local) | {callee for s in local for callee in CALLS.get(s, [])}
    print(f"Layout {cfg['layout']}; this laptop is '{me}' ({cfg['devices'][me].get('label', '')}), "
          f"running: {', '.join(local) or 'nothing'}")

    others = {d: info["host"] for d, info in cfg["devices"].items() if d != me}
    for device, host in others.items():
        mine = None if host.startswith("127.") else address_towards(host)
        if mine:
            print(f"  Address of this laptop on the way to {device} ({host}): {mine}")
    print()

    failures = 0
    print(f"{'service':<13}{'laptop':<9}{'url':<30}{'connect':>9}{'round trip':>12}  result")
    for service in config.SERVICES:
        device = cfg["services"][service]["device"]
        url = config.url_of(cfg, service)
        host, port = config.host_of(cfg, service), config.port_of(cfg, service)
        problem, connect_ms = tcp_check(host, port, args.timeout)
        if problem and device == me:
            problem = LOCAL_HINT  # no network involved: the service is simply not running
        rtt_ms, note = None, ""
        if not problem:
            problem, rtt_ms, note = http_check(url + PATHS.get(service, "/health"), args.tries)
        if problem and service in needed:
            failures += 1
            result = f"FAIL: {problem}"
        elif problem:
            result = f"not reachable, not needed from here ({problem.split(':')[0]})"
        else:
            result = f"OK{'; ' + note if note else ''}"
        connect = f"{connect_ms:.0f} ms" if connect_ms is not None else "-"
        rtt = f"{rtt_ms:.0f} ms" if rtt_ms is not None else "-"
        print(f"{service:<13}{device:<9}{url:<30}{connect:>9}{rtt:>12}  {result}")

    if "llm_vision" in local:
        ok, message = model_server_check(cfg)
        failures += not ok
        print(f"\nModel server for llm_vision: {message}")
    print("\nReady: everything this laptop needs works." if not failures
          else f"\n{failures} problem(s) to fix (see FAIL above), then run this again.")
    raise SystemExit(1 if failures else 0)


if __name__ == "__main__":
    main()
