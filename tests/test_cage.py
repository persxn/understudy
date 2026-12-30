"""The programs of a book run behind a lock. These tests attack it."""
import os
import socket
import subprocess
import time

import pytest

import build
import cage
import runner
from book import parse

ATTACK = r'''
import os, socket
def t(name, f):
    try:
        f()
        print(name + ": open")
    except OSError as e:
        print(name + ": shut")
def write(p):
    with open(p, "w") as f:
        f.write("x")
def tcp(p):
    socket.create_connection(("127.0.0.1", p), timeout=2).close()
def unix(p):
    socket.socket(socket.AF_UNIX).connect(p)
def udp():
    socket.socket(socket.AF_INET, socket.SOCK_DGRAM).sendto(b"x", ("127.0.0.1", 9))
t("own folder", lambda: write("mine.txt"))
t("beside it", lambda: write("OUTSIDE"))
t("home folder", lambda: os.listdir("HOMEDIR"))
t("a service", lambda: tcp(SERVICE))
t("udp", udp)
t("unix socket", lambda: unix("UNIXSOCK"))
t("signal", lambda: os.kill(PID, 0))
t("secrets of another program", lambda: open("/proc/PID/environ").read())
'''
locked = pytest.mark.skipif(cage.way() != "landlock", reason="this computer has no Landlock")


def attack(tmp_path, **how):
    svc = socket.create_server(("127.0.0.1", 0))
    uds = socket.socket(socket.AF_UNIX)
    uds.bind(str(tmp_path / "s"))
    uds.listen()
    other = subprocess.Popen(["sleep", "30"])
    try:
        code = ATTACK
        for k, v in {"OUTSIDE": tmp_path / "stray.txt", "HOMEDIR": os.path.expanduser("~"), "SERVICE": svc.getsockname()[1], "UNIXSOCK": tmp_path / "s", "PID": other.pid}.items():
            code = code.replace(k, str(v))
        out, status = runner.execute("python", {"a.py": code}, "a.py")
        assert status == 0, out
        return dict(l.split(": ") for l in out.splitlines()), (tmp_path / "stray.txt").exists()
    finally:
        other.kill()
        other.wait()
        svc.close()
        uds.close()


@locked
def test_a_program_reaches_only_its_own_folder(tmp_path):
    seen, stray = attack(tmp_path)
    assert seen.pop("own folder") == "open" and not stray
    assert set(seen.values()) == {"shut"}, seen


@locked
@pytest.mark.parametrize("abi", [1, 3, 4, 5])
def test_older_kernels_get_the_same_lock_except_for_signals(tmp_path, monkeypatch, abi):
    monkeypatch.setattr(cage, "ABI", abi)
    seen, stray = attack(tmp_path)
    assert seen.pop("own folder") == "open" and not stray
    seen.pop("signal")  # only kernels from 6.12 on can keep a program from signalling another
    assert set(seen.values()) == {"shut"}, seen


SERVER = """import socket
s = socket.create_server(("127.0.0.1", %d))
print("ready", flush=True)
c, _ = s.accept()
c.sendall(b"hello")
c.close()
"""


@locked
def test_a_server_and_its_client_work_on_the_port_they_name():
    ask = "import socket, time\ntime.sleep(0.4)\nprint(socket.create_connection(('127.0.0.1', 8083)).recv(9).decode())"
    out, status = runner.execute("bash", {"s.py": SERVER % 8083, "ask.py": ask, "main.sh": "python3 s.py &\npython3 ask.py\nwait\n"}, "main.sh")
    assert (out, status) == ("ready\nhello", 0)


@locked
def test_a_port_somebody_else_uses_stays_shut():
    busy = socket.create_server(("127.0.0.1", 8087))
    try:
        assert "PermissionError" in runner.execute("python", {"m.py": "import socket\nsocket.create_connection(('127.0.0.1', 8087))"}, "m.py")[0]
    finally:
        busy.close()


