"""Run the book's programs and paste their real output.

  us run FILE.md            check every ```output against a real run
  us run FILE.md --write    fill every ```output with the real output

Fence options:
  ```python                       a whole program
  ```python file=scan.py          the next part of scan.py; it runs with the parts before it
  ```python file=scan.py replace  scan.py starts again from this block
  A part in a later section goes on from the file as the last section left it, unless it says 'replace'.
  A program can import or open a file made by an earlier section, or by an earlier chapter that this one needs.
  ```python again="reason"        writes a function differently from an earlier section, on purpose
  ```python expect=error          it must fail; its output includes the error
  ```python typed="12.50|coffee"  what the reader types when input() asks, one answer between each |; the output shows it
                                  as on the screen (also on ```trace)
  ```text file=bank.csv           a data file (also ```json); programs after it can open it
  ```bash norun="needs a router"  not run; the page says so. The same for ```powershell, ```cmd (Windows) and ```ios (routers, switches)
  ```output source="https://ADDRESS, Windows 11, 2026-12"   what a command shows that cannot run here, from a page that research.md names
  ```output made="for this exercise"                        invented on purpose, only inside a question or an example
  ```bash net                     network commands, run in an isolated container with its own virtual
                                  routers and hosts (ip netns, ping, tcpdump, nft, dig, dnsmasq ...);
                                  each block carries on from the net blocks before it in the file.
                                  Set it up once with 'us net-setup' (needs Docker).
  vary                            its output has times or random values; only the fixed parts are compared
An ```output fence straight after a program holds what it shows.
"""
import concurrent.futures as cf
import contextlib
import fcntl
import os
import re
import resource
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import uuid

import cage
from book import parse

RUNNABLE = {
    "python": ("main.py", [sys.executable, "-B", "{f}"]),
    "bash": ("main.sh", ["bash", "-e", "{f}"]),  # any command that fails, fails the block
    "js": ("main.js", ["node", "{f}"]),
    "c": ("main.c", ["bash", "-c", "gcc -std=c11 -Wall -o prog {f} -lm && ./prog"]),
    "cpp": ("main.cpp", ["bash", "-c", "g++ -std=c++17 -Wall -o prog {f} && ./prog"]),
    "java": ("Main.java", ["java", "-Djava.io.tmpdir=.", "{f}"]),
}
DATA = {"text", "json"}  # with file=NAME, kept beside the programs so that they can open it
TYPED = os.path.join(os.path.dirname(os.path.abspath(__file__)), "typed")
REFUSE = [
    (r"\bsudo\b|\bsu\s+-", "asks for administrator rights"),
    (r"\b(rm|mv|chmod|chown|dd|shred|truncate|ln)\b[^\n|;]*\s(/|~|\$HOME|\.\.)", "changes files outside its own folder"),
    (r"\bmkfs|\bfdisk|\bshutdown|\breboot|\bkillall|\bpkill", "changes the machine"),
    (r">\s*(/(?!dev/(null|stdout|stderr))|~|\$HOME|\.\./)", "writes outside its own folder"),
    (r"shutil\.rmtree|os\.(remove|unlink|rmdir|removedirs)\(\s*['\"](/|~|\.\.)", "deletes outside its own folder"),
    (r"open\(\s*['\"](/|~|\.\.)[^'\"]*['\"]\s*,\s*['\"][wax]", "writes outside its own folder"),
    (r"\bwget\b|\bpip3?\s+install|\bnpm\s+i|\bapt(-get)?\s+install", "downloads or installs; mark it norun"),
]
LOCAL = r"(?:https?://)?(?:127\.0\.0\.1|localhost)(?::\d+)?(?:/\S*)?"
# 'tests | tail -1' must not hide that the tests fail. In 'grep x | wc -l' or 'yes | head -1' the first part may fail honestly.
OWN = r"^\s*(?:\w+=\S*\s+)*(?:time\s+)?(?:\./\S+|(?:python3?|bash|sh|node|java|make)\b)[^|]*(?:\|\s*(?:tail|cat|tee|sort|uniq|wc|cut|tr|nl)\b[^|]*)+$"
SHARES = r"multiprocessing|ProcessPool|shared_memory|shm_open|sem_open"
STRICT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "strict.sh")
SECONDS, GRACE, FILE_SIZE, NET_SECONDS = 20, 5, 64 << 20, 60
NET_IMAGE = "understudy-net"
NET_REFUSE = r"\b(u?mount|nsenter|insmod|modprobe|mknod|chroot|unshare|swapon)\b|/proc/|/sys/|/dev/(?!null|std)|sysctl(?!\s+(-w\s+)?\"?net\.ipv[46]\.)"
# Only the network's own settings can be changed inside the container, and it has no way out.
NET_RUN = ["docker", "run", "--rm", "--network", "none", "--cap-drop", "ALL", "--cap-add", "NET_ADMIN", "--cap-add", "NET_RAW", "--cap-add", "SYS_ADMIN",
           "--cap-add", "NET_BIND_SERVICE", "--cap-add", "SETUID", "--cap-add", "SETGID", "--cap-add", "DAC_OVERRIDE",
           "--security-opt", "apparmor=unconfined", "--memory", "512m", "--pids-limit", "256", NET_IMAGE, "bash", "-c"]
