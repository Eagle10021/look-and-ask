"""Look & Ask installer: a local web page (page.html) for choosing what this laptop installs and runs.

Started by install.bat, which makes sure Python 3.12 exists first. Uses only the standard
library, because nothing else is installed yet. The page talks to this program over
http://127.0.0.1:<port>/api/...; this program runs winget, pip, Ollama and the firewall
commands and reports progress back.

    py -3.12 installer\\installer.py            normal use (Windows)
    python installer/installer.py --dry-run     any OS: logs the commands instead of running them
"""
from __future__ import annotations

import base64
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CONFIG_DIR = ROOT / "config"
LOG_FILE = HERE / "install.log"
DRY_RUN = "--dry-run" in sys.argv
WINDOWS = sys.platform == "win32"

LAYOUTS = ("single-device", "two-laptops", "three-laptops")
SERVICE_PORTS_FALLBACK = {"webui": 7860, "orchestrator": 8010, "llm_vision": 8001, "stt": 8002, "ocr": 8003}

# winget package ids; `check` finds an existing install
TOOLS = {
    "git":       {"label": "Git", "id": "Git.Git", "check": ["git"]},
    "vscode":    {"label": "VS Code", "id": "Microsoft.VisualStudioCode", "check": ["code"]},
    "tesseract": {"label": "Tesseract OCR", "id": "UB-Mannheim.TesseractOCR", "check": ["tesseract"],
                  "paths": [r"%ProgramFiles%\Tesseract-OCR\tesseract.exe"]},
    "ollama":    {"label": "Ollama", "id": "Ollama.Ollama", "check": ["ollama"],
                  "paths": [r"%LOCALAPPDATA%\Programs\Ollama\ollama.exe"]},
    "lmstudio":  {"label": "LM Studio", "id": "ElementLabs.LMStudio", "check": ["lms"],
                  "paths": [r"%LOCALAPPDATA%\Programs\LM Studio\LM Studio.exe"]},
    "tailscale": {"label": "Tailscale", "id": "Tailscale.Tailscale", "check": ["tailscale"],
                  "paths": [r"%ProgramFiles%\Tailscale\tailscale.exe"]},
}
# winget exit codes that mean "already there", as unsigned 32-bit values
WINGET_ALREADY = {0x8A15002B, 0x8A150061}


# ---------------------------------------------------------------- reading the repo's layouts

def parse_layout(name: str) -> dict:
    """Reads devices and services from config/<name>.yaml (flow-style lines only, no PyYAML yet)."""
    text = (CONFIG_DIR / f"{name}.yaml").read_text(encoding="utf-8")
    devices, services, section = {}, {}, None
    for line in text.splitlines():
        if re.match(r"^\w", line):
            section = line.split(":")[0]
            continue
        m = re.match(r"^\s+(\w+):\s*\{(.*)\}", line)
        if not m:
            continue
        fields = dict(re.findall(r'(\w+):\s*("[^"]*"|[^,]+)', m.group(2)))
        fields = {k: v.strip().strip('"') for k, v in fields.items()}
        if section == "devices":
            devices[m.group(1)] = fields
        elif section == "services":
            services[m.group(1)] = {"device": fields["device"], "port": int(fields["port"])}
    model = re.search(r"^\s+model:\s*(\S+)", text, re.M)
    return {"devices": devices, "services": services, "model": model.group(1) if model else "gemma3:4b"}


def read_local_config() -> dict:
    """Pre-fills the page from an existing config/config.yaml (the simple form this installer writes)."""
    path = CONFIG_DIR / "config.yaml"
    if not path.exists():
        return {}
    text = path.read_text(encoding="utf-8")
    out: dict = {"hosts": {}}
    for key in ("layout", "this_device"):
        m = re.search(rf"^{key}:\s*(\S+)", text, re.M)
        if m:
            out[key] = m.group(1)
    hosts = re.search(r"^hosts:\n((?:\s+.+\n?)+)", text, re.M)
    if hosts:
        out["hosts"] = dict(re.findall(r"^\s+(\w+):\s*(\S+)", hosts.group(1), re.M))
    run_here = re.search(r"^run_here:\s*\[(.*)\]", text, re.M)
    if run_here:
        out["run_here"] = [s.strip() for s in run_here.group(1).split(",") if s.strip()]
    out["cuda"] = bool(re.search(r"^cuda:\s*true", text, re.M))
    return out


