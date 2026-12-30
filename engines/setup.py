"""One-time setup, and a check of what this machine can do.

  us setup      make a private Python folder in ~/.local/share/understudy and install the libraries there
  us doctor     say what works, what is missing, and what that costs
"""
import glob
import importlib.util
import os
import shutil
import subprocess
import sys

import cage

HERE = os.path.dirname(os.path.abspath(__file__))
HOME = os.path.join(os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share"), "understudy", "venv")
NEEDED = {"yaml": "pyyaml", "markdown": "markdown", "pygments": "pygments"}


def missing():
    return [pip for mod, pip in NEEDED.items() if importlib.util.find_spec(mod) is None]


def setup():
    if sys.version_info < (3, 10):
        print("Understudy needs Python 3.10 or newer; this is " + sys.version.split()[0])
        return 1
    py = os.path.join(HOME, "bin", "python")
    if not os.path.exists(py):
        print(f"making {HOME}")
        r = subprocess.run([sys.executable, "-m", "venv", HOME], capture_output=True, text=True)
        if r.returncode:
            print((r.stdout + r.stderr).strip()[-400:] + "\nOn Debian or Ubuntu: sudo apt install python3-venv, then run 'us setup' again.")
            return 1
    r = subprocess.run([py, "-m", "pip", "install", "-q", "--disable-pip-version-check", "-r", os.path.join(HERE, "..", "requirements.txt")])
    if r.returncode:
        print("The libraries could not be downloaded. Check the connection and run 'us setup' again.")
        return 1
    if not browser():
        print("fetching a browser for the PDFs")
        subprocess.run([py, "-m", "playwright", "install", "chromium"])
    return subprocess.run([py, os.path.join(HERE, "us.py"), "doctor"]).returncode


def browser():
    if os.environ.get("US_CHROMIUM"):
        return os.environ["US_CHROMIUM"]
    found = [p for d in ("~/.cache/ms-playwright", "~/Library/Caches/ms-playwright") for p in glob.glob(os.path.expanduser(d + "/chromium-*/chrome-*/**/*"), recursive=True)
             if os.path.basename(p) in ("chrome", "Chromium") and os.access(p, os.X_OK) and os.path.isfile(p)]
    return sorted(found)[-1] if found else shutil.which("chromium") or shutil.which("google-chrome")


def doctor():
    lost = missing()
    pdf = importlib.util.find_spec("playwright") and importlib.util.find_spec("pypdf") and browser()
    net = shutil.which("docker") and subprocess.run(["docker", "image", "inspect", "understudy-net"], capture_output=True).returncode == 0
    for ok, name, cost in ((not lost, "writing, checking and building pages", "run 'us setup'"), (pdf, "PDFs", "run 'us setup'; the page's own Print button works without it"),
                           (net, "network commands run for real", "needs Docker, then 'us net-setup'; without it they are marked as not run"),
                           (cage.way(), "programs of a book locked in", "needs Linux 5.13 or later, or bwrap; without it they are not run, unless you set UNDERSTUDY_UNPROTECTED=1"),
                           (shutil.which("gcc"), "C programs", "install gcc"), (shutil.which("node"), "JavaScript programs", "install Node.js"), (shutil.which("java"), "Java programs", "install a JDK")):
        print(f"{'ok     ' if ok else 'missing'} {name}" + ("" if ok else f": {cost}"))
    return 1 if lost else 0
