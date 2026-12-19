"""One-command setup and launch from a clean checkout."""
import os
from pathlib import Path
import subprocess
import sys
import threading
import time
import webbrowser
from urllib.request import urlopen

root = Path(__file__).resolve().parent
python = root / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def run(*args):
    subprocess.run(args, cwd=root, check=True)


url = "http://127.0.0.1:8042/"


def ready():
    try:
        with urlopen(url, timeout=1) as response:
            return b"<title>GroundCheck" in response.read(1024)
    except OSError:
        return False


def open_when_ready():
    for _ in range(90):
        if ready():
            webbrowser.open(url)
            return
        time.sleep(0.5)


if len(sys.argv) == 1 and ready():
    webbrowser.open(url)
    sys.exit(0)

if not python.exists():
    run(sys.executable, "-m", "venv", ".venv")
stamp = root / ".venv/groundcheck-requirements.txt"
requirements = (root / "requirements.txt").read_bytes()
if not stamp.exists() or stamp.read_bytes() != requirements:
    run(python, "-m", "pip", "install", "-r", "requirements.txt")
    stamp.write_bytes(requirements)
run(python, "setup_model.py")
if len(sys.argv) == 1:
    print("Opening", url, flush=True)
    threading.Thread(target=open_when_ready, daemon=True).start()
run(python, *(sys.argv[1:] or ["app.py"]))
