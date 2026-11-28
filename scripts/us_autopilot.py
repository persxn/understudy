#!/usr/bin/env python3
"""Write a book chapter by chapter with no main conversation: a fresh headless agent per step.

    python3 scripts/us_autopilot.py BOOK [--chapters K] [--minutes M] [--step-minutes S] [--no-review]
                                         [--review-only] [--no-sandbox] [--allow-docker] [--dry-run]

Loop: ask the plan what is next (in the order of private/route.md, leaving out chapters marked
skip); run the writer for that chapter and wait; check that the chapter really advanced; refresh the
index; commit inside the book if it is a git repository; rewrite private/now.md and private/RESUME.md.
A fully written chapter then gets one reviewer run. Stops after K chapters, after M minutes (checked
between steps), when the book is written, at a usage limit, after two runs in a row with no
progress (each with its reason and what to do), or on Ctrl+C (after the current step).
A step that runs longer than S minutes (default 90) is ended, with everything it started.
--review-only reviews every written chapter not yet reviewed (or edited since its review), in route
order, one reviewer run each. One autopilot per book (private/autopilot-BOOK.lock).

The assistant runs with UNDERSTUDY_UNATTENDED=1: blocks marked danger= are held, not run, and listed
in private/held.md; such a chapter is "written, held" and is not reviewed until the owner runs it in
a normal session. Each step's output is saved under private/autopilot/; one line per step goes to
private/autopilot.log and to private/cost.jsonl. --dry-run prints the full commands and touches nothing.

The default command carries its own allow list and refuses everything else without asking; the
sandbox must be on in the settings the assistant uses (--no-sandbox to run without it). Books whose
plan says `state: docker` are skipped unless --allow-docker. Commands from understudy.yaml
(environment UNDERSTUDY_AUTOPILOT_WRITER / _REVIEWER win); {prompt} is replaced by the step's prompt:

    autopilot:
      writer: claude -p {prompt} --model opus --output-format json --permission-mode dontAsk --allowedTools ...
      reviewer: ...
"""
import datetime
import json
import os
import platform
import re
import shlex
import shutil
import signal
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import us_bookfmt as bf  # noqa: E402
import us_plan  # noqa: E402
import us_resume  # noqa: E402

PROMPTS = {"writer": "Use the us-writer agent for book %s chapter %d.",
           "reviewer": "Use the us-reviewer agent for book %s chapter %d."}
STOP, CHILD = [], []
VALUED = {"--chapters", "--minutes", "--step-minutes"}
SWITCHES = {"--no-review", "--review-only", "--dry-run", "--no-sandbox", "--allow-docker", "--help", "-h"}
# Sandbox switches the autopilot's own command passes with --settings (code.claude.com/docs/en/sandboxing):
# commands never retried outside the sandbox, and no start at all when the sandbox cannot run.
RUN_SANDBOX = {"sandbox": {"enabled": True, "allowUnsandboxedCommands": False, "failIfUnavailable": True}}
SANDBOX_LINE = '"sandbox": {"enabled": true, "allowUnsandboxedCommands": false}'
LIMIT_RE = re.compile(r"(usage|session|weekly|5-hour|daily) limit|limit reached|hit your (usage )?limit|rate_limit_error|out of (extra )?usage",
                      re.I)


def anchored(path):
    """A folder as a permission path: /rel (from the project folder) or //abs."""
    rel = os.path.relpath(path, bf.ROOT)
    return "//" + os.path.abspath(path).lstrip("/") if rel.startswith("..") else "/" + rel


def allow_rules():
    """The allow list (code.claude.com/docs/en/permissions, rule syntax): the product's scripts, git in the
    books folder, reading, editing under the books and private folders, web look-ups, the two agents."""
    book, private = anchored(bf.book_root()), anchored(bf.private_dir())
    git = os.path.relpath(bf.book_root(), bf.ROOT)
    git = bf.book_root() if git.startswith("..") else git
    return ["Bash(python3 scripts/*)", "Bash(git -C %s *)" % git, "Bash(git -C %s/*)" % git, "Read(/**)",
            "Edit(%s/**)" % book, "Edit(%s/**)" % private, "WebSearch", "WebFetch",
            "Agent(us-writer)", "Agent(us-reviewer)"]