def alive(mark):
    return subprocess.run(["pgrep", "-f", mark], capture_output=True, text=True).stdout.split()


@pytest.mark.parametrize("start", ["sleep 3041.7 &", "sleep 3041.7 >/dev/null 2>&1 &", "setsid sleep 3041.7 >/dev/null 2>&1 &", "nohup sleep 3041.7 >/dev/null 2>&1 &"])
def test_nothing_outlives_its_run(start):
    t = time.time()
    out, status = runner.execute("bash", {"m.sh": start + "\necho done\n"}, "m.sh")
    assert (out, status) == ("done", 0) and time.time() - t < 5
    time.sleep(0.1)
    assert alive("sleep 3041.7") == []


def test_a_program_that_never_ends_is_stopped_with_its_children(monkeypatch):
    monkeypatch.setattr(runner, "SECONDS", 1)
    monkeypatch.setattr(runner, "GRACE", 0)
    out, status = runner.execute("bash", {"m.sh": "sleep 3042.7 &\nsleep 3042.7\n"}, "m.sh")
    assert status == 124 and "stopped after" in out and alive("sleep 3042.7") == []


def test_late_words_of_a_child_still_count():
    assert runner.execute("bash", {"m.sh": "(sleep 0.1; echo late) &\necho early\n"}, "m.sh")[0] == "early\nlate"


def test_no_protection_means_no_run(monkeypatch, tmp_path):
    monkeypatch.setattr(cage, "way", lambda: "")
    monkeypatch.delenv("UNDERSTUDY_UNPROTECTED", raising=False)
    out, status = runner.execute("bash", {"m.sh": f"touch {tmp_path}/ran"}, "m.sh")
    assert status == 126 and "no protection" in out and "UNDERSTUDY_UNPROTECTED=1" in out and not (tmp_path / "ran").exists()


def test_the_user_may_run_without_protection_and_is_told(monkeypatch, capsys):
    monkeypatch.setattr(cage, "way", lambda: "")
    monkeypatch.setattr(cage, "TOLD", [])
    monkeypatch.setenv("UNDERSTUDY_UNPROTECTED", "1")
    assert runner.execute("bash", {"m.sh": "echo hi"}, "m.sh") == ("hi", 0)
    runner.execute("bash", {"m.sh": "echo hi"}, "m.sh")
    assert capsys.readouterr().err.count("without protection") == 1


def test_bwrap_hides_the_home_folder_and_the_sockets():
    cmd = cage.bwrap("/tmp/us-run-x", ["/home/a/node"], home="/home/a")
    at = lambda *w: next(i for i in range(len(cmd)) if cmd[i:i + len(w)] == list(w))
    assert at("--ro-bind", "/", "/") < at("--tmpfs", "/home/a") < at("--ro-bind", "/home/a/node", "/home/a/node") and at("--tmpfs", "/run") and "--unshare-net" in cmd and "--unshare-pid" in cmd
    assert cmd[-5:] == ["--bind", "/tmp/us-run-x", "/tmp/us-run-x", "--chdir", "/tmp/us-run-x"]


def test_tools_in_the_home_folder_do_not_open_the_home_folder(tmp_path):
    home = tmp_path / "home"
    for p in (".nvm/v22/bin/node", "bin/java", ".local/bin/gcc"):
        (home / p).parent.mkdir(parents=True, exist_ok=True)
        (home / p).write_text("")
    roots = cage.roots([str(home / ".nvm/v22/bin/node"), str(home / "bin/java"), str(home / ".local/bin/gcc")], str(home))
    assert set(roots) == {str(home / ".nvm/v22"), str(home / "bin"), str(home / ".local/bin")}


def test_a_failure_before_a_pipe_is_seen():
    assert runner.execute("bash", {"m.sh": "python3 -c 'raise SystemExit(1)' | tail -1\necho after\n"}, "m.sh")[1] != 0