NET_START = "mkdir -p /run/p /run/netns; mount -t proc proc /run/p; mount --bind /run/p/sys/net /proc/sys/net\n"


def net_ready():
    if not shutil.which("docker"):
        return False
    return subprocess.run(["docker", "image", "inspect", NET_IMAGE], capture_output=True).returncode == 0


def execute_net(before, code, strict=True):
    """Run the earlier blocks quietly, then this one, in a fresh container."""
    script = NET_START + (f"{{\n{before}\n}} >/dev/null 2>&1\n" if before.strip() else "") + ("set -e\n" if strict else "") + code
    name = "us-net-" + uuid.uuid4().hex[:12]
    try:
        p = subprocess.run([*NET_RUN[:2], "--name", name, *NET_RUN[2:], script], text=True, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=NET_SECONDS)
    except subprocess.TimeoutExpired:
        subprocess.run(["docker", "kill", name], capture_output=True)
        return f"stopped after {NET_SECONDS} seconds", 124
    return "\n".join(line.rstrip() for line in p.stdout.rstrip().splitlines()), p.returncode


def steady(text, net=False, vary=False):
    """The parts of an output that are the same on every run."""
    if net or vary:
        text = re.sub(r"\b([0-9a-f]{2}:){5}[0-9a-f]{2}\b", "MAC", text)
        text = re.sub(r"\bfe80::[0-9a-f:]+", "LINKLOCAL", text)
        text = re.sub(r"\d{2}:\d{2}:\d{2}\.\d+", "TIME", text)
        text = re.sub(r"\b[\d./]+ ?ms\b", "MS", text)
        text = re.sub(r"@if\d+|\bid 0x[0-9a-f]+|\bid \d+|link-netnsid \d+", "ID", text)
    return re.sub(r"\d+", "#", text) if vary else text


def refused(code, net=False):
    if net:
        m = re.search(NET_REFUSE, code)
        return f"'{m[0]}' is not a network command" if m else None
    for pattern, why in REFUSE:
        m = re.search(pattern, code)
        if m:
            return f"'{m[0].strip()}' {why}"
    for line in code.splitlines():
        if re.search(r"\bcurl\b", line):
            rest = re.sub(rf"(?<=[\s'\"]){LOCAL}(?=[\s'\"|;)&]|$)", " ", line)
            if rest == line or re.search(r"://|\b[\w-]+\.(?!html?\b|txt\b|json\b|c\b|py\b|sh\b)[a-z]{2,}\b", rest):
                return "'curl' downloads or installs; mark it norun. Only 127.0.0.1 and localhost can be asked"


def _limits():
    resource.setrlimit(resource.RLIMIT_CPU, (SECONDS, SECONDS))
    resource.setrlimit(resource.RLIMIT_FSIZE, (FILE_SIZE, FILE_SIZE))
    os.setsid()


