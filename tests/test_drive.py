"""The script that writes a chapter, and what its agents hear when they save. A pretend 'claude' does the writing: no test starts a model."""
import hashlib, json, os, stat, sys
import pytest, yaml
import brief, drive, flow, gate, saved, sheet
from book import Book
from test_gate import GOOD, TERMS, hook, lib  # noqa: F401  (lib is a fixture)

FAKE = """#!%s
import json, os, sys
a = sys.argv
here = os.environ["FAKE"]
agent = a[a.index("--agent") + 1]
own = sys.stdin.read()
shared = open(a[a.index("--append-system-prompt-file") + 1]).read() if "--append-system-prompt-file" in a else ""
with open(here + "/calls.jsonl", "a") as f:
    f.write(json.dumps({"agent": agent, "args": a, "own": own, "shared": shared, "env": dict(os.environ), "cwd": os.getcwd()}) + "\\n")
says = json.load(open(here + "/says.json"))
todo = says.pop(0) if says else {}
json.dump(says, open(here + "/says.json", "w"))
for path, text in (todo.get("files") or {}).items():
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    open(path, "w").write(text)
if "raw" in todo:
    sys.exit(todo["raw"])
print(json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": "PASS", "total_cost_usd": 0.5, "num_turns": 3, "usage": {"output_tokens": 10}, **(todo.get("out") or {})}))
"""
EXERCISES = '''# Exercises

::: q predict e1 like=ex1
What does the program show when the first line is `price = 12`?
:::
::: a e1
It shows 12. The name refers to the value 12, and the second line looks the name up and shows the value that it finds, so the screen holds 12 alone.
:::
::: q judge e2 like=ex1
A till shows one fixed greeting, once a day. Would you keep the greeting under a name, or write it where it is shown?
hint: count how often the value is used.
:::
::: a e2
Write it where it is shown. A name pays when a value is used again or changes, and this greeting does neither, so the extra line would only cost the reader time. To check, take the name out: the output stays the same.
:::
::: q build e3 like=ex1
Write `rent.py`, which keeps the rent under the name `rent`.
hint: one line is enough.

```python starter file=rent.py
rent = 0
```
```python check file=check_rent.py
from rent import rent
assert rent == 650, "rent should be 650"
print("All checks pass.")
```
:::
::: a e3
One line keeps the value, and the check reads it back under the same name, so both files must agree on the word `rent` letter for letter.

```python file=rent.py replace
rent = 650
```
:::
'''


@pytest.fixture
def fake(lib, tmp_path, monkeypatch):
    """A book with a planned chapter of one section, and a pretend claude that plays a script."""
    exe = tmp_path / "bin" / "claude"
    exe.parent.mkdir()
    exe.write_text(FAKE % sys.executable)
    exe.chmod(exe.stat().st_mode | stat.S_IXUSR)
    monkeypatch.setenv("PATH", f"{exe.parent}:{os.environ['PATH']}")
    monkeypatch.setenv("FAKE", str(tmp_path))
    monkeypatch.setenv("CLAUDECODE", "1")
    monkeypatch.chdir(lib)
    b = lib / "books/t"
    (b / "research.md").write_text("x " * 700)
    (b / "syllabus.md").write_text("x")
    (b / "chapters/01-a/tree.md").write_text("## 01-value: keep a value\nchanges: nothing\n- the worked example ex1\n")
    (b / "chapters/01-a/chapter.yaml").write_text(yaml.safe_dump({"why": "A till must remember.", "archetypes": [{"name": "show a value", "method": "a name stands in print", "example": "ex1", "exercises": ["e1"]}]}))

    def play(*says):
        (tmp_path / "says.json").write_text(json.dumps(says))
        (tmp_path / "calls.jsonl").write_text("")
        return lambda: [json.loads(l) for l in (tmp_path / "calls.jsonl").read_text().splitlines()]
    return play


def passing(path, text):
    """What an agent leaves behind when the hook has passed its file."""
    store = os.path.join(os.path.dirname(path), ".passed.json")
    old = json.load(open(store)) if os.path.exists(store) else {}
    return {str(path): text, store: json.dumps({**old, os.path.basename(path): hashlib.sha256(text.encode()).hexdigest()[:16]})}