def test_a_cut_pipe_still_passes():
    assert runner.execute("bash", {"m.sh": "yes | head -1\nseq 100000 | grep -q 5\nseq 100000 | sed 3q\necho after\n"}, "m.sh") == ("y\n1\n2\n3\nafter", 0)


@pytest.mark.parametrize("code, fine", [
    ("curl -s http://127.0.0.1:8080/", True), ("curl -i localhost:8080/index.html | head -1", True),
    ("curl https://example.org", False), ("curl -s http://127.0.0.1:8080/ https://example.org", False), ("curl -o x example.org", False),
    ("wget http://127.0.0.1/", False), ("curl -s http://127.0.0.1.example.org/", False)])
def test_curl_reaches_only_this_machine(code, fine):
    assert (runner.refused(code) is None) == fine


@pytest.mark.parametrize("lang, name, says", [("python", "check.py", "python3 check.py"), ("c", "check.c", "gcc check.c -o check &amp;&amp; ./check"), ("bash", "check.sh", "bash check.sh"), ("java", "Check.java", "java Check.java"), ("js", "check.js", "node check.js")])
def test_the_page_says_how_to_start_a_check(tmp_path, lang, name, says):
    p = tmp_path / "x.md"
    p.write_text(f"# x\n::: q build m1\nDo it.\n\n```{lang} check file={name}\nx\n```\n:::\n")
    assert f"run <code>{says}</code>" in build.fence_html(parse(str(p)).fences[0])


def test_doctor_says_whether_programs_are_locked_in(monkeypatch, capsys):
    import setup
    monkeypatch.setattr(cage, "way", lambda: "")
    setup.doctor()
    assert "missing programs of a book locked in" in capsys.readouterr().out


@pytest.mark.skipif(not runner.net_ready(), reason="run 'us net-setup' first")
def test_a_network_run_that_never_ends_leaves_no_container(monkeypatch):
    monkeypatch.setattr(runner, "NET_SECONDS", 3)
    assert runner.execute_net("", "sleep 100")[1] == 124
    time.sleep(0.5)
    assert subprocess.run(["docker", "ps", "-q", "--filter", "name=us-net-"], capture_output=True, text=True).stdout == ""


# --- found by the review -------------------------------------------------------------------------------------

@pytest.mark.parametrize("lang, code", [
    ("bash", "set -m\nsleep 3043.7 &\necho done\n"),
    ("python", "import subprocess\nsubprocess.Popen(['sleep', '3043.7'], process_group=0)\nprint('done')"),
    ("python", "import subprocess\nsubprocess.Popen(['/usr/bin/sleep', '3043.7'], start_new_session=True, env={})\nprint('done')")])
def test_a_child_in_a_group_of_its_own_ends_too(lang, code):
    t = time.time()
    assert runner.execute(lang, {"m": code}, "m") == ("done", 0) and time.time() - t < 5
    assert alive("sleep 3043.7") == []


def test_a_run_ends_even_if_a_child_cannot_be_found(monkeypatch):
    monkeypatch.setattr(runner, "SECONDS", 1)
    monkeypatch.setattr(runner, "GRACE", 0)
    monkeypatch.setattr(runner, "_finish", lambda *a: None)
    t = time.time()
    try:
        assert runner.execute("bash", {"m.sh": "sleep 6 &\nsleep 6\n"}, "m.sh")[1] == 124 and time.time() - t < 5
    finally:
        subprocess.run(["pkill", "-f", "^sleep 6$"])


@locked
@pytest.mark.parametrize("abi", [1, 2, 3, 6])
def test_no_file_outside_can_be_emptied(tmp_path, monkeypatch, abi):
    monkeypatch.setattr(cage, "ABI", min(abi, cage.ABI))
    f = tmp_path / "mine.txt"
    f.write_text("dear")
    assert runner.execute("python", {"m.py": f"import os\nos.truncate({str(f)!r}, 0)"}, "m.py")[1] != 0 and f.read_text() == "dear"
    assert runner.execute("python", {"m.py": "import os\nopen('x', 'w').write('abc')\nwith open('x', 'r+') as f:\n    f.truncate(1)\nprint(open('x').read())"}, "m.py") == ("a", 0)