@contextlib.contextmanager
def _ports(text):
    """The ports from 8080 to 8089 that a program names. Programs that name one take turns, so that two servers never meet."""
    named = sorted({int(p) for p in re.findall(r"\b808\d\b", text)})
    if not named:
        yield []
        return
    with open(os.path.join(tempfile.gettempdir(), f"understudy-ports-{os.getuid()}"), "w") as turn:
        fcntl.flock(turn, fcntl.LOCK_EX)
        yield cage.free(named)


def _finish(group, folder):
    """End what a program has left running: its process group, and everything of its session or in its folder."""
    with contextlib.suppress(ProcessLookupError, PermissionError):
        os.killpg(group, signal.SIGKILL)
    if not os.path.isdir("/proc/self"):
        return
    me = os.getuid()
    for pid in map(int, filter(str.isdigit, os.listdir("/proc"))):
        with contextlib.suppress(OSError):
            if os.stat(f"/proc/{pid}").st_uid == me and pid != os.getpid() and (os.getsid(pid) == group or (os.readlink(f"/proc/{pid}/cwd") + "/").startswith(folder + "/")):
                os.kill(pid, signal.SIGKILL)


def saved_files(paths):
    """What each 'file=' program holds at the end of these sections, so that later ones can import it."""
    out = {}
    for p in paths:
        mine = dict(out)  # a part without 'replace' goes on from the file as an earlier section left it, as it does on the reader's disk
        for f in parse(p).fences:
            name = f.opts.get("file")
            if name and f.lang in RUNNABLE.keys() | DATA and not (f.block and f.block.kind in ("q", "a")) and f.opts.get("expect") != "error":
                mine[name] = f.body if f.lang in DATA or {"replace", "full"} & set(f.args) or name not in mine else mine[name] + "\n" + f.body
        out.update(mine)
    return out


def before_trace(doc, library=None, going=None):
    """Give every trace of a section the programs that exist when the reader gets there: those of earlier sections, and the parts of this one above it."""
    mine = dict(library or {})
    own = set(going or {})
    for f in doc.fences:
        if f.lang == "trace":
            f.library = dict(mine)
        name = f.opts.get("file")
        if name and f.lang in RUNNABLE.keys() | DATA and not (f.block and f.block.kind in ("q", "a")) and f.opts.get("expect") != "error" and not {"starter", "check"} & set(f.args):
            mine[name] = f.body if f.lang in DATA or {"replace", "full"} & set(f.args) or name not in own else mine[name] + "\n" + f.body
            own.add(name)


def typed(f):
    """What a fence says the reader types, one line for each input()."""
    return f.opts["typed"].split("|") if "typed" in f.opts else None


def execute(lang, files, main, typed=None):
    """Run main (a name in files) in an empty folder, locked in there. Returns (output, exit code)."""
    way, text = cage.way(), "\n".join(files.values())
    if not way and os.environ.get("UNDERSTUDY_UNPROTECTED") != "1":
        return cage.NONE, 126
    if not way:
        cage.tell()
    with tempfile.TemporaryDirectory(prefix="us-run-") as d:
        for name, body in files.items():
            path = os.path.normpath(os.path.join(d, name))
            if not path.startswith(d + os.sep):
                return f"file name '{name}' leaves the run folder", 126
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                f.write(body)
        cmd = [part.replace("{f}", main) for part in RUNNABLE[lang][1]]
        show = cage.seen(os.environ["PATH"])
        box = cage.bwrap(d, show) if way == "bwrap" else []
        env = {"PATH": os.environ["PATH"], "HOME": d, "TMPDIR": d, "LANG": "C.UTF-8", "PYTHONHASHSEED": "0",
               "MPLBACKEND": "Agg", "COLUMNS": "80", "OPENBLAS_NUM_THREADS": "1", "PYTHONIOENCODING": "utf-8"}
        if typed is not None:
            env["PYTHONPATH"] = TYPED
        pipes = [l for l in text.splitlines() if re.search(r"(?<!\|)\|(?!\|)", l)]
        if lang == "bash" and pipes and all(re.match(OWN, l) for l in pipes):
            env["BASH_ENV"] = STRICT
        with _ports(text) as ports:
            before = (lambda: (_limits(), cage.lock(d, ports, show, bool(re.search(SHARES, text))))) if way == "landlock" else _limits
            p = subprocess.Popen(box + cmd, cwd=d, text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, preexec_fn=before, env=env)
            end = lambda: _finish(p.pid, d)
            said = threading.Event()

            def after():  # a child left behind may still have a word to say, but it does not keep us waiting
                p.wait()
                said.wait(0.5)
                end()

            watch = threading.Thread(target=after, daemon=True)
            watch.start()
            try:
                shown, wrong = p.communicate("".join(t + "\n" for t in typed or []), timeout=SECONDS + GRACE)
            except subprocess.TimeoutExpired:
                end()
                p.kill()
                with contextlib.suppress(subprocess.TimeoutExpired):
                    p.communicate(timeout=2)
                return f"stopped after {SECONDS} seconds", 124
            finally:
                said.set()
                watch.join()
        out = (shown + wrong).replace(d + "/", "")
        return "\n".join(line.rstrip() for line in out.rstrip().splitlines()), p.returncode