def test_a_step_gets_three_tools_its_briefing_and_no_settings(fake, lib, capsys):
    p = lib / "books/t/chapters/01-a/01-value.md"
    calls = fake({"files": passing(p, GOOD)}, {"out": {"is_error": True, "result": "You've hit your session limit"}})
    assert drive.main(["t", "01-a"]) == 1
    c, second = calls()
    args = " ".join(c["args"])
    assert c["agent"] == "understudy:writer" and "--tools Read,Write,Edit" in args and "--setting-sources  --strict-mcp-config" in args and "--model opus" in args
    assert os.path.samefile(c["args"][c["args"].index("--plugin-dir") + 1], os.path.join(os.path.dirname(__file__), ".."))
    assert c["env"]["FORCE_PROMPT_CACHING_5M"] == "1" and "CLAUDECODE" not in c["env"] and os.path.samefile(c["cwd"], lib)
    assert "WRITE section 1 of 1" in c["own"] and "# COMPOSE" in c["shared"] and "us gate" not in c["shared"] + c["own"]
    assert second["agent"] == "understudy:finisher" and "exercises.md" in second["own"]
    out = capsys.readouterr().out
    assert "01-value" in out and "$0.50" in out and "later" in out and "session limit" in out and "together" in out
    rows = [json.loads(l) for l in open(lib / "books/t/costs.jsonl")]
    assert len(rows) == 1 and rows[0]["step"] == "01-value" and rows[0]["ok"] and rows[0]["dollars"] == 0.5


def test_it_goes_on_where_the_files_stand(fake, lib):
    p = lib / "books/t/chapters/01-a/01-value.md"
    p.write_text(GOOD)
    gate.gate_file(str(p))
    calls = fake({"files": passing(lib / "books/t/chapters/01-a/exercises.md", EXERCISES)}, {"raw": 3})
    drive.main(["t", "01-a"])
    assert [c["agent"] for c in calls()][0] == "understudy:finisher" and not any("writer" in c["agent"] for c in calls())


def test_two_failures_of_one_step_stop_the_run_and_say_why(fake, lib, capsys):
    bad = GOOD.replace("A till must", "A variable must")
    calls = fake({"files": {str(lib / "books/t/chapters/01-a/01-value.md"): bad}}, {"out": {"subtype": "error_max_turns", "is_error": True, "result": ""}}, {})
    assert drive.main(["t", "01-a"]) == 1
    out = capsys.readouterr().out
    assert len(calls()) == 2 and "failed twice" in out and "UNDECLARED" in out
    assert "has not passed. Read it and mend it" in calls()[1]["own"] and "UNDECLARED" in calls()[1]["own"]


def test_the_budget_holds(fake, lib, capsys):
    calls = fake({"files": passing(lib / "books/t/chapters/01-a/01-value.md", GOOD), "out": {"total_cost_usd": 2.0}}, {})
    assert drive.main(["t", "01-a", "--budget", "2"]) == 1
    assert len(calls()) == 1 and calls()[0]["args"][calls()[0]["args"].index("--max-budget-usd") + 1] == "2.00"
    assert "$2.00 of its $2.00" in capsys.readouterr().out


@pytest.mark.parametrize("out, says", [({"is_error": True, "result": "Not logged in · Please run /login"}, "claude auth login"), ({"is_error": True, "result": "Invalid API key"}, "claude auth login")])
def test_not_signed_in(fake, capsys, out, says):
    fake({"out": out})
    assert drive.main(["t"]) == 1 and says in capsys.readouterr().out


def test_claude_is_not_installed(fake, monkeypatch, capsys):
    calls = fake({})
    monkeypatch.setattr(drive.shutil, "which", lambda _: None)
    assert drive.main(["t"]) == 1 and calls() == []
    out = capsys.readouterr().out
    assert "not installed" in out and "us next" in out


def test_a_dry_run_starts_nothing(fake, lib, capsys):
    calls = fake({})
    assert drive.main(["t", "01-a", "--dry"]) == 0
    out = capsys.readouterr().out
    assert calls() == [] and "01-a: 01-value, exercises, lab, review, mending, cheat sheet" in out and "by the writer (opus)" in out


def test_a_finished_book_needs_nothing(fake, monkeypatch, capsys):
    calls = fake({})
    monkeypatch.setattr(flow, "next_step", lambda b: setattr(b, "now", None) or "DONE  every chapter is written.")
    assert drive.main(["t", "--dry"]) == 0 and drive.main(["t"]) == 0 and calls() == [] and "DONE" in capsys.readouterr().out


def test_two_runs_at_once_are_refused(fake, lib):
    import fcntl
    fake({})
    with open(lib / "books/t/costs.jsonl", "a") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        with pytest.raises(drive.B.BookError, match="already running"):
            drive.main(["t"])


def test_what_only_a_person_can_do_is_not_started(fake, lib, capsys):
    calls = fake({})
    meta = yaml.safe_load((lib / "books/t/book.yaml").read_text())
    (lib / "books/t/book.yaml").write_text(yaml.safe_dump({**meta, "approved": False}))
    assert drive.main(["t"]) == 0 and calls() == [] and "STAGE APPROVAL" in capsys.readouterr().out


