#!/usr/bin/env python3
"""Tests for the rough edges of work order 18: the goal's track: line, the time-out and stale-output cures, shell
variables carried between a chapter's console blocks, the order notes summed up, an empty output fence filled.
(The wholly-later card is in tests/tools/stage5.py, the doctor's heading in tests/tools/doctor.py.)

    python3 tests/tools/edges.py

Prints one line per test and "N passed, M failed"; exit 1 on failure.
"""
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SCRIPTS = os.path.join(ROOT, "scripts")
sys.path.insert(0, SCRIPTS)
TMP = tempfile.mkdtemp(prefix="us-edges-test-")
TESTS = []
COUNT = [0]


def test(fn):
    TESTS.append(fn)
    return fn


def check(cond, msg):
    if not cond:
        raise AssertionError(msg)


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def run(script, *args, env=None):
    e = dict(os.environ, UNDERSTUDY_PRIVATE=os.path.join(TMP, "private"), **(env or {}))
    p = subprocess.run([sys.executable, os.path.join(SCRIPTS, script)] + [str(a) for a in args],
                       capture_output=True, text=True, env=e)
    return p.returncode, (p.stdout + p.stderr).splitlines()


def chapter(run_line, body):
    """A one-chapter book; returns the chapter file."""
    COUNT[0] += 1
    b = os.path.join(TMP, "b%d" % COUNT[0])
    write(os.path.join(b, "PLAN.md"), "# T\nfor: x\nrun: %s\n\n### 1 One\n1.1 A\n" % run_line)
    path = os.path.join(b, "chapters", "01-one.md")
    write(path, "# Chapter 1: One\n\n## 1.1 A\n\n" + body)
    return path


@test
def a_goals_track_line_names_only_the_rows_of_its_steps():
    import us_path
    cur = us_path.Curriculum()
    tmap = cur.find_map("ai/ai-engineering")
    if tmap is None:
        print("skip  a_goals_track_line_names_only_the_rows_of_its_steps: no ai/ai-engineering map")
        return
    subjects = [us_path.subject_of(c[1])[0] for _, c in tmap.rows() if len(c) > 1]
    for k, block in enumerate(us_path.goal_blocks(tmap), 1):
        steps = {i for i, _ in us_path.card_refs(block["notes"].get("Steps", [0, ""])[1])[0]}
        code, out = run("us_path.py", "goal", "ai/ai-engineering", k)
        line = next(l for l in out if l.startswith("track: "))
        rows = us_path.parse_steps(line.split(" ", 2)[2]) if len(line.split()) > 2 else []
        check({subjects[n - 1] for n in rows} == steps & set(subjects), (k, line, steps))


@test
def a_time_out_names_the_cure():
    path = chapter("python", "<!-- code: id=slow timeout=1 -->\n```python\nwhile True:\n    pass\n```\n")
    code, out = run("us_run.py", path)
    hit = [l for l in out if "timed out after 1s" in l]
    check(hit and hit[0].endswith("if it really needs longer, add timeout=SECONDS to its marker)"), out)


@test
def stale_output_names_varies():
    path = chapter("python", '<!-- code: id=hi -->\n```python\nprint("hi")\n```\n')
    run("us_run.py", path)
    write(path, read(path).replace("```text\nhi\n```", "```text\nho\n```"))
    code, out = run("us_run.py", path, "--check")
    hit = [l for l in out if "pasted output differs from a fresh run" in l]
    check(hit and hit[0].endswith("add varies to its marker: <!-- code: id=hi varies -->)"), out)


@test
def shell_variables_carry_from_block_to_block():
    path = chapter("console", "<!-- code: id=set-it -->\n```console\n$ f=notes.txt\n$ export G=two\n$ touch \"$f\"\n```\n\n"
                   "<!-- code: id=use-it -->\n```console\n$ echo \"$f $G\"\n$ ls $f\n```\n")
    code, out = run("us_run.py", path)
    text = read(path)
    check(code == 0 and "$ echo \"$f $G\"\nnotes.txt two\n$ ls $f\nnotes.txt\n" in text, (out, text))


@test
def order_notes_past_three_are_summed_up():
    import us_plan
    import us_bookfmt as bf
    COUNT[0] += 1
    b = os.path.join(TMP, "orders%d" % COUNT[0])
    write(os.path.join(b, "PLAN.md"), "# T\nfor: x\nrun: none\n\n### 1 One\n1.1 A\n")
    notes = [(10 + k, "note: c%d step 6 is taught in chapter 1, before step 2 (chapter 2); the card teaches them the "
                      "other way round: is this order meant?" % k) for k in range(5)]
    real = us_plan.check_plan
    us_plan.check_plan = lambda plan: (real(plan)[0], real(plan)[1] + notes)
    import io
    import contextlib
    for orders, want in ((False, 4), (True, 5)):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            us_plan.cmd_check(b, orders)
        lines = [l for l in buf.getvalue().splitlines() if "order" in l]
        check(len(lines) == want, lines)
    check(lines[-1].endswith("is this order meant?") and buf.getvalue().count("more order notes") == 0, lines)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        us_plan.cmd_check(b)
    check("warn PLAN.md:13: and 2 more order notes (python3 scripts/us_plan.py check %s --orders lists them); a plan "
          "that follows its goal's Order may ignore them." % b in buf.getvalue(), buf.getvalue())
    us_plan.check_plan = real
    check(run("us_plan.py", "check", b, "--bogus")[0] != 0 and bf is not None, "unknown option refused")


@test
def an_empty_fence_under_a_program_is_filled():
    path = chapter("python", '<!-- code: id=a -->\n```python\nprint("hi")\n```\n\n```\n```\n\nDone.\n')
    code, out = run("us_run.py", path)
    text = read(path)
    check(code == 0 and text.count("```") == 4 and '```python\nprint("hi")\n```\n```text\nhi\n```\n\nDone.' in text,
          (out, text))


def main():
    passed = failed = 0
    for fn in TESTS:
        try:
            fn()
            print("ok    " + fn.__name__)
            passed += 1
        except Exception as exc:  # noqa: BLE001
            print("FAIL  %s: %s" % (fn.__name__, str(exc).replace("\n", " | ")[:600]))
            failed += 1
    shutil.rmtree(TMP, ignore_errors=True)
    print("%d passed, %d failed" % (passed, failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