def jobs(doc, preset=None, library=None, going=None):
    """Every runnable fence with the files it needs and the output fence that belongs to it. going: programs of earlier sections of this chapter, which a part without 'replace' continues."""
    files, found, broken = dict(preset or {}), [], []
    asked = lambda f: f.block and f.block.kind in ("q", "a")
    for f in doc.fences:
        name = f.opts.get("file")
        if name in (going or {}) and name not in files and f.lang in RUNNABLE and not asked(f) and not {"replace", "full", "starter", "check"} & set(f.args):
            files[name] = going[name]
    answers = {b.args[0]: b for b in doc.blocks if b.kind == "a" and b.args}
    for i, f in enumerate(doc.fences):
        if f.lang in DATA and f.opts.get("file"):
            files[f.opts["file"]] = f.body
        if f.lang not in RUNNABLE or {"starter", "check"} & set(f.args):
            continue
        name = f.opts.get("file")
        net = f.lang == "bash" and "net" in f.args
        if net:
            name, body, prior = "net.sh", f.body, files.get("net.sh", "")
            files["net.sh"] = prior + "\n" + f.body
        elif name:
            body = f.body if {"replace", "full"} & set(f.args) or name not in files else files[name] + "\n" + f.body
            files[name] = body
        else:
            name, body = RUNNABLE[f.lang][0], f.body
        if "norun" in f.opts or "part" in f.args:
            continue
        nxt = doc.fences[i + 1] if i + 1 < len(doc.fences) else None
        out = nxt if nxt and nxt.lang == "output" and nxt.block is f.block else None
        silent = False
        if out is None and f.block and f.block.kind == "q":
            a = answers.get(f.block.args[1] if len(f.block.args) > 1 else "")
            first = next((x for x in doc.fences if x.block is a), None) if a else None
            out = first if first and first.lang == "output" else None
            silent = out is None
        why = refused(body, net) or ("the network lab is not set up here. Run 'us net-setup'" if net and not net_ready() else None)
        if why:
            broken.append((f.line, f"not run: {why}. Change it, or add norun=\"reason\"."))
            continue
        found.append({"fence": f, "files": {**(library or {}), **files, name: body}, "main": name, "out": out, "unshown": silent, "net": net, "before": prior if net else ""})
    return found, broken


