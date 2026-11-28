#!/usr/bin/env python3
"""Tests for the habits as outcomes (work order 15): the book's own shelf (LIBRARY.md) and words (WORDS.md), the
q tag attributes read=, look= and type=draw, the due lines of `us_plan.py brief` and their NOTEs in us_check.py,
the chapter `shelf:` line, `us_practice.py habits`, the measured cost, the resume note for sections written
before any whole chapter, a `|` in a section title, and that an old book's brief, check and resume are unchanged.

    python3 tests/tools/habits.py

Prints one line per test and "N passed, M failed"; exit 1 on failure.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SCRIPTS = os.path.join(ROOT, "scripts")
FIXTURE = os.path.join(ROOT, "tests", "book", "fixture")
TMP = tempfile.mkdtemp(prefix="us-habits-test-")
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


def private(switch=False):
    """A fresh private folder; switch: the "become an engineer" switch is on (private/standard.md)."""
    COUNT[0] += 1
    path = os.path.join(TMP, "private%d" % COUNT[0])
    os.makedirs(path)
    if switch:
        write(os.path.join(path, "standard.md"), "# Standard\n")
    return path


def run(priv, script, *args, home=None):
    env = dict(os.environ, UNDERSTUDY_PRIVATE=priv)
    env.pop("UNDERSTUDY_TODAY", None)
    p = subprocess.run([sys.executable, os.path.join(home or ROOT, "scripts", script)] + [str(a) for a in args],
                       capture_output=True, text=True, env=env)
    return p.returncode, (p.stdout + p.stderr).splitlines()


QUESTION = ("<!-- q: idea=%s type=%s%s -->\n1. %s\n\n<details>\n<summary>Answer</summary>\n\nThe answer.\n\n"
            "</details>\n\n")
CHECKLIST = "<!-- checklist: id=drawn -->\n- Has a box?\n- Has an arrow?\n- Has a label?\n\n"


def lesson(n, idea, body="", questions=""):
    return "## %d.1 Lesson %d\n\nA plain lesson on the %s.\n\n%s**Check yourself**\n\n%s" % (
        n, n, idea, body, questions or QUESTION % (idea, "recall", "", "What is it?"))


def practice(n, idea, tasks=""):
    return "## %d.2 Practice: %d\n\n%s" % (n, n, tasks or QUESTION % (idea, "build", "", "Build it."))


def book(chapters=4, kind="skill", texts=None, extra=None, name="hb"):
    """A run: none book with `chapters` teaching chapters (N.1 lesson teaching iN, N.2 practice) and BOOK.md."""
    COUNT[0] += 1
    path = os.path.join(TMP, "shelf%d" % COUNT[0], name)
    plan = "# Habits\nfor: a tester\nrun: none\n\n" + "".join(
        "### %d C%d\n%s%d.1 Lesson %d | teaches: i%d\n%d.2 Practice: %d | practice\n\n" % (
            n, n, (extra or {}).get(n, ""), n, n, n, n, n) for n in range(1, chapters + 1))
    write(os.path.join(path, "PLAN.md"), plan)
    write(os.path.join(path, "BOOK.md"), "Reader: a tester\nPromise: habits\nKind: %s\n" % kind)
    for n, text in (texts or {}).items():
        write(os.path.join(path, "chapters", "%02d-c%d.md" % (n, n)), "# Chapter %d: C%d\n\n" % (n, n) + text)
    return path


def has(lines, text):
    return any(text in l for l in lines)


def old_scripts():
    """The scripts as they were before this work order (git HEAD), in a temp folder; None without git."""
    home = os.path.join(TMP, "before")
    if os.path.isdir(home):
        return home
    for name in os.listdir(SCRIPTS):
        if name.endswith(".py"):
            proc = subprocess.run(["git", "show", "HEAD:scripts/" + name], cwd=ROOT, capture_output=True, text=True)
            if proc.returncode:
                return None
            write(os.path.join(home, "scripts", name), proc.stdout)
    for name in ("rules", "AGENTS.md", "understudy.yaml", "curriculum"):
        src = os.path.join(ROOT, name)
        (shutil.copytree if os.path.isdir(src) else shutil.copy)(src, os.path.join(home, name))
    return home


def product_with_books(books):
    """A copy of the scripts whose book root holds the given {name: folder} books."""
    COUNT[0] += 1
    home = os.path.join(TMP, "home%d" % COUNT[0])
    shutil.copytree(SCRIPTS, os.path.join(home, "scripts"), ignore=shutil.ignore_patterns("__pycache__"))
    for name in ("rules", "understudy.yaml", "curriculum"):
        src = os.path.join(ROOT, name)
        (shutil.copytree if os.path.isdir(src) else shutil.copy)(src, os.path.join(home, name))
    for name, folder in books.items():
        shutil.copytree(folder, os.path.join(home, "book", name))
    return home

# ---------------------------------------------------------------- an old book sees what it saw before


@test
def an_old_book_sees_the_same_brief_check_and_resume():
    home = old_scripts()
    if home is None:
        print("skip  an_old_book_sees_the_same_brief_check_and_resume: no git HEAD to compare with")
        return
    b = os.path.join(TMP, "old", "fx")
    shutil.copytree(FIXTURE, b)
    write(os.path.join(b, "BOOK.md"), "Reader: a beginner\nPromise: C\nKind: language\n")
    for args in (("us_plan.py", "brief", b, "2"), ("us_plan.py", "check", b), ("us_check.py", b, "1"),
                 ("us_check.py", b), ("us_resume.py", b)):
        new_priv, old_priv = private(), private()
        new, old = run(new_priv, *args), run(old_priv, *args, home=home)
        cure = (r"; if it changes on every run, as dates or process numbers do, add varies to its marker: "
                r"<!-- code: id=\S+ varies -->")     # added by work order 18: absent from an older HEAD, present after
        new = (new[0], [re.sub(cure, "", l.replace(new_priv, "PRIVATE")) for l in new[1]])
        old = (old[0], [re.sub(cure, "", l.replace(old_priv, "PRIVATE")) for l in old[1]])
        check(new == old, (args, old, new))
        if args[0] == "us_resume.py":
            check(read(os.path.join(new_priv, "RESUME.md")) == read(os.path.join(old_priv, "RESUME.md")), "RESUME.md")

# ---------------------------------------------------------------- LIBRARY.md, read=, look=, type=draw


ENTRY = ("### %s\n- kind: %s\n- title: A paper\n- link: https://example.org/p\n- cost: free\n- checked: %s\n"
         "- chapter: %s\n- why: what failed before it\n\n")


@test
def library_entries_and_the_questions_on_them():
    tasks = (QUESTION % ("i2", "build", ' read="paper"', "Build it.") + QUESTION % ("i2", "draw", "", "Draw it.")
             + QUESTION % ("i2", "apply", ' look="the man page" read="gone"', "Find the default."))
    b = book(texts={2: lesson(2, "i2") + practice(2, "i2", tasks)})
    write(os.path.join(b, "LIBRARY.md"), "# Library\n\n- none: 1 (2026-01-05, nothing fits yet)\n- none: 2 (soon)\n\n"
          + ENTRY % ("paper", "classic", "2025-01-01", "2") + ENTRY % ("broken", "podcast", "2026-01-01", "2")
          + ENTRY % ("later", "case", "2099-01-01", "3"))
    code, out = run(private(), "us_check.py", b, "2")
    check(has(out, "ERROR LIBRARY.md:6 paper has 1 question with read=\"paper\" in chapter 2; give it at least two"), out)
    check(has(out, "NOTE LIBRARY.md:6 paper was checked on 2025-01-01, more than six months ago"), out)
    check(has(out, "ERROR LIBRARY.md:15 broken has kind 'podcast'"), out)
    check(has(out, "ERROR LIBRARY.md:4 cannot read '- none: 2 (soon)'"), out)
    check(has(out, 'q tag has read="gone", which LIBRARY.md has no entry for'), out)
    check(has(out, "2.2 a type=draw task needs a finish line"), out)
    check(not has(out, "later") and not has(out, "type 'draw'") and not has(out, "unknown"), out)
    fixed = tasks.replace("Draw it.\n\n", "Draw it.\n\n" + CHECKLIST).replace('read="gone"', 'read="paper"')
    write(os.path.join(b, "chapters", "02-c2.md"), "# Chapter 2: C2\n\n" + lesson(2, "i2") + practice(2, "i2", fixed))
    code, out = run(private(), "us_check.py", b, "2")
    check(not has(out, 'read="gone"') and not has(out, "type=draw task needs") and not has(out, "ERROR LIBRARY.md:6"), out)

# ---------------------------------------------------------------- what is due


def doses(out):
    """The outside-dose lines of a brief, by kind."""
    return [k for k, start in (("reading", "Outside reading due"), ("look", "One find-it-yourself task"),
                               ("draw", "One draw-it-by-hand task")) for l in out if l.startswith(start)]


@test
def a_due_reading_is_the_one_dose():
    b = book(kind="system", texts={3: lesson(3, "i3") + practice(3, "i3")})
    on = private(switch=True)
    code, out = run(on, "us_plan.py", "brief", b, "3")
    reading = [l for l in out if l.startswith("Outside reading due")]
    check(doses(out) == ["reading"] and reading[0].startswith(
        "Outside reading due (about one for every three chapters): for what chapters 1 to 3 teach, find ONE original "
        "source") and reading[0].endswith('write "- none: 3 (date, why)" in LIBRARY.md. It takes the place of one '
                                          'on-your-own task; the practice keeps its usual size.'), out)
    check(has(out, "Add to WORDS.md one line") and has(out, "| at: 3.M |"), out)
    code, out = run(on, "us_check.py", b, "3")
    check(has(out, "an outside reading is due (chapters 1 to 3)") and not has(out, "no find-it-yourself task") and
          not has(out, "no draw-it-by-hand task"), out)
    check(doses(run(on, "us_plan.py", "brief", book(kind="skill"), "3")[1]) == ["reading"], "any book kind")
    write(os.path.join(b, "LIBRARY.md"), "- none: 3 (2026-11-01, nothing fits a beginner yet)\n")
    check(doses(run(on, "us_plan.py", "brief", b, "4")[1]) == ["draw"], "one teaching chapter since the none: line")


@test
def the_drawing_rule_alternates_drawing_and_finding():
    b = book(kind="system", texts={2: lesson(2, "i2") + practice(2, "i2")})
    on = private(switch=True)
    code, out = run(on, "us_plan.py", "brief", b, "2")
    check(doses(out) == ["draw"] and has(out, "drawing-ladder.md. It takes the place of one on-your-own task"), out)
    check(doses(run(on, "us_plan.py", "brief", b, "1")[1]) == [], "not in chapter 1")
    code, out = run(on, "us_check.py", b, "2")
    check(has(out, "no draw-it-by-hand task") and not has(out, "no find-it-yourself task"), out)
    track = book(kind="skill")                               # a system-design book from the roadmap: Kind: skill
    write(os.path.join(track, "PLAN.md"), read(os.path.join(track, "PLAN.md")).replace(
        "run: none\n", "run: none\ntrack: system-design/foundations\n"))
    check(doses(run(on, "us_plan.py", "brief", track, "2")[1]) == ["draw"], "track: system-design draws")
    write(os.path.join(track, "LIBRARY.md"), "- none: 3 (2026-11-01, nothing fits yet)\n")
    check(doses(run(on, "us_plan.py", "brief", track, "3")[1]) == ["look"], "odd chapter: find it yourself")


@test
def a_tool_book_finds_a_detail():
    b = book(kind="tool", texts={3: lesson(3, "i3") + practice(3, "i3")})
    off = private()
    code, out = run(off, "us_plan.py", "brief", b, "3")
    check(doses(out) == ["look"] and has(out, 'look="where they find it". It takes the place') and
          not has(out, "WORDS.md"), out)
    code, out = run(off, "us_check.py", b, "3")
    check(has(out, "no find-it-yourself task") and not has(out, "draw-it") and not has(out, "outside reading"), out)
    check(doses(run(private(switch=True), "us_plan.py", "brief", book(kind="system"), "2")[1]) == ["draw"],
          "a system book with the switch: the drawing rule first")
    check(doses(run(off, "us_plan.py", "brief", book(kind="system"), "2")[1]) == ["look"], "switch off: a detail")
    code, out = run(off, "us_plan.py", "brief", book(kind="skill"), "1")   # a new book: nothing written yet
    check(has(out, "Add to WORDS.md one line") and has(out, "| at: 1.M |") and doses(out) == [], out)

# ---------------------------------------------------------------- WORDS.md


@test
def book_words_are_checked_due_again_and_said():
    b = book(texts={2: lesson(2, "i2", "A pipe joins two programs.\n\n")})
    write(os.path.join(b, "WORDS.md"), "# Words\n\n"
          "- **pipe** | at: 2.1 | means: one program's output is the next one's input | said: \"Pipe it into sort.\"\n"
          "- **socket** | at: 2.1 | means: an end of a connection | said: \"The socket is closed.\"\n"
          "- **ghost** | at: 2.9 | means: nothing | said: \"No.\"\n"
          "- **far** | at: 1.1 | means: a word from long ago | said: \"Far away.\"\n")
    code, out = run(private(), "us_check.py", b, "2")
    check(has(out, "ERROR WORDS.md:5 ghost at: 2.9 names a section PLAN.md does not have"), out)
    check(has(out, "NOTE WORDS.md:4 socket does not occur in 2.1") and not has(out, "pipe does not occur"), out)
    code, out = run(private(), "us_plan.py", "brief", b, "3")
    due = out[out.index("Words due again:") + 1:] if "Words due again:" in out else []
    check(due[:2] == [l for l in read(os.path.join(b, "WORDS.md")).splitlines()[2:4]], out)
    check(due[3].startswith("Use each where it fits") and has(out, "Add to WORDS.md one line"), out)
    code, out = run(private(), "us_plan.py", "brief", b, "4")
    check(has(out, "- **far** | at: 1.1") and not has(out, "**pipe**"), out)
    home = product_with_books({"hb": b})
    code, out = run(private(), "us_path.py", "say", "token", "pipe", home=home)
    check(code == 0 and out[0].startswith("- **token** | at: llm-application") and out[1].startswith("- **pipe** |"), out)

# ---------------------------------------------------------------- the chapter shelf: line


@test
def a_shelf_line_is_checked_and_suggested():
    b = book(chapters=2, extra={1: "shelf: tensorflow-playground\n"})
    code, out = run(private(), "us_plan.py", "check", b)
    check(code == 0 and out[-1].startswith("plan ok"), out)
    priv = private()
    code, out = run(priv, "us_resume.py", b)
    note = read(os.path.join(priv, "RESUME.md"))
    check("- To play alongside chapter 1: TensorFlow Playground (free, 45 minutes): https://playground.tensorflow.org/"
          in note, note)
    bad = book(chapters=2, extra={2: "shelf: no-such-game, tensorflow-playground\n"})
    code, out = run(private(), "us_plan.py", "check", bad)
    check(code == 1 and has(out, "error PLAN.md:10: shelf: no entry 'no-such-game' on the curriculum's shelf"), out)

# ---------------------------------------------------------------- the habits report


@test
def habits_counts_what_was_answered():
    tasks = (QUESTION % ("i1", "build", "", "Build it.") + QUESTION % ("i1", "fix", ' read="paper"', "Fix it.")
             + QUESTION % ("i1", "draw", ' read="paper"', "Draw it.") + CHECKLIST
             + QUESTION % ("i1", "apply", ' look="--help"', "Find the flag."))
    b = book(chapters=1, texts={1: lesson(1, "i1") + practice(1, "i1", tasks)})
    write(os.path.join(b, "LIBRARY.md"), ENTRY % ("paper", "classic", "2026-11-01", "1"))
    priv = private()
    code, out = run(priv, "us_practice.py", "habits", b)
    check(code == 0 and len(out) == 6 and out[1].startswith("Outside readings: 1 classic; 0 with all"), out)
    empty = private()
    code, out = run(empty, "us_practice.py", "habits", book(chapters=1, texts={1: lesson(1, "i1") + practice(1, "i1")}))
    check(out == ["Nothing to count yet: no answered question, no LIBRARY.md entry, no term asked, no held block."]
          and read(os.path.join(empty, "habits.md")).startswith("Nothing to count yet"), out)
    answers = os.path.join(TMP, "answers%d" % COUNT[0])
    write(answers, "y\n" * 10)
    code, out = run(priv, "us_practice.py", b, "--count", "10", "--answer-file", answers)
    write(os.path.join(priv, "held.md"), "# Held\n\n- hb §1.2 id=wipe: deletes\n- other §1.1 id=x: no\n")
    code, out = run(priv, "us_practice.py", "habits", b)
    check(out == ["Words: 0 terms asked with term=, 0 right at least twice (private/practice.json)",
                  "Outside readings: 1 classic; 1 with all their read= questions answered (hb/LIBRARY.md, "
                  "private/practice.json)",
                  "Details found: 1 of 1 look= tasks answered (private/practice.json)",
                  "Repairs: 1 of 1 type=fix questions answered right (private/practice.json)",
                  "Drawings: 1 of 1 type=draw tasks answered (private/practice.json)",
                  "Blocks waiting for your approval: 1 (private/held.md)"], out)
    check(read(os.path.join(priv, "habits.md")).splitlines() == out, "habits.md")

# ---------------------------------------------------------------- leftovers


@test
def cost_is_measured_after_three_writer_chapters():
    b = book(chapters=1)
    priv = private()
    code, out = run(priv, "us_plan.py", "cost", b)
    check(out[0].endswith("tokens (estimate)") and out[1].split()[-1] == "51,300", out)   # 2,700 words x 19
    write(os.path.join(priv, "cost.jsonl"), "".join(json.dumps(r) + "\n" for r in (
        {"role": "writer", "words": 1000, "tokens_in": 9000, "tokens_out": 1000},
        {"role": "writer", "words": 1000, "tokens_in": 20000, "tokens_out": 0},
        {"role": "reviewer", "words": 0, "tokens_in": 1, "tokens_out": 1},
        {"role": "writer", "words": 0, "tokens_in": 5, "tokens_out": 5})))
    check(run(priv, "us_plan.py", "cost", b)[1][0].endswith("(estimate)"), "two writer chapters are not enough")
    with open(os.path.join(priv, "cost.jsonl"), "a") as f:
        f.write(json.dumps({"role": "writer", "words": 500, "tokens_in": 6000, "tokens_out": 1500}) + "\n")
    code, out = run(priv, "us_plan.py", "cost", b)
    check(out[0].endswith("tokens (measured on 3 chapters)") and out[1].split()[-1] == "40,500", out)  # median 15


@test
def sections_written_before_any_chapter_are_offered():
    b = os.path.join(TMP, "parts", "fx")
    shutil.copytree(FIXTURE, b)
    os.remove(os.path.join(b, "chapters", "01-first-steps.md"))
    write(os.path.join(b, "chapters", "02-choices.md"), "# Chapter 2: Choices\n\n" +
          read(os.path.join(FIXTURE, "sections", "2.1.md")) + "\n" + read(os.path.join(FIXTURE, "sections", "2.2.md")))
    priv = private()
    run(priv, "us_resume.py", b)
    note = read(os.path.join(priv, "RESUME.md"))
    check("Nothing is written yet" not in note and
          "- Sections 2.1 and 2.2 of chapter 2 are written; the chapter is not finished." in note and
          "us_practice.py %s --chapter 2`" % b in note and "us_reader.py --serve" in note, note)
    code, out = run(priv, "us_practice.py", b, "--chapter", "2", "--plain")
    check(code == 0 and has(out, "2.1"), out)


@test
def a_bar_in_a_section_title_is_named():
    b = book(chapters=1)
    write(os.path.join(b, "PLAN.md"), read(os.path.join(b, "PLAN.md")).replace("1.1 Lesson 1 |", "1.1 Pipes | and filters |"))
    code, out = run(private(), "us_plan.py", "check", b)
    check(code == 1 and out[:1] == ["error PLAN.md:6: 1.1: a section title cannot contain '|' (it starts the fields); this "
                                "line reads the title as 'Pipes' and then 'and filters': take the '|' out of the title"], out)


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
