"""Programs of a book run locked in: they write in their own folder only, do not see the home folder, and get no network but the ports below.

Landlock and a small seccomp filter (Linux) need no rights and no installation, and cost about a millisecond. Where they are missing, bwrap does it.
Where both are missing, nothing runs, unless the user sets UNDERSTUDY_UNPROTECTED=1.

  Linux 6.12 and later   everything below
  6.7 to 6.11            a program can still signal another program of the same user
  5.13 to 6.6            also no network at all, so no servers

A program may use the ports from 8080 to 8089 that its own text names, if nobody else uses them here. Landlock knows ports, not addresses: such a port is open to other machines as well.
What Landlock does not stop: changing the rights, times and labels of a file of the user whose name the program knows (chmod, touch). Reading, writing and deleting it are stopped.
It protects against mistakes in a book's programs, not against somebody who attacks the kernel.
"""
import ctypes
import functools
import os
import shutil
import socket
import struct
import subprocess
import sys

LIBC = ctypes.CDLL(None, use_errno=True) if sys.platform.startswith("linux") else None
CREATE, ADD, RESTRICT = 444, 445, 446  # the same numbers on every kind of computer
MACHINES = {"x86_64": (0xC000003E, 41, 76), "aarch64": (0xC00000B7, 198, 45)}  # its number, and those of the calls socket and truncate
URING = 425
MACHINE = os.uname().machine
LOOK = 0b1101  # start a program, read a file, list a folder
FILE_ONLY = 1 | 1 << 1 | 1 << 2 | 1 << 14 | 1 << 15  # what can be asked of a file; the rest is for folders
SYSTEM = ["/usr", "/bin", "/sbin", "/lib", "/lib32", "/lib64", "/etc", "/proc", "/sys", "/opt"]
TOLD = []
NONE = ("not run: this computer offers no protection for it. Understudy runs the programs of a book locked in, with Landlock (Linux 5.13 or later) or bwrap. "
        "Use such a Linux, also inside WSL2 or a virtual machine, or, if you accept that these programs can read and change your files, set UNDERSTUDY_UNPROTECTED=1.")


def _abi():
    if not LIBC or MACHINE not in MACHINES:
        return 0
    return max(LIBC.syscall(CREATE, None, ctypes.c_size_t(0), 1), 0)


ABI = _abi()


def _call(what, number, *args):
    r = LIBC.syscall(number, *args)
    if r < 0:
        raise OSError(ctypes.get_errno(), what)
    return r


def roots(tools, home):
    """The folders these programs need in order to start. Never the home folder itself, nor ~/.local, where other things lie."""
    out = []
    for t in filter(None, tools):
        folder = os.path.dirname(os.path.realpath(t))
        top = os.path.dirname(folder)
        wide = os.path.basename(folder) != "bin" or home == top or home.startswith(top.rstrip("/") + "/") or top == os.path.join(home, ".local")
        out.append(folder if wide else top)
    return list(dict.fromkeys(out))


@functools.lru_cache(maxsize=None)
def seen(path):
    """What a program may read besides its own folder. path: the PATH it is started with."""
    here = os.path.dirname(os.path.abspath(__file__))
    tools = [shutil.which(t, path=path) for t in ("python3", "node", "java", "gcc", "g++", "bash")]
    return SYSTEM + [os.path.join(here, "typed"), os.path.join(here, "strict.sh"), sys.prefix, *roots([os.path.join(sys.base_prefix, "bin", "python3"), sys.executable, *tools], os.path.expanduser("~"))]


def free(ports):
    """Those that nobody listens on: a program must not reach a service of this machine."""
    out = []
    for p in ports:
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", p)):
                out.append(p)
    return out