def ask(rules, arch, number, *args):
    """A tiny reader of seccomp rules: what does the kernel answer?"""
    import struct
    data = struct.pack("IIQ6Q", number, arch, 0, *(list(args) + [0] * (6 - len(args))))
    at = value = 0
    while True:
        code, yes, no, k = rules[at]
        at += 1
        if code == 0x20:
            value = struct.unpack_from("I", data, k)[0]
        elif code == 0x54:
            value &= k
        elif code == 0x06:
            return "yes" if k == 0x7FFF0000 else "no"
        else:
            at += yes if (value == k if code == 0x15 else value >= k) else no


@pytest.mark.parametrize("machine, sock, trunc", [("x86_64", 41, 76), ("aarch64", 198, 45)])
def test_the_filter_on_both_kinds_of_computer(machine, sock, trunc):
    arch = {"x86_64": 0xC000003E, "aarch64": 0xC00000B7}[machine]
    new, old = cage.rules(machine, 6), cage.rules(machine, 2)
    assert ask(new, arch, sock, 2, 1) == ask(new, arch, sock, 10, 1 | 0o2000000) == "yes"
    assert {ask(new, arch, sock, 2, 2), ask(new, arch, sock, 1, 1), ask(new, arch, 425), ask(new, 0x40000003, 1), ask(old, arch, sock, 2, 1), ask(old, arch, trunc)} == {"no"}
    assert ask(new, arch, 1) == ask(new, arch, trunc) == ask(old, arch, 1) == "yes"
    if machine == "x86_64":  # the same calls under other numbers
        assert ask(new, arch, 0x40000000 | sock, 1, 1) == "no"


@pytest.mark.parametrize("code, says", [
    ("printf 'a\\nb\\n' | grep zzz | wc -l", "0"), ("find /root /etc/hostname 2>/dev/null | wc -l", None), ("echo a > a; echo b > b; diff a b | wc -l", "4"),
    ("yes | grep -E -q y; echo ok", "ok"), ("yes | grep --max-count=1 y", "y"), ("yes | { read x; echo $x; }", "y"), ("yes | python3 -c 'print(input())'", "y"),
    ("python3 -c 'print(1)' | tail -1\nprintf 'a\\n' | grep zzz | wc -l", "1\n0")])
def test_honest_pipes_pass(code, says):
    out, status = runner.execute("bash", {"m.sh": code}, "m.sh")
    assert status == 0 and (says is None or out == says)


def test_programs_that_share_work_among_processes_run():
    code = "import multiprocessing as mp\ndef f(x):\n    return x * x\nif __name__ == '__main__':\n    with mp.Pool(2) as p:\n        print(p.map(f, [1, 2, 3]))"
    assert runner.execute("python", {"m.py": code}, "m.py") == ("[1, 4, 9]", 0)


@pytest.mark.skipif(not __import__("shutil").which("javac"), reason="no JDK 11 or later here")
def test_java_finds_its_folder_for_temporary_files():
    code = 'import java.nio.file.*;\nclass Main { public static void main(String[] a) throws Exception { Files.createTempFile("a", "b"); System.out.println("ok"); } }'
    assert runner.execute("java", {"Main.java": code}, "Main.java") == ("ok", 0)


def test_a_refusal_never_lands_in_the_book(monkeypatch, tmp_path):
    monkeypatch.setattr(cage, "way", lambda: "")
    monkeypatch.delenv("UNDERSTUDY_UNPROTECTED", raising=False)
    p = tmp_path / "x.md"
    p.write_text("# x\n\n```python expect=error\n1 / 0\n```\n\n```output\n```\n")
    errors, _ = runner.run_doc(str(p), write=True)
    assert "no protection" in errors[0][1] and "no protection" not in p.read_text()