# ---------------------------------------------------------------- detecting this laptop

def expand(path: str) -> str:
    return os.path.expandvars(path)


def tool_installed(key: str) -> bool:
    tool = TOOLS[key]
    if any(shutil.which(c) for c in tool["check"]):
        return True
    return any(Path(expand(p)).exists() for p in tool.get("paths", []))


def find_exe(key: str) -> str | None:
    tool = TOOLS[key]
    for c in tool["check"]:
        if shutil.which(c):
            return shutil.which(c)
    for p in tool.get("paths", []):
        if Path(expand(p)).exists():
            return expand(p)
    return None


def gpus() -> list[str]:
    if not WINDOWS:
        return []
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command",
                              "(Get-CimInstance Win32_VideoController).Name"],
                             capture_output=True, text=True, timeout=20).stdout
        return [line.strip() for line in out.splitlines() if line.strip()]
    except (OSError, subprocess.TimeoutExpired):
        return []


def info() -> dict:
    gpu_list = gpus()
    return {
        "dry_run": DRY_RUN,
        "windows": WINDOWS,
        "hostname": socket.gethostname(),
        "gpus": gpu_list,
        "nvidia": any("nvidia" in g.lower() for g in gpu_list) or bool(shutil.which("nvidia-smi")),
        "layouts": {name: parse_layout(name) for name in LAYOUTS},
        "tools": {k: {"label": t["label"], "installed": tool_installed(k)} for k, t in TOOLS.items()},
        "venv": (ROOT / ".venv").exists(),
        "existing": read_local_config(),
    }


# ---------------------------------------------------------------- running the steps

class Job:
    def __init__(self) -> None:
        self.steps: list[dict] = []
        self.log: list[str] = []
        self.running = False
        self.done = False
        self.lock = threading.Lock()

    def say(self, text: str) -> None:
        with self.lock:
            for line in text.rstrip("\n").split("\n"):
                line = line.split("\r")[-1]          # winget progress bars redraw with \r
                if line.strip():
                    self.log.append(line)
            self.log = self.log[-400:]
        with LOG_FILE.open("a", encoding="utf-8") as f:
            f.write(text.rstrip("\n") + "\n")

    def snapshot(self) -> dict:
        with self.lock:
            return {"steps": self.steps, "log": self.log[-120:], "running": self.running, "done": self.done}


job = Job()