def test_another_model_for_one_step(fake, lib):
    b = Book(str(lib / "books/t"))
    b.meta["models"] = {"lab": "sonnet"}
    assert [drive.model_of(b, *x) for x in (("finisher", "lab"), ("finisher", "exercises"), ("writer", "01-value"), ("reviewer", "review"))] == ["sonnet", "opus", "opus", "sonnet"]


# ---- the briefings

def test_all_writers_of_a_chapter_share_the_first_part(lib):
    (lib / "books/t/research.md").write_text("x " * 700)
    (lib / "books/t/syllabus.md").write_text("x")
    (lib / "books/t/chapters/01-a/chapter.yaml").write_text("why: a till\n")
    p = lib / "books/t/chapters/01-a/01-value.md"
    one = brief.job(Book(str(lib / "books/t")))
    p.write_text(GOOD)
    gate.gate_file(str(p))
    two = brief.job(Book(str(lib / "books/t")))
    assert one[1] == "01-value" and two[1] == "02-more" and one[2] == two[2] and one[3] != two[3]


def test_us_next_leaves_the_briefing_in_the_file_it_names(fake, lib):
    text = brief.hand_out(Book(str(lib / "books/t")))
    path = text.split("Your briefing is ")[1].split(". Read all")[0]
    assert "'writer' agent" in text and "WRITE section 1 of 1" in open(path).read()


def test_the_mending_briefing_holds_the_passages_and_the_ticks_follow(lib):
    ch = lib / "books/t/chapters/01-a"
    (ch / "01-value.md").write_text(GOOD)
    line = GOOD.splitlines().index("The price is 5. We must show it, so a name and one `print` are enough.") + 1
    (ch / "flaws.md").write_text(f"- [x] 01-value.md:3 LOST old -> fixed\n- [ ] 01-value.md:{line} LOST why is one print enough\n- [ ] 01-value.md PURPOSE no history\n")
    c = Book(str(lib / "books/t")).chapter("01-a")
    text = brief.mending(c.book, c)
    assert f"FLAW 2, line {line}: LOST why is one print enough" in text and "**Check.** The screen shows 5" in text and "Early programmers" not in text and "read the file" in text
    (ch / "mended.txt").write_text('2 fixed in 01-value.md "a name and one `print` are enough": one value needs one print\n')
    assert "1 still open" in saved.check(str(ch / "mended.txt"))
    assert "- [x] 01-value.md:%d LOST why is one print enough -> fixed in 01-value.md \"a name and one `print` are enough\": one value needs one print" % line in (ch / "flaws.md").read_text() and not (ch / "mended.txt").exists()


def test_reports_of_the_chapter_gate_go_to_an_agent_before_the_reviewer(fake, lib):
    ch = lib / "books/t/chapters/01-a"
    for name, text in (("01-value.md", GOOD), ("exercises.md", EXERCISES), ("lab.md", "# Lab\n\nNothing yet.\n")):
        (ch / name).write_text(text)
        c = Book(str(lib / "books/t")).chapter("01-a")
        gate.passed(c, str(ch / name), True)
    j = brief.job(Book(str(lib / "books/t")))
    assert j[:2] == ("finisher", "repair") and "the lab has no '## Run' step" in j[3]


# ---- what an agent hears when it saves

def batch(lib, *paths, agent="understudy:writer"):
    return hook(lib, "PostToolBatch", agent_type=agent, tool_calls=[{"tool_name": "Edit", "tool_input": {"file_path": str(p)}} for p in paths]).get("hookSpecificOutput", {}).get("additionalContext", "")


def test_a_round_of_edits_is_checked_once_with_its_programs(lib):
    p = lib / "books/t/chapters/01-a/01-value.md"
    p.write_text(GOOD.replace("```output\n5\n", "```output\n"))
    said = batch(lib, p, p, p)
    assert said.count("PASS") == 1 and "| 5" in said and "```output\n5\n" in p.read_text()
    assert gate.passed(Book(str(lib / "books/t")).chapter("01-a"), str(p))
    p.write_text(GOOD.replace("A till must", "A variable must"))
    assert "UNDECLARED" in batch(lib, p)


def test_people_keep_the_quick_check_and_agents_do_not_hear_it_twice(lib):
    p = lib / "books/t/chapters/01-a/01-value.md"
    p.write_text(GOOD)
    assert "text checks pass" in str(hook(lib, "PostToolUse", p, tool_name="Edit"))
    assert hook(lib, "PostToolUse", p, tool_name="Edit", agent_type="understudy:writer") == {}
    assert batch(lib, p, agent="") == "" and batch(lib, p, agent="other:writer") == "" and batch(lib, lib / "notes.md") == ""


