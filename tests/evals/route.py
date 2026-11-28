#!/usr/bin/env python3
"""Routing check with the real assistant: which skill does it load first for each message of routing.md?

    python3 tests/evals/route.py              all 18 messages (slow, costs a little; not in any default suite)
    python3 tests/evals/route.py 1 7 11       only these messages
    python3 tests/evals/route.py --self-test  the stream parser on a recorded sample stream; no assistant call

Each message runs once as `claude -p MESSAGE --output-format stream-json --verbose --permission-mode dontAsk
--max-turns 3` from the repository folder (120 seconds at most); the first skill it loads (a Skill tool call,
or a Read of a .claude/skills/*/SKILL.md) is compared with the Expected column. Messages marked "no book/, no
private/" run in a temporary copy of the repository without those folders. Prints a table and writes
tests/evals/ROUTING-RESULTS.md with the date and the model.

When `claude` is missing, or it cannot reach the service, it says so in one line, exits 0 and writes nothing.
"""
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
TABLE = os.path.join(HERE, "routing.md")
RESULTS = os.path.join(HERE, "ROUTING-RESULTS.md")
TIMEOUT = 120
MAX_TURNS = "3"
SKILL_FILE = re.compile(r"\.claude/skills/([\w.-]+)/SKILL\.md$")


class Unreachable(Exception):
    """claude ran but could not reach the service (or is not installed)."""


def messages(path=TABLE):
    """[(number, message, set of expected skills ("none" for no skill), bare)] from the table in routing.md."""
    rows = []
    for line in open(path, encoding="utf-8"):
        m = re.match(r'^\|\s*(\d+)\s*\|\s*"(.*)"(.*?)\|\s*(.*?)\s*\|\s*$', line)
        if not m:
            continue
        number, message, note, expected = int(m.group(1)), m.group(2), m.group(3), m.group(4)
        rows.append((number, message, {x.strip() for x in expected.split(" or ")},
                     "no `book/`" in note and "no `private/`" in note))
    return rows


def first_skill(lines):
    """(first skill loaded or None, model or "", why it could not run or "") from stream-json lines."""
    model, unreachable = "", ""
    for line in lines:
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            event = json.loads(line)
        except ValueError:
            continue
        kind = event.get("type")
        if kind == "system" and event.get("subtype") == "init":
            model = event.get("model") or model
        elif kind == "assistant" and event.get("parent_tool_use_id") in (None, ""):
            for block in (event.get("message") or {}).get("content") or []:
                if not isinstance(block, dict) or block.get("type") != "tool_use":
                    continue
                args = block.get("input") or {}
                if block.get("name") == "Skill":
                    name = args.get("skill") or args.get("command") or args.get("name") or ""
                    return name.lstrip("/").split(":")[-1].split()[0] if name.strip() else "?", model, ""
                m = SKILL_FILE.search(str(args.get("file_path", "")).replace("\\", "/"))
                if block.get("name") == "Read" and m:
                    return m.group(1), model, ""
        elif kind == "result" and (event.get("terminal_reason") == "api_error" or
                                   event.get("is_error") and event.get("api_error_status")):
            unreachable = str(event.get("result") or "api_error").splitlines()[0]
    return None, model, unreachable


def bare_copy():
    """A temporary copy of the repository without book/ and private/ (nor .git)."""
    top = tempfile.mkdtemp(prefix="us-route-")
    dest = os.path.join(top, os.path.basename(ROOT))
    shutil.copytree(ROOT, dest, symlinks=True, ignore=lambda folder, names: [
        n for n in names if n == "__pycache__" or folder == ROOT and n in ("book", "private", ".git")])
    return top, dest