def run_cmd(args: list[str], env: dict | None = None, ok_codes: set[int] = frozenset({0})) -> tuple[bool, int]:
    job.say("> " + " ".join(f'"{a}"' if " " in a else a for a in args))
    if DRY_RUN:
        time.sleep(0.4)
        return True, 0
    try:
        proc = subprocess.Popen(args, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, encoding="utf-8", errors="replace", env=env,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except OSError as e:
        job.say(f"Could not start: {e}")
        return False, -1
    for line in proc.stdout:
        job.say(line)
    code = proc.wait() & 0xFFFFFFFF
    return code in ok_codes, code


def find_python() -> list[str]:
    """Command that runs Python 3.12 (the launcher is not on PATH right after a fresh install)."""
    if not WINDOWS:
        return [sys.executable]
    for launcher in (shutil.which("py"), expand(r"%LOCALAPPDATA%\Programs\Python\Launcher\py.exe"),
                     expand(r"%WINDIR%\py.exe")):
        if launcher and Path(launcher).exists():
            return [launcher, "-3.12"]
    direct = Path(expand(r"%LOCALAPPDATA%\Programs\Python\Python312\python.exe"))
    return [str(direct)] if direct.exists() else [sys.executable]


def venv_python() -> str:
    return str(ROOT / ".venv" / ("Scripts/python.exe" if WINDOWS else "bin/python"))


def write_config(choice: dict, layout: dict) -> None:
    lines = ["# Written by the Look & Ask installer (installer/install.bat). Not kept in Git.",
             f"layout: {choice['layout']}",
             f"this_device: {choice['this_device']}"]
    hosts = {d: h for d, h in choice.get("hosts", {}).items() if d in layout["devices"] and h.strip()}
    if hosts and choice["layout"] != "single-device":
        lines.append("hosts:")
        lines += [f"  {d}: {h.strip()}" for d, h in hosts.items()]
    placed = sorted(s for s, v in layout["services"].items() if v["device"] == choice["this_device"])
    if sorted(choice["services"]) != placed:
        lines.append(f"run_here: [{', '.join(choice['services'])}]")
    lines.append(f"cuda: {'true' if choice.get('cuda') else 'false'}")
    tesseract = find_exe("tesseract")
    if tesseract and WINDOWS:
        lines.append(f"tesseract_cmd: '{tesseract}'")
    text = "\n".join(lines) + "\n"
    job.say("config/config.yaml:\n" + text)
    if not DRY_RUN:
        (CONFIG_DIR / "config.yaml").write_text(text, encoding="utf-8")


def port_open(port: int) -> bool:
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", port)) == 0


def setup_ollama(model: str) -> bool:
    exe = find_exe("ollama")
    if not exe and not DRY_RUN:
        job.say("Ollama is not installed; tick it under Software.")
        return False
    exe = exe or "ollama"
    # other laptops reach Ollama over the network only when it listens on every interface
    if WINDOWS:
        run_cmd(["setx", "OLLAMA_HOST", "0.0.0.0"])
    env = dict(os.environ, OLLAMA_HOST="0.0.0.0")
    if not DRY_RUN and not port_open(11434):
        job.say("Starting the Ollama server...")
        subprocess.Popen([exe, "serve"], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        for _ in range(30):
            if port_open(11434):
                break
            time.sleep(1)
    else:
        job.say("Ollama is already running. Quit it from the tray and start it again so OLLAMA_HOST "
                "takes effect for the other laptops.")
    return run_cmd([exe, "pull", model], env=env)[0]


def open_firewall(ports: list[int], public: bool) -> bool:
    profiles = "Private,Domain,Public" if public else "Private,Domain"
    port_list = ",".join(str(p) for p in sorted(set(ports)))
    inner = ("Remove-NetFirewallRule -DisplayName 'Look and Ask' -ErrorAction SilentlyContinue; "
             f"New-NetFirewallRule -DisplayName 'Look and Ask' -Direction Inbound -Protocol TCP "
             f"-LocalPort {port_list} -Action Allow -Profile {profiles} | Out-Null")
    encoded = base64.b64encode(inner.encode("utf-16-le")).decode()
    outer = ("try { Start-Process powershell -Verb RunAs -Wait -WindowStyle Hidden "
             f"-ArgumentList '-NoProfile','-EncodedCommand','{encoded}'; exit 0 }} catch {{ exit 1 }}")
    job.say(f"Opening TCP {port_list} ({profiles}); Windows asks for permission.")
    if not WINDOWS and not DRY_RUN:
        job.say("Not Windows; skipped. Open the ports in this system's firewall instead.")
        return True
    return run_cmd(["powershell", "-NoProfile", "-Command", outer])[0]


def plan(choice: dict) -> list[tuple[str, callable]]:
    layout = parse_layout(choice["layout"])
    steps: list[tuple[str, callable]] = []
    for key in choice["tools"]:
        tool = TOOLS[key]
        steps.append((f"Install {tool['label']}", lambda t=tool: run_cmd(
            ["winget", "install", "--id", t["id"], "-e", "--silent",
             "--accept-package-agreements", "--accept-source-agreements"],
            ok_codes={0} | WINGET_ALREADY)[0]))
    steps.append(("Write config/config.yaml", lambda: (write_config(choice, layout), True)[1]))
    if not (ROOT / ".venv").exists():
        steps.append(("Create the Python environment (.venv)",
                      lambda: run_cmd(find_python() + ["-m", "venv", str(ROOT / ".venv")])[0]))
    steps.append(("Install shared Python packages",
                  lambda: run_cmd([venv_python(), "-m", "pip", "install", "--upgrade", "pip"])[0]
                  and run_cmd([venv_python(), "-m", "pip", "install", "-r", "requirements/base.txt"])[0]))
    if choice["services"]:
        steps.append(("Install packages for: " + ", ".join(choice["services"]),
                      lambda: run_cmd([venv_python(), "-m", "services.launch", "--install"])[0]))
    if "ollama" in choice["tools"] and choice.get("pull_model", True):
        steps.append((f"Set up Ollama and download {layout['model']}", lambda: setup_ollama(layout["model"])))
    if choice.get("firewall"):
        ports = [layout["services"].get(s, {}).get("port", SERVICE_PORTS_FALLBACK[s]) for s in choice["services"]]
        if "ollama" in choice["tools"]:
            ports.append(11434)
        if "lmstudio" in choice["tools"]:
            ports.append(1234)
        if ports:
            steps.append(("Open firewall ports", lambda: open_firewall(ports, choice.get("public", False))))
    steps.append(("Check the setup",
                  lambda: run_cmd([venv_python(), "-m", "services.launch", "--list"])[0]))
    return steps


def run_job(choice: dict) -> None:
    steps = plan(choice)
    with job.lock:
        job.steps = [{"name": name, "status": "waiting"} for name, _ in steps]
        job.log, job.running, job.done = [], True, False
    job.say(f"=== Look & Ask install {time.strftime('%Y-%m-%d %H:%M:%S')} ({'dry run' if DRY_RUN else 'live'})")
    for i, (name, action) in enumerate(steps):
        job.steps[i]["status"] = "running"
        job.say(f"--- {name}")
        try:
            ok = bool(action())
        except Exception as e:                       # one failed step must not stop the report
            job.say(f"Error: {e}")
            ok = False
        job.steps[i]["status"] = "ok" if ok else "failed"
    with job.lock:
        job.running, job.done = False, True
    job.say("=== Finished")


def start_services() -> None:
    if DRY_RUN:
        job.say("> (dry run) would open run.ps1 in a new window")
        return
    if WINDOWS:
        subprocess.Popen(["powershell", "-NoExit", "-ExecutionPolicy", "Bypass", "-File", str(ROOT / "run.ps1")],
                         cwd=ROOT, creationflags=subprocess.CREATE_NEW_CONSOLE)
    else:
        subprocess.Popen([str(ROOT / "run.sh")], cwd=ROOT)


# ---------------------------------------------------------------- the local web server

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):                       # keeps the console quiet
        pass

    def send(self, code: int, body: bytes, ctype: str = "application/json") -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def json(self, obj, code: int = 200) -> None:
        self.send(code, json.dumps(obj).encode())

    def do_GET(self) -> None:
        if self.path in ("/", "/index.html"):
            self.send(200, (HERE / "page.html").read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/api/info":
            self.json(info())
        elif self.path == "/api/progress":
            self.json(job.snapshot())
        else:
            self.send(404, b"not found", "text/plain")

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length") or 0)
        body = json.loads(self.rfile.read(length) or b"{}")
        if self.path == "/api/install":
            if job.running:
                return self.json({"error": "An install is already running."}, 409)
            if body.get("layout") not in LAYOUTS:
                return self.json({"error": "Unknown layout."}, 400)
            threading.Thread(target=run_job, args=(body,), daemon=True).start()
            self.json({"ok": True})
        elif self.path == "/api/start":
            start_services()
            self.json({"ok": True})
        elif self.path == "/api/quit":
            self.json({"ok": True})
            threading.Thread(target=self.server.shutdown, daemon=True).start()
        else:
            self.send(404, b"not found", "text/plain")


def main() -> None:
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)   # loopback only, free port
    url = f"http://127.0.0.1:{server.server_address[1]}/"
    print(f"Look & Ask installer running at {url}  (close this window to stop it)", flush=True)
    if "--no-browser" not in sys.argv:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