def default_template():
    return shlex.join(["claude", "-p", "{prompt}", "--model", "opus", "--output-format", "json",
                       "--permission-mode", "dontAsk", "--allowedTools", ",".join(allow_rules()),
                       "--settings", json.dumps(RUN_SANDBOX, separators=(",", ":"))])


def templates():
    """{'writer': ..., 'reviewer': ...} from the autopilot: block of understudy.yaml."""
    found, inside = {}, False
    path = os.path.join(bf.ROOT, "understudy.yaml")
    for raw in (open(path, encoding="utf-8") if os.path.exists(path) else []):
        line = raw.split(" #", 1)[0].rstrip()
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if not line[0].isspace():
            inside = line.strip() == "autopilot:"
        elif inside:
            key, _, value = line.strip().partition(":")
            found[key.strip()] = value.strip()
    return {role: os.environ.get("UNDERSTUDY_AUTOPILOT_" + role.upper()) or found.get(role) or default_template()
            for role in PROMPTS}


def command(template, prompt):
    return [t.replace("{prompt}", prompt) for t in shlex.split(template)]


def has_allow_list(template):
    return any(t.split("=")[0] in ("--allowedTools", "--allowed-tools") for t in shlex.split(template))


def is_claude(template):
    words = shlex.split(template)
    return bool(words) and os.path.basename(words[0]) == "claude"


def read_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def sandbox_state(template):
    """(True, False or None for not Claude Code, where it was decided) for the settings the assistant uses:
    --settings on the command, then .claude/settings.local.json, .claude/settings.json, ~/.claude/settings.json."""
    if not is_claude(template):
        return None, os.path.basename(shlex.split(template)[0]) if template.strip() else "(empty)"
    words, sources = shlex.split(template), []
    for i, w in enumerate(words):
        value = words[i + 1] if w == "--settings" and i + 1 < len(words) else w[11:] if w.startswith("--settings=") else None
        if value is not None:
            try:
                data = json.loads(value) if value.lstrip().startswith("{") else read_json(os.path.join(bf.ROOT, value))
            except ValueError:
                data = {}
            sources.append(("the command's --settings", data if isinstance(data, dict) else {}))
    for where, path in ((".claude/settings.local.json", os.path.join(bf.ROOT, ".claude", "settings.local.json")),
                        (".claude/settings.json", os.path.join(bf.ROOT, ".claude", "settings.json")),
                        ("~/.claude/settings.json", os.path.expanduser("~/.claude/settings.json"))):
        sources.append((where, read_json(path)))
    for where, data in sources:
        box = data.get("sandbox")
        if isinstance(box, dict) and "enabled" in box:
            return box["enabled"] is True, where
    return False, "no settings file"


def sandbox_tools_missing():
    """On Linux the sandbox needs bubblewrap and socat (code.claude.com/docs/en/sandboxing)."""
    if platform.system() != "Linux":
        return []
    return [t for t in ("bwrap", "socat") if not shutil.which(t)]


def sandbox_line(template, role="writer"):
    """One line for us_doctor.py: is the sandbox on in the settings the assistant will use?"""
    on, where = sandbox_state(template)
    if on is None:
        return ("sandbox: the autopilot's %s command (%s) is not Claude Code, so there is no sandbox to check: "
                "the autopilot needs --no-sandbox for it" % (role, where))
    if not on:
        return "sandbox: off in the settings the assistant will use (%s): add %s to .claude/settings.json" % (
            where, SANDBOX_LINE)
    missing = sandbox_tools_missing()
    return "sandbox: on (%s)%s" % (where, "; but %s %s missing here, so it cannot start: sudo apt-get install "
                                   "bubblewrap socat" % (" and ".join(missing), "is" if len(missing) == 1 else "are") if missing else "")


def log(line):
    stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print("autopilot: " + line, flush=True)
    path = os.path.join(bf.private_dir(), "autopilot.log")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write("%s  %s\n" % (stamp, line))


def progress(book, n):
    """(sections written, state, words) of chapter n, as us_plan.py status counts them."""
    plan = bf.load_plan(book)
    state, done, words = us_plan.chapter_state(book, plan.chapter(n), bf.read_status(book))
    return len(done), state, words