def test_the_files_of_a_plan_must_fit_together(lib):
    ch = lib / "books/t/chapters/01-a"
    assert "still to write: chapter.yaml" in batch(lib, ch / "tree.md", agent="understudy:planner")
    (ch / "plan.md").write_text("# End\n\n```python\nx = [1]\nprint(len(x))\n```\n")
    (ch / "chapter.yaml").write_text(yaml.safe_dump({"can": ["x"], "why": "w", "summary": "s", "thread": "t", "archetypes": [{"name": "n", "method": "m", "example": "ex9", "exercises": ["e1"]}]}))
    said = batch(lib, ch / "plan.md", ch / "chapter.yaml", ch / "terms.yaml", agent="understudy:planner")
    assert "1 programs" in said and "'ex9' is not in tree.md" in said and "len" in said and "section 2, 02-more, defines no term" in said and said.count("the plan (") == 1
    (ch / "terms.yaml").write_text("a: [b\n")
    assert "not valid YAML" in batch(lib, ch / "terms.yaml", agent="understudy:planner")


def test_lab_files_come_from_a_short_script(lib):
    ch = lib / "books/t/chapters/01-a"
    (ch / "01-value.md").write_text(GOOD)
    (ch / "labfiles.txt").write_text("== lab_start.py from till.py\nrun\n== lab_new.py from lab_start.py\n-price = 5\n+price = 7\n\n+print(price + 1)\nrun\n== ask.py\n+name = input()\n+print('hi', name)\nrun Ada\n")
    said = batch(lib, ch / "labfiles.txt", agent="understudy:finisher")
    assert "PASS labs/01-a" in said and "| 8" in said and "| hi Ada" in said
    assert (lib / "books/t/labs/01-a/lab_new.py").read_text() == "price = 7\n\nprint(price)\nprint(price + 1)\n"
    (ch / "labfiles.txt").write_text("== a.py from nowhere.py\n== b.py from till.py\n-price = 6\n+price = 7\n== ../c.py\n")
    said = batch(lib, ch / "labfiles.txt", agent="understudy:finisher")
    assert "no file 'nowhere.py'" in said and "exactly once" in said and "not a plain file name" in said and not (lib / "books/t/labs/01-a/b.py").exists()


# ---- the drafts

def test_sheet_and_cards_are_drafted_from_the_chapter(fake, lib):
    ch = lib / "books/t/chapters/01-a"
    (ch / "01-value.md").write_text(GOOD)
    c = Book(str(lib / "books/t")).chapter("01-a")
    assert sheet.draft(c)[0] and sheet.is_draft(c)
    text = (ch / "cheatsheet.md").read_text()
    assert "A variable is a name that refers to a value." in text and "Two names in one line" in text and "| show a value | a name stands in print |" in text and "The usual mistake is to put quotes" in text
    cards = yaml.safe_load((ch / "cards.yaml").read_text())
    fronts = " | ".join(x[0] for x in cards)
    assert "What is variable?" in fronts and "Which method fits: show a value?" in fronts and "print" not in fronts and len(cards) == 4
    assert sheet.draft(c) == (False, 0)
    assert "PASS" in batch(lib, ch / "cheatsheet.md", agent="understudy:finisher") and not sheet.is_draft(c) and (ch / "cheatsheet.md").read_text().startswith("# ")


def test_a_chapter_never_gets_more_than_thirty_cards(lib):
    ch = lib / "books/t/chapters/01-a"
    (ch / "01-value.md").write_text(GOOD)
    (ch / "chapter.yaml").write_text(yaml.safe_dump({"archetypes": [{"name": f"kind {i}", "method": "m"} for i in range(50)]}))
    c = Book(str(lib / "books/t")).chapter("01-a")
    assert len(sheet.cards(c)) == 30 and sheet.draft(c)[1] == 30 and sheet.draft(c)[1] == 0


def test_every_agent_that_writes_is_known_to_the_hooks():
    import re as r
    import sys
    sys.path.insert(0, os.path.join(drive.ROOT, "hooks"))
    import hook
    for name in os.listdir(os.path.join(drive.ROOT, "agents")):
        text = open(os.path.join(drive.ROOT, "agents", name)).read()
        if r.search(r"^tools:.*Write", text, r.M) and "saving a file runs its programs" in text:
            assert hook.OURS.search("understudy:" + name[:-3]), f"{name} hears nothing after it saves"