def rules(machine, abi):
    """No sockets but TCP, so that neither Docker nor a password store can be asked, no way round this through io_uring, and what an older Landlock leaves open."""
    arch, sock, truncate = MACHINES[machine]
    load, equal, least, bits, answer, no, yes = 0x20, 0x15, 0x35, 0x54, 0x06, 0x50001, 0x7FFF0000
    deny = lambda n: [(equal, 0, 1, n), (answer, 0, 0, no)]
    out = [(load, 0, 0, 4), (equal, 1, 0, arch), (answer, 0, 0, no), (load, 0, 0, 0)]
    if machine == "x86_64":  # the same calls once more, under numbers from here on
        out += [(least, 0, 1, 0x40000000), (answer, 0, 0, no)]
    out += deny(URING) + (deny(truncate) if abi < 3 else []) + [(equal, 1, 0, sock), (answer, 0, 0, yes)]
    if abi >= 4:  # family 2 or 10 and kind 1
        return out + [(load, 0, 0, 16), (equal, 1, 0, 2), (equal, 0, 3, 10), (load, 0, 0, 24), (bits, 0, 0, 15), (equal, 1, 0, 1), (answer, 0, 0, no), (answer, 0, 0, yes)]
    return out + [(answer, 0, 0, no)]  # without rules for ports there is no network


def _filter(abi):
    mine = rules(MACHINE, abi)
    code = ctypes.create_string_buffer(b"".join(struct.pack("HBBI", *r) for r in mine))
    if LIBC.prctl(22, 2, ctypes.c_char_p(struct.pack("HxxxxxxQ", len(mine), ctypes.addressof(code))), 0, 0):
        raise OSError(ctypes.get_errno(), "seccomp")


def lock(folder, ports, show, shared=False):
    """Called in the new process, before the program starts. There is no way back. shared: it divides work among processes, which meet in /dev/shm."""
    abi = ABI
    may = (1 << (13 if abi == 1 else 14 if abi == 2 else 15 if abi < 5 else 16)) - 1
    attr = struct.pack("QQQ", may, 3, 3) if abi >= 6 else struct.pack("QQ", may, 3) if abi >= 4 else struct.pack("Q", may)
    rules = _call("landlock", CREATE, attr, ctypes.c_size_t(len(attr)), 0)
    for path, rights in [*((p, LOOK) for p in show), ("/dev", LOOK | 2 | 1 << 14 | 1 << 15), *([("/dev/shm", LOOK | 2 | 1 << 5 | 1 << 8 | 1 << 14)] if shared else []), (folder, may)]:
        if os.path.exists(path):
            fd = os.open(path, os.O_PATH | os.O_CLOEXEC)
            rights &= may if os.path.isdir(path) else may & FILE_ONLY
            _call("landlock: " + path, ADD, rules, 1, struct.pack("=Qi", rights, fd), 0)
            os.close(fd)
    if abi >= 4:
        for p in ports:
            _call("landlock: port", ADD, rules, 2, struct.pack("QQ", 3, p), 0)
    if LIBC.prctl(38, 1, 0, 0, 0):
        raise OSError(ctypes.get_errno(), "no new rights")
    _call("landlock", RESTRICT, rules, 0)
    os.close(rules)
    _filter(abi)


def bwrap(folder, show, home=None):
    home = home or os.path.expanduser("~")
    back = [w for p in show if p.startswith(home.rstrip("/") + "/") for w in ("--ro-bind", p, p)]
    return ["bwrap", "--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc", "--tmpfs", home, "--tmpfs", "/run", *back,
            "--unshare-net", "--unshare-pid", "--die-with-parent", "--bind", folder, folder, "--chdir", folder]


@functools.lru_cache(maxsize=None)
def way():
    """How programs are locked in here: 'landlock', 'bwrap' or ''."""
    if ABI:
        probe = "import cage; cage.lock('/tmp', [], cage.SYSTEM)"
        if subprocess.run([sys.executable, "-c", probe], cwd=os.path.dirname(os.path.abspath(__file__)), capture_output=True).returncode == 0:
            return "landlock"
    if shutil.which("bwrap") and subprocess.run([*bwrap("/tmp", []), "true"], capture_output=True).returncode == 0:
        return "bwrap"
    return ""


def tell():
    """Once in each run of 'us': these programs run without protection."""
    if not TOLD:
        TOLD.append(1)
        print("The programs of this book run without protection: UNDERSTUDY_UNPROTECTED=1 is set.", file=sys.stderr)
