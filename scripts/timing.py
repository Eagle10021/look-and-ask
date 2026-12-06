"""Measures how long each step of /ask takes in the current layout and writes
docs/report/network-timing.md, so single-device, two-laptop and three-laptop runs can be compared.

    python -m scripts.timing                     3 rounds of the sample test cases
    python -m scripts.timing --rounds 5
    python -m scripts.timing --orchestrator http://192.168.50.11:8010     from another laptop

Sends each sample photo with its recorded question to the orchestrator, the same request as the web
UI's Ask button, after one untimed request that loads the models. The orchestrator replies with
its layout and the time of each step: OCR, image description and speech-to-text run at the same
time, then the answer. Results are kept per layout in docs/report/timing-runs.json (a new run
replaces the earlier one of the same layout) and the report is rebuilt from every layout measured.
"""
from __future__ import annotations

import argparse
import json
import statistics
import time
from datetime import datetime
from pathlib import Path

import httpx
import yaml

from services.common import config

SAMPLES = config.ROOT / "samples"
RESULTS = config.ROOT / "docs" / "report" / "timing-runs.json"
REPORT = config.ROOT / "docs" / "report" / "network-timing.md"

# test cases in samples/test-plan.md that have a photo and a recorded question
CASES = [
    ("TC01", "tcp-connection.png", "tcp-connection.mp3"),
    ("TC02", "tcp-connection.png", "tcp-step2.mp3"),
    ("TC03", "tcp-termination.png", "tcp-termination.mp3"),
    ("TC06", "computer-system.png", "computer-system.mp3"),
    ("TC07", "ice-cream-table.png", "ice-cream-table.mp3"),
    ("TC08", "ghg-table.png", "ghg-table.mp3"),
    ("TC09", "ghg-chart.png", "ghg-chart.mp3"),
    ("TC10", "computer-lab-straight.jpeg", "computer-lab.mp3"),
    ("TC11", "computer-lab-angled.jpeg", "computer-lab.mp3"),
]
STEPS = [("ocr", "OCR"), ("vision", "Image description"), ("stt", "Speech-to-text"),
         ("llm", "Answer"), ("total", "Total (orchestrator)"), ("client", "Total (client)")]
LAYOUT_ORDER = ["single-device", "two-laptops", "three-laptops"]


def ask(client: httpx.Client, url: str, image: str, audio: str) -> tuple[dict, int]:
    files = {"image": (image, (SAMPLES / image).read_bytes()),
             "audio": (audio, (SAMPLES / audio).read_bytes())}
    start = time.perf_counter()
    r = client.post(f"{url}/ask", files=files)
    client_ms = round((time.perf_counter() - start) * 1000)
    r.raise_for_status()
    return r.json(), client_ms


def error_of(e: httpx.HTTPError) -> str:
    if isinstance(e, httpx.HTTPStatusError):
        try:
            return f"HTTP {e.response.status_code}: {e.response.json().get('detail')}"
        except ValueError:
            return f"HTTP {e.response.status_code}"
    return f"{type(e).__name__}: {e}"


def placement(layout: str) -> dict[str, str]:
    """service -> label of the laptop it runs on, from config/<layout>.yaml (kept in Git)."""
    data = yaml.safe_load((config.CONFIG_DIR / f"{layout}.yaml").read_text(encoding="utf-8"))
    return {s: data["devices"][v["device"]].get("label", v["device"]) for s, v in data["services"].items()}


def measure(url: str, rounds: int) -> dict:
    results, layout = [], None
    with httpx.Client(timeout=300.0, trust_env=False) as client:
        print(f"Warm-up request to {url} (loads the models; not counted)...", flush=True)
        try:
            body, ms = ask(client, url, CASES[0][1], CASES[0][2])
        except httpx.HTTPError as e:
            raise SystemExit(f"The orchestrator at {url} failed: {error_of(e)}\n"
                             "Check the services first: python -m scripts.check_network")
        layout = body["layout"]
        print(f"  layout {layout}, {ms} ms", flush=True)
        for rnd in range(1, rounds + 1):
            for case, image, audio in CASES:
                row = {"round": rnd, "case": case, "image": image, "audio": audio}
                try:
                    body, ms = ask(client, url, image, audio)
                    row.update(timings_ms={**body["timings_ms"], "client": ms},
                               transcript=body["transcript"], warnings=body["warnings"])
                    shown = "  ".join(f"{k} {v}" for k, v in row["timings_ms"].items())
                    print(f"  round {rnd} {case}: {shown}", flush=True)
                except httpx.HTTPError as e:
                    row["error"] = error_of(e)
                    print(f"  round {rnd} {case}: FAILED {row['error']}", flush=True)
                results.append(row)
    return {"layout": layout, "measured": datetime.now().isoformat(timespec="minutes"),
            "orchestrator": url, "rounds": rounds, "placement": placement(layout), "results": results}