def ask(message, cwd, env):
    """(skill or None, model) for one message; raises Unreachable."""
    argv = ["claude", "-p", message, "--output-format", "stream-json", "--verbose", "--permission-mode", "dontAsk",
            "--max-turns", MAX_TURNS]
    proc = subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True, start_new_session=True)
    try:
        out, _ = proc.communicate(timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        proc.kill()
        out, _ = proc.communicate()      # a skill loaded before the time ran out still counts
    skill, model, unreachable = first_skill(out.splitlines())
    if unreachable and skill is None:
        raise Unreachable(f"claude could not reach the service ({unreachable}); no results written")
    return skill, model


def verdict(skill, expected):
    return (skill or "none") in expected


def table(rows):
    lines = ["| # | Message | Expected | Loaded | |", "|---|---|---|---|---|"]
    for number, message, expected, skill in rows:
        lines.append(f"| {number} | {message} | {' or '.join(sorted(expected))} | {skill or 'none'} | "
                     f"{'ok' if verdict(skill, expected) else 'MISS'} |")
    return lines


def main(argv):
    if "--self-test" in argv:
        return self_test()
    if shutil.which("claude") is None:
        print("route.py: no `claude` command on this machine; nothing run, no results written")
        return 0
    want = {int(a) for a in argv if a.isdigit()}
    rows, models, bare = [], set(), None
    env = {k: v for k, v in os.environ.items() if k != "UNDERSTUDY_PRIVATE"}
    try:
        for number, message, expected, no_book in messages():
            if want and number not in want:
                continue
            if no_book and bare is None:
                bare = bare_copy()
            skill, model = ask(message, bare[1] if no_book else ROOT, env)
            models.add(model or "unknown model")
            rows.append((number, message, expected, skill))
            print(f"{number:>2}  {skill or 'none':<10}  {'ok' if verdict(skill, expected) else 'MISS'}", flush=True)
    except Unreachable as e:
        print(f"route.py: {e}")
        return 0
    finally:
        if bare:
            shutil.rmtree(bare[0], ignore_errors=True)
    hits = sum(verdict(s, e) for _, _, e, s in rows)
    out = table(rows)
    print("\n".join(out))
    print(f"{hits} of {len(rows)}")
    day = datetime.date.today().strftime("%-d %B %Y")
    with open(RESULTS, "w", encoding="utf-8") as f:
        f.write(f"# Routing results\n\n{day}, model {', '.join(sorted(models))}, `claude -p` from the repository "
                f"folder (tests/evals/route.py): {hits} of {len(rows)}.\n\n" + "\n".join(out) + "\n")
    print(f"written {os.path.relpath(RESULTS, ROOT)}")
    return 0


# ---------------------------------------------------------------- the parser on a recorded stream

SAMPLE = [  # a stream of our own making, in the shape `claude -p --output-format stream-json --verbose` prints
    '{"type":"system","subtype":"init","model":"claude-haiku-4-5","skills":["us-start","us-write"]}',
    '{"type":"assistant","message":{"content":[{"type":"text","text":"Let me look."}]},"parent_tool_use_id":null}',
    '{"type":"assistant","message":{"content":[{"type":"tool_use","name":"Glob","input":{"pattern":"book/*"}}]},'
    '"parent_tool_use_id":null}',
    '{"type":"assistant","message":{"content":[{"type":"tool_use","name":"Skill","input":{"skill":"us-draw"}}]},'
    '"parent_tool_use_id":"toolu_sub"}',
    '{"type":"assistant","message":{"content":[{"type":"tool_use","name":"Skill","input":{"skill":"us-start"}}]},'
    '"parent_tool_use_id":null}',
    '{"type":"assistant","message":{"content":[{"type":"tool_use","name":"Skill","input":{"skill":"us-write"}}]},'
    '"parent_tool_use_id":null}',
    '{"type":"result","subtype":"success","is_error":false,"result":"Hi!"}',
]
READ_SAMPLE = [
    '{"type":"system","subtype":"init","model":"m"}',
    '{"type":"assistant","message":{"content":[{"type":"tool_use","name":"Read",'
    '"input":{"file_path":"/x/understudy/.claude/skills/us-review/SKILL.md"}}]},"parent_tool_use_id":null}',
]
NONE_SAMPLE = ['{"type":"system","subtype":"init","model":"m"}',
               '{"type":"assistant","message":{"content":[{"type":"text","text":"Canberra."}]}}',
               '{"type":"result","subtype":"success","is_error":false,"result":"Canberra."}']
DOWN_SAMPLE = ['{"type":"system","subtype":"init","model":"m"}',
               '{"type":"assistant","message":{"content":[]},"error":"authentication_failed"}',
               '{"type":"result","subtype":"success","is_error":true,"terminal_reason":"api_error",'
               '"result":"Authentication error · This may be a temporary network issue, please try again"}']


def self_test():
    checks = [
        ("the first Skill call of the main conversation, not a subagent's", first_skill(SAMPLE),
         ("us-start", "claude-haiku-4-5", "")),
        ("a Read of a SKILL.md counts as loading it", first_skill(READ_SAMPLE), ("us-review", "m", "")),
        ("no skill: none", first_skill(NONE_SAMPLE), (None, "m", "")),
        ("api_error: cannot reach the service", first_skill(DOWN_SAMPLE)[2],
         "Authentication error · This may be a temporary network issue, please try again"),
        ("18 messages read from routing.md, #1 bare, #16 either of two",
         (len(messages()), messages()[0][3], messages()[15][2], sum(m[3] for m in messages())),
         (18, True, {"us-start", "us-map"}, 1)),
        ("'none' expected and none loaded is a hit", verdict(None, {"none"}) and not verdict("us-start", {"none"}),
         True),
    ]
    bad = 0
    for name, got, want in checks:
        ok = got == want
        bad += not ok
        print(("ok    " if ok else "FAIL  ") + name + ("" if ok else f": {got!r}"))
    print(f"{len(checks) - bad} passed, {bad} failed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