def self_checks(doc, library=None):
    """A question with a starter and a check: the check must fail on the starter and pass on our answer."""
    library = {**(library or {}), **{f.opts["file"]: f.body for f in doc.fences if f.lang in DATA and f.opts.get("file")}}
    out = []
    answers = {b.args[0]: b for b in doc.blocks if b.kind == "a" and b.args}
    for q in (b for b in doc.blocks if b.kind == "q" and len(b.args) > 1):
        mine = [f for f in doc.fences if f.block is q]
        start, test = (next((f for f in mine if k in f.args), None) for k in ("starter", "check"))
        if not start and not test:
            continue
        if not (start and test and start.opts.get("file") and test.opts.get("file")):
            out.append((q.line, "a self-checking question needs both: ```python starter file=NAME.py and ```python check file=check_NAME.py."))
            continue
        a = answers.get(q.args[1])
        good = next((f for f in doc.fences if a and f.block is a and f.opts.get("file") == start.opts["file"]), None)
        if not good:
            out.append((q.line, f"its answer must hold the finished {start.opts['file']} in one block: ```python file={start.opts['file']} replace."))
            continue
        run = lambda f: execute(test.lang, {**(library or {}), start.opts["file"]: f.body, test.opts["file"]: test.body}, test.opts["file"])
        if refused(test.body) or refused(start.body) or refused(good.body):
            out.append((test.line, "not run: " + (refused(test.body) or refused(start.body) or refused(good.body))))
            continue
        if run(start)[1] == 0:
            out.append((test.line, "the check already passes on the starter, so it proves nothing."))
        got, code = run(good)
        if code:
            out.append((test.line, f"the check fails on our own answer: {got.splitlines()[-1] if got else 'no message'}"))
    return out


WROTE = []  # (line, program, output) that the last --write pasted


def run_doc(path, write=False, preset=None, library=None, going=None):
    """Returns (errors, number run). With write=True, replaces the output fences in the file."""
    doc = parse(path)
    todo, errors = jobs(doc, preset, library, going)
    errors += self_checks(doc, library)
    with cf.ThreadPoolExecutor(min(8, os.cpu_count() or 2)) as pool:
        results = list(pool.map(lambda j: execute_net(j["before"], j["fence"].body, j["fence"].opts.get("expect") != "error") if j["net"] else execute(j["fence"].lang, j["files"], j["main"], typed(j["fence"])), todo))
    edits = {}
    for job, (got, code) in zip(todo, results):
        f, out = job["fence"], job["out"]
        if got == cage.NONE:
            errors.append((f.line, got))
            continue
        should_fail = f.opts.get("expect") == "error"
        if code and "EOFError" in got and not should_fail:
            errors.append((f.line, "the program asks for input. Say what the reader types: typed=\"first answer|second answer\"." if typed(f) is None else "the program asks for more input than typed=\"...\" gives."))
            continue
        if code and not should_fail:
            errors.append((f.line, f"program fails (exit {code}): {got.splitlines()[-1] if got else 'no message'}. Fix it, or mark it expect=error if that is the lesson."))
            continue
        if should_fail and not code and not job["net"]:
            errors.append((f.line, "marked expect=error, but it runs without an error."))
            continue
        if "main.py" in got and not f.opts.get("file") and out is not None:
            errors.append((f.line, "its output says 'main.py', a file the reader does not have. Name the program with file=NAME.py."))
        if out is None and write and got and not job["unshown"]:
            edits[f.end] = (None, got)  # shows something, and nobody wrote a place for it
            WROTE.append((f.line, f.opts.get("file", ""), got))
        elif out is None:
            if got and not job["unshown"]:
                errors.append((f.line, "shows output, but no ```output fence follows. Add an empty one and use --write."))
        elif write and steady(out.body.rstrip(), job["net"], "vary" in f.args) != steady(got, job["net"], "vary" in f.args):
            edits[out.line] = (out.end, got)
            WROTE.append((out.line, f.opts.get("file", ""), got))
        elif steady(out.body.rstrip(), job["net"], "vary" in f.args) != steady(got, job["net"], "vary" in f.args):
            errors.append((out.line, f"output differs from the real run. Use --write to paste it.\n      real: {got[:300]!r}"))
    if edits:
        lines = doc.lines[:]
        for start in sorted(edits, reverse=True):
            end, got = edits[start]
            if end is None:
                lines[start:start] = ["```output", *got.splitlines(), "```"]
                continue
            lines[start : end - 1] = got.splitlines()
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines) + "\n")
    return sorted(errors), len(todo)