def median(rows: list[dict], step: str) -> str:
    values = [r["timings_ms"][step] for r in rows if step in r.get("timings_ms", {})]
    return str(round(statistics.median(values))) if values else "-"


def report(runs: dict) -> list[str]:
    layouts = sorted(runs, key=lambda l: LAYOUT_ORDER.index(l) if l in LAYOUT_ORDER else 99)
    lines = [
        "# Timing by layout (M2)", "",
        "Generated by `python -m scripts.timing` from `docs/report/timing-runs.json`. Each run sends the "
        f"{len(CASES)} sample test cases that have a photo and a recorded question to the orchestrator, "
        "a few rounds each, after one untimed request that loads the models. Values are medians in "
        "milliseconds. OCR, image description and speech-to-text run at the same time, so the "
        "orchestrator total is about the slowest of those three plus the answer. *Total (client)* "
        "also includes sending the photo and recording to the orchestrator. Setup: "
        "[docs/network.md](../network.md).", "",
        "## Median time per step (ms)", "",
        "| Layout | Measured | Requests | " + " | ".join(name for _, name in STEPS) + " | Failed |",
        "|---|---|---|" + "---|" * len(STEPS) + "---|",
    ]
    for layout in layouts:
        run = runs[layout]
        ok = [r for r in run["results"] if "timings_ms" in r]
        failed = len(run["results"]) - len(ok)
        lines.append(f"| {layout} | {run['measured'].replace('T', ' ')} | {len(ok)} | "
                     + " | ".join(median(ok, step) for step, _ in STEPS) + f" | {failed} |")
    lines += ["", "## Where each service ran", "",
              "| Layout | OCR | LLM and vision | Speech-to-text | Orchestrator and web UI |", "|---|---|---|---|---|"]
    for layout in layouts:
        place = runs[layout]["placement"]
        lines.append(f"| {layout} | {place['ocr']} | {place['llm_vision']} | {place['stt']} | {place['orchestrator']} |")
    for layout in layouts:
        run = runs[layout]
        lines += ["", f"## {layout}: per test case (median ms over {run['rounds']} rounds)", "",
                  "| Case | Photo | Recording | " + " | ".join(name for _, name in STEPS) + " |",
                  "|---|---|---|" + "---|" * len(STEPS)]
        for case, image, audio in CASES:
            rows = [r for r in run["results"] if r["case"] == case and "timings_ms" in r]
            lines.append(f"| {case} | `{image}` | `{audio}` | " + " | ".join(median(rows, s) for s, _ in STEPS) + " |")
        problems = [r for r in run["results"] if "error" in r or r.get("warnings")]
        if problems:
            lines += ["", "Errors and warnings:", ""]
            lines += [f"- round {r['round']} {r['case']}: {r.get('error') or '; '.join(r['warnings'])}"
                      for r in problems]
    lines.append("")
    return lines


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--rounds", type=int, default=3)
    p.add_argument("--orchestrator", help="orchestrator URL (default: from config/config.yaml)")
    p.add_argument("--results", default=str(RESULTS))
    p.add_argument("--out", default=str(REPORT))
    args = p.parse_args()

    url = (args.orchestrator or config.url_of(config.load(), "orchestrator")).rstrip("/")
    run = measure(url, args.rounds)
    results = Path(args.results)
    runs = json.loads(results.read_text(encoding="utf-8")) if results.exists() else {}
    runs[run["layout"]] = run
    results.parent.mkdir(parents=True, exist_ok=True)
    results.write_text(json.dumps(runs, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    out = Path(args.out)
    out.write_text("\n".join(report(runs)), encoding="utf-8", newline="\n")
    failed = sum("error" in r for r in run["results"])
    print(f"\n{run['layout']}: {len(run['results']) - failed} requests timed, {failed} failed. "
          f"Saved {results.name}; report {out}")


if __name__ == "__main__":
    main()