def git_commit(book, message):
    """Commit when the book folder, or the folder of books above it, is the repository's top."""
    top = subprocess.run(["git", "-C", book, "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    top = top.stdout.strip()
    if top not in (os.path.realpath(book), os.path.realpath(os.path.dirname(book))):
        return "no commit (not a book repository)"
    subprocess.run(["git", "-C", top, "add", "-A"], capture_output=True)
    done = subprocess.run(["git", "-C", top, "commit", "-q", "-m", message], capture_output=True, text=True)
    return "committed" if done.returncode == 0 else "nothing to commit"


def after_step(book, arg, what):
    """Index, commit, now.md, RESUME.md: the bookkeeping after every agent run."""
    index = subprocess.run([sys.executable, os.path.join(bf.ROOT, "scripts", "us_index.py"), book],
                           capture_output=True, text=True)
    log("us_index.py: " + ((index.stdout + index.stderr).strip().splitlines() or ["(no output)"])[-1])
    log(git_commit(book, "autopilot: " + what))
    plan = bf.load_plan(book)
    nxt = us_plan.next_to_write(book, plan)
    stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    bf.write_text(os.path.join(bf.private_dir(), "now.md"), "\n".join([
        "%s autopilot: %s." % (stamp, what),
        "book: %s (%s)" % (plan.title, arg),
        "next to write: " + ("chapter %d, §%s %s" % (nxt[0].number, nxt[1].number, nxt[1].title) if nxt else "nothing, all written"),
        "next step: read and practise (private/RESUME.md), or run `python3 scripts/us_autopilot.py %s` again" % arg]) + "\n")
    with open(os.devnull, "w") as quiet:
        sys.stdout, out = quiet, sys.stdout
        try:
            us_resume.main([book])
        finally:
            sys.stdout = out


# ---------------------------------------------------------------- one step and what it said

def result_record(text):
    """The result record of JSON output (one object, a list of messages, or JSON lines), else None."""
    text = text.strip()
    if not text:
        return None
    candidates = []
    try:
        candidates.append(json.loads(text))
    except ValueError:
        for line in reversed(text.splitlines()):
            try:
                candidates.append(json.loads(line))
                break
            except ValueError:
                continue
    for data in candidates:
        if isinstance(data, list):
            data = next((d for d in reversed(data) if isinstance(d, dict) and d.get("type") == "result"), None)
        if isinstance(data, dict):
            return data
    return None


def facts(record):
    """error flag, refusals, tokens in and out, cost, turns: those the record has (None for the rest)."""
    r = record or {}
    tin = tout = None
    models = r.get("modelUsage")    # covers sub-agents too; `usage` is the main loop only
    if isinstance(models, dict) and models:
        rows = [m for m in models.values() if isinstance(m, dict)]
        tin = sum(int(m.get("inputTokens") or 0) + int(m.get("cacheReadInputTokens") or 0) +
                  int(m.get("cacheCreationInputTokens") or 0) for m in rows)
        tout = sum(int(m.get("outputTokens") or 0) for m in rows)
    elif isinstance(r.get("usage"), dict):
        u = r["usage"]
        tin = sum(int(u.get(k) or 0) for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
        tout = int(u.get("output_tokens") or 0)
    denials = r.get("permission_denials")
    return {"error": r.get("is_error"), "denials": denials if isinstance(denials, list) else [],
            "tokens_in": tin, "tokens_out": tout, "cost": r.get("total_cost_usd"), "turns": r.get("num_turns")}


def refused_what(denial):
    """A permission denial as Tool(command or path)."""
    if not isinstance(denial, dict):
        return str(denial)
    tool, given = denial.get("tool_name") or "a tool", denial.get("tool_input") or {}
    arg = next((given.get(k) for k in ("command", "file_path", "url", "query", "subagent_type", "path")
                if isinstance(given, dict) and given.get(k)), "")
    arg = " ".join(str(arg).split())
    return "%s(%s)" % (tool, arg[:80] + ("..." if len(arg) > 80 else "")) if arg else tool


def reset_time(text):
    m = re.search(r"\|(\d{10})\b", text)
    if m:
        return datetime.datetime.fromtimestamp(int(m.group(1))).strftime("%Y-%m-%d %H:%M")
    m = re.search(r"\bresets?\s+(?:at\s+|on\s+)?([^\n\"|;]{1,40}?)(?:[.\"\n|;]|$)", text, re.I)
    return m.group(1).strip() if m else ""


def why_no_progress(step):
    """One line, ending with what to do: from the saved output first, then from the exit code."""
    record, f, shown = step["record"], step["facts"], step["shown"]
    if step["timed_out"]:
        return ("the step ran past its limit of %g minutes and was ended: see %s, and give it longer with "
                "--step-minutes if it needs it" % (step["minutes"], shown))
    if f["denials"]:
        what = list(dict.fromkeys(refused_what(d) for d in f["denials"]))
        return "permission refused for %s: add it to the allow list in understudy.yaml or .claude/settings.json" % (
            ", ".join(what[:3]) + (" and %d more" % (len(what) - 3) if len(what) > 3 else ""))
    said = step["text"] if record is None else "\n".join(
        [str(e) for e in record.get("errors") or []] + ([str(record.get("result") or "")] if record.get("is_error") else []) +
        [step["stderr"]])
    if LIMIT_RE.search(said):
        when = reset_time(said)
        return "the usage limit was reached%s: run the same command again after it resets" % (
            " (resets %s)" % when if when else "")
    if (record is not None and (record.get("is_error") or str(record.get("subtype", "")).startswith("error"))) \
            or step["code"] != 0:
        return "the assistant reported an error: see %s" % shown
    return "no progress and no reason found: see %s" % shown


def end_group(proc):
    """End the step's whole process group: TERM, then KILL after ten seconds."""
    for sig, wait in ((signal.SIGTERM, 10), (signal.SIGKILL, 5)):
        try:
            os.killpg(proc.pid, sig)
        except (ProcessLookupError, PermissionError):
            return
        try:
            proc.wait(timeout=wait)
            return
        except subprocess.TimeoutExpired:
            continue


def run_agent(role, template, arg, book, n, minutes=90):
    """Run one agent with its output saved; returns a step dict (None when the command is not found)."""
    cmd = command(template, PROMPTS[role] % (arg, n))
    before, start = progress(book, n), time.time()
    log("%s chapter %d: %s" % (role, n, shlex.join(cmd)))
    folder = os.path.join(bf.private_dir(), "autopilot")
    os.makedirs(folder, exist_ok=True)
    base = os.path.join(folder, "%s-ch%02d-%s-%s" % (os.path.basename(book.rstrip(os.sep)), n, role,
                                                      datetime.datetime.now().strftime("%Y%m%d-%H%M%S")))
    k = 1
    while any(os.path.exists(base + ("-%d" % k if k > 1 else "") + e) for e in (".json", ".txt", ".out")):
        k += 1
    base += "-%d" % k if k > 1 else ""
    env = dict(os.environ, UNDERSTUDY_UNATTENDED="1")
    timed_out = False
    with open(base + ".out", "wb") as so, open(base + ".err", "wb") as se:
        try:  # its own session, so Ctrl+C reaches only us and the step finishes; its group is ended on time-out
            proc = subprocess.Popen(cmd, cwd=bf.ROOT, stdin=subprocess.DEVNULL, stdout=so, stderr=se,
                                    start_new_session=True, env=env)
        except FileNotFoundError:
            proc = None
        if proc:
            CHILD.append(proc)
            try:
                proc.wait(timeout=minutes * 60)
            except subprocess.TimeoutExpired:
                timed_out = True
                end_group(proc)
            except BaseException:
                end_group(proc)
                raise
            finally:
                CHILD.clear()
    out, err = (bf.read_text(base + e) if os.path.getsize(base + e) else "" for e in (".out", ".err"))
    os.remove(base + ".out")
    os.remove(base + ".err")
    if proc is None:
        log("%s command not found: %s; set autopilot.%s in understudy.yaml" % (role, cmd[0], role))
        return None
    record = result_record(out)
    path = base + (".json" if record is not None else ".txt")
    bf.write_text(path, out if record is not None else out + ("\n--- stderr ---\n" + err if err else ""))
    shown = os.path.relpath(path, bf.ROOT) if path.startswith(bf.ROOT + os.sep) else path
    after = progress(book, n)
    f = facts(record)
    code = proc.returncode
    extra = ["output %s" % shown] if record is not None else ["output %s (not JSON)" % shown]
    if record is not None:
        extra += ["error %s" % ("yes" if f["error"] else "no") if f["error"] is not None else "",
                  "refused %d" % len(f["denials"]),
                  "tokens %s in, %s out" % (f["tokens_in"], f["tokens_out"]) if f["tokens_in"] is not None else "",
                  "cost $%.2f" % f["cost"] if isinstance(f["cost"], (int, float)) else "",
                  "turns %s" % f["turns"] if f["turns"] is not None else ""]
    log("%s chapter %d: exit %s, %ds, sections %d -> %d, %s%s, %s" % (
        role, n, "time-out" if timed_out else code, time.time() - start, before[0], after[0], after[1],
        ", held" if us_plan.held_blocks(book, n) else "", ", ".join(e for e in extra if e)))
    if f["denials"]:
        log("%s chapter %d: refused: %s" % (role, n, ", ".join(dict.fromkeys(refused_what(d) for d in f["denials"]))))
    with open(os.path.join(bf.private_dir(), "cost.jsonl"), "a", encoding="utf-8") as c:
        c.write(json.dumps({"book": os.path.basename(book.rstrip(os.sep)), "chapter": n, "role": role,
                            "words": after[2] - before[2], "tokens_in": f["tokens_in"],
                            "tokens_out": f["tokens_out"]}) + "\n")
    return {"before": before, "after": after, "code": code, "record": record, "facts": f, "text": out,
            "stderr": err, "shown": shown, "timed_out": timed_out, "minutes": minutes}


# ---------------------------------------------------------------- what to do next

def review_queue(book, plan):
    """(chapters to review, held chapters) in route order: written and not reviewed, or edited since."""
    status, todo, held = bf.read_status(book), [], []
    for ch in us_plan.route_chapters(book, plan):
        if us_plan.route_sections(book, ch.number) is not None:
            continue
        state = us_plan.chapter_state(book, ch, status)[0]
        if state == "written" or (state == "reviewed" and us_plan.review_stale(book, ch, status)):
            (held if us_plan.held_blocks(book, ch.number) else todo).append(ch.number)
    return todo, held


def plan_steps(book, plan, count, review, review_only=False):
    """For --dry-run: (role, chapter) steps for the next count unfinished chapters, in route order."""
    if review_only:
        return [("reviewer", n) for n in review_queue(book, plan)[0][:count]]
    status, steps = bf.read_status(book), []
    for ch in us_plan.route_chapters(book, plan):
        if us_plan.route_sections(book, ch.number) is not None:
            continue
        state = us_plan.chapter_state(book, ch, status)[0]
        if state == "reviewed" or (state == "written" and not review):
            continue
        review_it = review and not (state == "written" and us_plan.held_blocks(book, ch.number))
        steps += ([("writer", ch.number)] if state != "written" else []) + ([("reviewer", ch.number)] if review_it else [])
        if len({n for _, n in steps}) >= count:
            break
    return steps


def on_ctrl_c(*_):
    if STOP:
        raise KeyboardInterrupt
    STOP.append(1)
    print("\nautopilot: stopping after the current step (Ctrl+C again to stop now)")


def on_term(*_):
    raise SystemExit(143)


def parse(argv):
    """(book argument, options) or (None, the one line to print) for bad input."""
    opts, args, i = {}, [], 0
    while i < len(argv):
        a = argv[i]
        if a in VALUED:
            if i + 1 >= len(argv):
                return None, "%s needs a number" % a
            try:
                value = float(argv[i + 1])
            except ValueError:
                return None, "%s takes a number, not %r" % (a, argv[i + 1])
            if value < 0 or value != value or (a == "--chapters" and (value != int(value) or value < 1)) \
                    or (a == "--step-minutes" and value == 0):
                return None, "%s takes %s, not %s" % (a, "a whole number of 1 or more" if a == "--chapters" else
                                                      "a number above 0" if a == "--step-minutes" else
                                                      "a number of 0 or more", argv[i + 1])
            opts[a] = int(value) if a == "--chapters" else value
            i += 2
            continue
        if a.startswith("-"):
            if a not in SWITCHES:
                return None, "unknown option %s: see python3 scripts/us_autopilot.py --help" % a
            opts[a] = True
        else:
            args.append(a)
        i += 1
    if len(args) > 1:
        return None, "one book at a time, not %s" % " and ".join(args)
    if opts.get("--review-only") and opts.get("--no-review"):
        return None, "--review-only and --no-review cannot be used together"
    return (args[0] if args else None), opts


# ---------------------------------------------------------------- one autopilot per book

def take_lock(slug):
    """Write our process id to the book's lock; a lock whose process is gone is taken over. Path or None."""
    path = os.path.join(bf.private_dir(), "autopilot-%s.lock" % slug)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    for _ in range(2):
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
        except FileExistsError:
            try:
                pid = int(bf.read_text(path).strip() or 0)
            except (OSError, ValueError):
                pid = 0
            alive = False
            if pid > 0:
                try:
                    os.kill(pid, 0)
                    alive = True
                except ProcessLookupError:
                    alive = False
                except PermissionError:
                    alive = True
            if alive:
                print("autopilot: another autopilot (process %d) is working on %s; let it finish, or stop it "
                      "and run this again" % (pid, slug))
                return None
            log("took over the lock of process %s, which is no longer running" % (pid or "unknown"))
            try:
                os.remove(path)
            except FileNotFoundError:
                pass
            continue
        with os.fdopen(fd, "w") as f:
            f.write("%d\n" % os.getpid())
        return path
    return None


def drop_lock(path):
    try:
        if path and bf.read_text(path).strip() == str(os.getpid()):
            os.remove(path)
    except OSError:
        pass


# ---------------------------------------------------------------- main

def main(argv):
    if "--help" in argv or "-h" in argv or not argv:
        print(__doc__.strip())
        return 0 if argv else 2
    arg, opts = parse(argv)
    if arg is None:
        print("autopilot: " + (opts if isinstance(opts, str) else "name a book: python3 scripts/us_autopilot.py BOOK"))
        return 2
    book = bf.resolve_book(arg)
    arg = os.path.basename(book) if os.path.dirname(book) == bf.book_root() else book
    slug = os.path.basename(book.rstrip(os.sep))
    plan = bf.load_plan(book)
    if plan is None:
        print("autopilot: no book at %s (no PLAN.md): name a book folder, such as book/<subject>" % book)
        return 2
    count, minutes = opts.get("--chapters", 10 ** 6), opts.get("--minutes", 0)
    step_minutes = opts.get("--step-minutes", 90)
    review_only = bool(opts.get("--review-only"))
    review, tpl = not opts.get("--no-review"), templates()
    if "docker" in [v.lower() for v in bf.plan_meta(book, "state")] and not opts.get("--allow-docker"):
        print("autopilot: %s %s: its plan says state: docker, which needs the Docker socket outside the sandbox; "
              "add --allow-docker to run it anyway" % ("a real run would skip" if opts.get("--dry-run") else "skipping", slug))
        if not opts.get("--dry-run"):
            return 0
    by_section = [c.number for c in us_plan.route_chapters(book, plan) if us_plan.route_sections(book, c.number) is not None]
    if by_section:
        print("autopilot: leaving out chapter%s %s: the route names sections of %s and autopilot writes whole chapters" % (
            "" if len(by_section) == 1 else "s", ", ".join(map(str, by_section)), "it" if len(by_section) == 1 else "them"))
    roles = ["reviewer"] if review_only else ["writer", "reviewer"] if review else ["writer"]
    default = default_template()
    warnings = ["warning: the %s command from understudy.yaml has no allow list (--allowedTools); it runs as given"
                % " and ".join(r for r in roles if tpl[r] != default and not has_allow_list(tpl[r]))] \
        if any(tpl[r] != default and not has_allow_list(tpl[r]) for r in roles) else []
    refusal = None
    if not opts.get("--no-sandbox"):
        for r in roles:
            on, where = sandbox_state(tpl[r])
            if on is None:
                refusal = ("the %s command (%s) is not Claude Code: Codex and Gemini CLI have no sandbox this "
                           "product can check, so run it with --no-sandbox if you accept that" % (r, where))
                break
            if not on:
                refusal = ("the sandbox is off in the settings the assistant will use (%s): add %s to "
                           ".claude/settings.json, or run with --no-sandbox" % (where, SANDBOX_LINE))
                break
    if opts.get("--dry-run"):
        for line in warnings:
            print("autopilot: " + line)
        for role, n in plan_steps(book, plan, count, review, review_only):
            print("cd %s && UNDERSTUDY_UNATTENDED=1 %s" % (shlex.quote(bf.ROOT), shlex.join(command(tpl[role], PROMPTS[role] % (arg, n)))))
            print("%s %s %s" % (sys.executable, os.path.join(bf.ROOT, "scripts", "us_index.py"), book))
            print("git commit (only if %s is a book repository)" % book)
        if refusal:
            print("autopilot: a real run would not start: " + refusal)
        return 0
    if refusal:
        print("autopilot: not starting: " + refusal)
        return 1
    lock = take_lock(slug)
    if lock is None:
        return 1
    signal.signal(signal.SIGINT, on_ctrl_c)
    signal.signal(signal.SIGTERM, on_term)
    try:
        for line in warnings:
            log(line)
        return loop(book, arg, tpl, count, minutes, step_minutes, review, review_only)
    finally:
        for proc in list(CHILD):
            end_group(proc)
        drop_lock(lock)


def loop(book, arg, tpl, count, minutes, step_minutes, review, review_only):
    start, done, to_review, reasons, tried = time.time(), 0, None, [], set()
    log("start %s: chapters %s, minutes %s, step limit %g minutes, %s" % (
        arg, count if count < 10 ** 6 else "all", minutes or "no limit", step_minutes,
        "review only" if review_only else "review %s" % review))
    code = 0
    while True:
        if review_only:
            queue, _ = review_queue(book, bf.load_plan(book))
            queue = [n for n in queue if n not in tried]
            nxt = ("reviewer", queue[0]) if queue else None
        else:
            found = us_plan.next_to_write(book, bf.load_plan(book), whole_only=True)
            nxt = ("reviewer", to_review) if to_review else ("writer", found[0].number) if found else None
        if STOP:
            reason = "stopped by Ctrl+C"
        elif done >= count:
            reason = "%d chapter%s %s" % (done, "" if done == 1 else "s", "reviewed" if review_only else "done")
        elif minutes and time.time() - start >= minutes * 60:
            reason = "time limit of %g minutes reached" % minutes
        elif len(reasons) >= 2:
            reason, code = "two runs in a row made no progress", 1
        elif reasons and reasons[-1].startswith("the usage limit"):
            reason, code = "the usage limit was reached", 1
        elif not nxt:
            reason = "every written chapter is reviewed" if review_only else "the book is written"
        else:
            role, n = nxt
            step = run_agent(role, tpl[role], arg, book, n, step_minutes)
            if step is None:
                reason, code = "%s command not found" % role, 1
                break
            before, after = step["before"], step["after"]
            if role == "reviewer":
                moved = after[1] == "reviewed" and not us_plan.review_stale(book, bf.load_plan(book).chapter(n),
                                                                           bf.read_status(book))
            else:
                moved = after[0] > before[0]
            moved = moved and not step["timed_out"]
            if not moved:
                why = why_no_progress(step)
                log("%s chapter %d: no progress: %s" % (role, n, why))
                reasons.append(why)
                if review_only:
                    tried.add(n)
                continue
            reasons = []
            finished = after[1] in ("written", "reviewed")
            held = bool(us_plan.held_blocks(book, n))
            total = len(bf.load_plan(book).chapter(n).sections)
            after_step(book, arg, "chapter %d %s" % (n, "reviewed" if role == "reviewer" else
                                                       ("written, held" if held else "written") if finished else
                                                       "%d of %d sections written" % (after[0], total)))
            if review_only:
                tried.add(n)
                done += 1
                continue
            if after[1] == "written" and held:
                log("chapter %d: written, held: not reviewed until its held blocks run in a normal session "
                    "(private/held.md)" % n)
            to_review = n if after[1] == "written" and review and not held else None
            done += finished and not to_review
            continue
        break
    log("stop: " + reason)
    if reason.startswith(("two runs", "the usage limit")):
        for why in dict.fromkeys(reasons):
            log("reason: " + why)
    plan = bf.load_plan(book)
    held = [ch.number for ch in plan.chapters if us_plan.held_blocks(book, ch.number)]
    for n in held:
        log("chapter %d: written, held (%d block%s in private/held.md): run it in a normal session" % (
            n, len(us_plan.held_blocks(book, n)), "" if len(us_plan.held_blocks(book, n)) == 1 else "s"))
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
