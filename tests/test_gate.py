"""A good section passes. Each version broken in one way is stopped, for that reason."""
import json, os, subprocess, sys
import pytest, yaml
import flow, gate
from book import Book

BOOK = {"title": "T", "approved": True, "chapters": [{"id": "01-a", "title": "A", "needs": []}, {"id": "02-b", "title": "B", "needs": ["01-a"]}]}
TERMS = {
    "variable": {"name": "variable", "words": ["variables"], "kind": "key", "at": 1, "code": ["="], "figure": True},
    "show": {"name": "`print`", "words": ["print"], "kind": "support", "code": ["print"]},
    "symw": {"name": "$w$", "words": [], "kind": "support", "tex": ["w"]},
}
GOOD = '''# Keeping a value

::: problem
A till must remember a price until the customer pays.
:::

::: words
`print` | shows a value on the screen
$w$ | the weight in kilograms
:::

::: define variable
A variable is a name that refers to a value.

The name lets later lines use the value.
:::

```diagram array for=variable
alt: The name price refers to the value 5.
price: 5
```

This line keeps the price.

```python file=till.py
price = 5
```

::: example ex1 Show a price
The price is 5. We must show it, so a name and one `print` are enough.

**Step 1. Keep the price.** We need the name because the next line uses it.

**Step 2. Show it.** We write the name without quotes so that Python shows its value.

```python file=till.py
print(price)
```
```output
5
```

**Check.** The screen shows 5, the price we kept. The usual mistake is to put quotes round the name.
:::

::: inside Why names
Python keeps the value once and lets the name point to it, because copying large values would be slow.
:::

::: why Before there were names
Early programmers wrote down the place of a value as a number and had to change every line when the value moved. A name replaced that number, so the machine keeps the places and the person keeps the meaning. Every language in use today works in this way, from tills to weather reports. A name is the wrong choice for a value that is shown once and never used again.

The idea is old. People who kept accounts on paper gave each column a heading and wrote the numbers below it, so that a clerk who came later could find the rent or the wages at once. A program does the same with its values, and for the same reason: the person who reads it next was not there when it was written.

At work you meet names in every file. A shop keeps its prices under them, a bank keeps its rates, and a phone keeps the time of the next alarm. Good names save hours, because most of the work on a program is reading it again. Where speed counts more than reading, as in the small chips inside a lift or a washing machine, people sometimes still write to a numbered place by hand.
:::

::: craft Two names in one line
Python can give two names their values in one line: `price, count = 5, 2`. The values are matched from left to right. Use it for things that belong together, such as the two sides of a page, or to change two values over in one move. Leave it when the values have nothing to do with each other, because two short lines are easier to read.
:::

::: real On your own machine
1. Save the two lines as `till.py`.
2. Open the folder.
3. Run the file.

You should see 5. If you see an error, check the spelling of the name.
:::

::: keep
A name keeps a value for later lines.
:::

::: q predict q1 like=ex1
What does `print(price)` show when the price is 7?
:::
::: a q1
It shows 7. The name refers to the value 7, and without quotes Python looks up the name and shows the value it finds there, not the letters.
:::
::: q fix q2 like=ex1
The line `print("price")` shows a word and not the number. Repair it.
:::
::: a q2
Remove the quotes. With quotes Python shows the letters themselves. Without them it looks up the name and shows its value, which is what the till needs here.
:::
::: q change q3 like=ex1
Change the program so that it shows 9.
:::
::: a q3
Write `price = 9` on the first line. The second line stays as it is, because it uses the name, and the name now refers to the new value instead.
:::
::: q build q4 like=ex1
Write a program that keeps your age and shows it.
:::
::: a q4
Keep the age under a name on the first line, then show the name on the second. The order matters, because Python reads from top to bottom and needs the name first.
:::
'''


@pytest.fixture
def lib(tmp_path):
    ch = tmp_path / "books" / "t" / "chapters" / "01-a"
    ch.mkdir(parents=True)
    (tmp_path / "books/t/book.yaml").write_text(yaml.safe_dump(BOOK))
    (ch / "terms.yaml").write_text(yaml.safe_dump(TERMS))
    (ch / "tree.md").write_text("## 01-value: keep a value\nchanges: nothing\n## 02-more: more\nchanges: value\n")
    return tmp_path


def check(lib, text, name="01-value.md", run=False):
    p = lib / "books/t/chapters/01-a" / name
    p.write_text(text)
    b = Book(str(lib / "books/t"))
    return gate.check_section(b, b.chapter("01-a"), str(p), run=run)


def codes(errors):
    return {c for _, c, _ in errors}


def test_good_section_passes(lib):
    assert check(lib, GOOD, run=True) == []


LONG = "The price is kept by the till and then it is shown to the person who waits in the line and who would like to pay for the thing that they chose from the shelf near the door today."
BREAKS = {
    "term before its definition": (("A till must", "A variable must"), "UNDECLARED", "variable"),
    "technical word nobody listed": (("copying large values", "copying a large array"), "UNDECLARED", "array"),
    "abbreviation nobody listed": (("copying large values", "copying over TCP"), "UNDECLARED", "TCP"),
    "code symbol nobody explained": (("price = 5", "price = 5 % 7"), "UNDECLARED", "%"),
    "maths symbol nobody explained": (("because copying", "with $\\eta$, because copying"), "UNDECLARED", "eta"),
    "no definition block": (("::: define variable", "::: note"), "MISSING", "define"),
    "no figure where one is needed": ((" for=variable", ""), "WEAK", "figure"),
    "no inside": (("::: inside Why names", "::: note"), "SHALLOW", None),
    "no purpose": (("::: why Before there were names", "::: note"), "MISSING", "why"),
    "a why that forgets what came before": (("Early programmers wrote down the place of a value as a number and had to change every line when the value moved. A name replaced that number, so", "Programmers like names for a great many reasons and use them in every program that they write, on every day of the week, and"), "SHALLOW", "did before"),
    "a craft that never says when to leave it": (("Leave it when the values have nothing to do with each other, because two short lines are easier to read.", "It is short and it is quick, and everybody reads it at once, from the left to the right."), "SHALLOW", "when to leave"),
    "no real work": (("::: real On your own machine", "::: note"), "MISSING", "real"),
    "real work with nothing to do": (("1. Save the two lines as `till.py`.\n2. Open the folder.\n3. Run the file.\n", "Think about it.\n"), "IMPRACTICAL", "nothing to do"),
    "real work with no expected result": (("You should see 5. If you see an error", "If you see an error"), "IMPRACTICAL", "should see"),
    "real work with no fault finding": (("If you see an error, check the spelling of the name.", ""), "IMPRACTICAL", "different"),
    "eleven new lines at once": (("price = 5\n", "".join(f"price{i} = {i}\n" for i in range(11))), "RUSHED", "11 new lines"),
    "two steps with no reason": (("We need the name because the next line uses it.", "Done."), "LOST", "why"),
    "example without steps": (("**Step 1. Keep the price.**", "First,"), "RUSHED", "Step"),
    "example without a check": (("**Check.** The screen shows 5, the price we kept.", ""), "LOST", "check"),
    "section without the usual mistake": (("The usual mistake is to put quotes round the name.", ""), "LOST", "mistake"),
    "long sentence": (("This line keeps the price.", LONG), "RUSHED", "sentence"),
    "filler in place of a step": (("This line keeps", "This line simply keeps"), "LOST", "simply"),
    "hype": (("This line keeps", "Like magic, this line keeps"), "VOICE", "magic"),
    "question kind missing": (("::: q build q4", "::: q change q4"), "MISSING", "build"),
    "question without an answer": (("::: a q4\n", "::: note\n"), "MISSING", "q4"),
    "answer too short": (("Remove the quotes. With quotes Python shows the letters themselves. Without them it looks up the name and shows its value, which is what the till needs here.", "Remove them."), "LOST", "too short"),
    "question on an untaught method": (("::: q change q3 like=ex1", "::: q change q3 like=ex9"), "UNSEEN", "ex9"),
    "figure with no text for blind readers": (("alt: The name price refers to the value 5.\n", ""), "FIGURE", "alt"),
    "block left open": (("::: inside Why names", "::: inside Why names\n::: note"), "FORMAT", "still open"),
}


@pytest.mark.parametrize("name", BREAKS)
def test_broken_section_is_stopped(lib, name):
    (old, new), code, words = BREAKS[name]
    assert old in GOOD
    errors = check(lib, GOOD.replace(old, new, 1))
    assert any(c == code and (not words or words in m) for _, c, m in errors), errors


def test_wrong_output_and_crash_are_stopped(lib):
    assert "CODE" in codes(check(lib, GOOD.replace("```output\n5\n", "```output\n6\n"), run=True))
    assert "CODE" in codes(check(lib, GOOD.replace("print(price)\n```\n", "print(prize)\n```\n"), run=True))


def test_two_moves_in_a_derivation(lib):
    d = "\n```derive\nw = 1 || Start. ||\nw = 2 = 3 || Two moves. || Because.\n```\n"
    assert any("two equals" in m for _, _, m in check(lib, GOOD + d))


def test_full_program_holds_nothing_new(lib):
    ok = GOOD + "\nThe whole program, every line of which you have now met one at a time, is this one.\n\n```python file=all.py full\nprice = 5\nprint(price)\n```\n```output\n5\n```\n"
    assert check(lib, ok, run=True) == []
    assert any("not seen" in m for _, _, m in check(lib, ok.replace("file=all.py full\n", "file=all.py full\nprint(1)\n")))


def test_reminder_for_an_earlier_chapter(lib):
    check(lib, GOOD)
    ch = lib / "books/t/chapters/02-b"
    ch.mkdir()
    (ch / "terms.yaml").write_text("constant: {name: constant, kind: support, at: 1, needs: [variable]}\n")
    p = ch / "01-x.md"
    b = lambda: Book(str(lib / "books/t"))
    p.write_text("# X\n\nA variable is used here.\n")
    assert "builds on" not in str(gate.check_section(b(), b().chapter("02-b"), str(p), run=False))
    p.write_text("# X\n\nA variable is used here. A **constant** is a variable that stays as it is.\n")
    assert any("remind variable" in m for _, _, m in gate.check_section(b(), b().chapter("02-b"), str(p), run=False))
    p.write_text("# X\n\n::: remind variable\nA variable is a name for a value.\n:::\n\nA variable is used here. A **constant** is a variable that stays as it is.\n")
    assert not any("remind variable" in m for _, _, m in gate.check_section(b(), b().chapter("02-b"), str(p), run=False))
    p.write_text("# X\n\n" + "::: remind variable\nA variable is a name for a value.\n:::\n\n" * 3)
    assert any("more than two" in m for _, _, m in gate.check_section(b(), b().chapter("02-b"), str(p), run=False))


def test_a_pass_ends_when_the_file_changes(lib):
    p = lib / "books/t/chapters/01-a/01-value.md"
    p.write_text(GOOD)
    assert gate.gate_file(str(p)) == []
    ch = Book(str(lib / "books/t")).chapter("01-a")
    assert gate.passed(ch, str(p))
    p.write_text(GOOD + "\nMore.\n")
    assert not gate.passed(ch, str(p))


# ---- the order of work, and the hooks that keep it

def hook(lib, event, path="", **more):
    data = {"hook_event_name": event, "session_id": "s1", "cwd": str(lib), "tool_input": {"file_path": str(path)}, **more}
    root = os.path.join(os.path.dirname(__file__), "..")
    r = subprocess.run(["sh", os.path.join(root, "hooks/run.sh")], input=json.dumps(data), text=True, capture_output=True, env={**os.environ, "CLAUDE_PROJECT_DIR": str(lib)})
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout) if r.stdout.strip() else {}


def test_hooks_ignore_other_work(lib):
    assert hook(lib, "PreToolUse", lib / "notes.md") == {}
    assert hook(lib, "Stop", last_assistant_message="Done.") == {}


def test_second_section_waits_for_the_first(lib):
    d = lib / "books/t/chapters/01-a"
    out = hook(lib, "PreToolUse", d / "02-more.md")
    assert out["hookSpecificOutput"]["permissionDecision"] == "deny" and "01-value" in str(out)
    (d / "01-value.md").write_text(GOOD)
    gate.gate_file(str(d / "01-value.md"))
    assert hook(lib, "PreToolUse", d / "02-more.md") == {}
    assert "plans no section" in str(hook(lib, "PreToolUse", d / "07-other.md"))
    assert "Only the gate" in str(hook(lib, "PreToolUse", d / ".passed.json"))


def test_no_chapter_before_approval(lib):
    (lib / "books/t/book.yaml").write_text(yaml.safe_dump({**BOOK, "approved": False}))
    assert "approved" in str(hook(lib, "PreToolUse", lib / "books/t/chapters/01-a/01-value.md"))


def test_faults_reach_the_writer_at_once(lib):
    p = lib / "books/t/chapters/01-a/01-value.md"
    p.write_text(GOOD.replace("A till must", "A variable must"))
    out = hook(lib, "PostToolUse", p)
    assert out["decision"] == "block" and "UNDECLARED" in out["reason"]


def test_stopping_halfway_is_questioned_once(lib):
    p = lib / "books/t/chapters/01-a/01-value.md"
    p.write_text(GOOD)
    hook(lib, "PostToolUse", p)
    (lib / "books/t/research.md").write_text("x")
    (lib / "books/t/syllabus.md").write_text("x")
    assert hook(lib, "Stop", last_assistant_message="Which one do you want?") == {}
    assert hook(lib, "Stop", last_assistant_message="Section done.", agent_type="understudy:writer") == {}
    assert hook(lib, "Stop", last_assistant_message="I stop here.")["decision"] == "block"
    assert hook(lib, "Stop", last_assistant_message="I stop here.") == {}


TEACHERS = """
## Teachers

Looked among the skills here, in the table of teachers.md and in the official registry.

| Teacher | Licence, link | Habit | Mistake it prevents | Chapter | How the reader proves it |
|---|---|---|---|---|---|
""" + "".join(f"| {t} | MIT, example.org | habit {i} | mistake {i} | 01-a | run both ways |\n" for i, t in enumerate(["skill ponytail"] * 4 + ["MCP docs server"] * 2))


@pytest.mark.parametrize("change, says", [
    (lambda t: "", "no '## Teachers' part"),
    (lambda t: t.replace("| skill ponytail | MIT, example.org | habit 0", "| nobody | MIT | habit 0"), "too few"),
    (lambda t: t.replace("| mistake 1 |", "| |"), "six filled columns"),
    (lambda t: t.replace("| skill ponytail", "| guide PEP 8"), "no skill"),
    (lambda t: t.replace("| MCP docs server", "| skill other"), "no MCP server"),
    (lambda t: t.replace("Looked among", "Found among"), "where you looked"),
    (lambda t: t, ""),
])
def test_research_names_its_teachers(tmp_path, change, says):
    d = tmp_path / "books/b"
    d.mkdir(parents=True)
    (d / "book.yaml").write_text("title: B\nchapters: []\n")
    (d / "research.md").write_text("word " * 700 + "\n" + change(TEACHERS))
    got = flow.teachers(Book(str(d)))
    assert says in got and bool(says) == bool(got)
    assert ("STAGE RESEARCH" if says else "STAGE SYLLABUS") in flow.next_step(Book(str(d)))


def test_the_hook_refuses_a_syllabus_without_teachers(lib):
    (lib / "books/t/research.md").write_text("word " * 700)
    assert "No syllabus yet" in str(hook(lib, "PreToolUse", lib / "books/t/syllabus.md"))
    (lib / "books/t/research.md").write_text("word " * 700 + TEACHERS)
    assert hook(lib, "PreToolUse", lib / "books/t/syllabus.md") == {}


def test_order_of_stages(tmp_path):
    os.makedirs(tmp_path / "books")
    here = os.getcwd()
    os.chdir(tmp_path)
    try:
        assert "STAGE RESEARCH" in flow.new("b", "A book: with a colon")
        d = tmp_path / "books/b"
        (d / "research.md").write_text("x")
        assert "too few" in flow.next_step(Book(str(d)))
        (d / "research.md").write_text("word " * 700)
        assert "find the teachers" in flow.next_step(Book(str(d)))
        (d / "research.md").write_text("word " * 700 + TEACHERS)
        assert "find the tasks of the job" in flow.next_step(Book(str(d)))
        (d / "research.md").write_text("word " * 700 + TEACHERS + "\n## Job\n\nLooked in two places.\n\n" + "".join(f"| J{i} | do {i} | CCNA | word | run |\n" for i in range(1, 16)))
        assert "find what confuses beginners" in flow.next_step(Book(str(d)))
        with open(d / "research.md", "a") as f:
            f.write("\n## Hard spots\n\nLost in merging: none.\n\n" + "".join(f"| H{i} | t{i} | b{i} | p{i} | {'deep' if i < 5 else 'brief'} | no | w{i} | s |\n" for i in range(1, 21)))
        assert "STAGE SYLLABUS" in flow.next_step(Book(str(d)))
        meta = yaml.safe_load((d / "book.yaml").read_text())
        jobs, hard = [f"J{i}" for i in range(1, 16)], [f"H{i}" for i in range(1, 21)]
        meta["chapters"] = [{"id": "01-a", "title": "A", "job": jobs, "hard": hard[:2]}, {"id": "02-b", "title": "B", "hard": hard[2:]}]
        (d / "book.yaml").write_text(yaml.safe_dump(meta))
        (d / "syllabus.md").write_text("x")
        assert "STAGE APPROVAL" in flow.next_step(Book(str(d)))
        meta["approved"] = True  # the planner is named next
        (d / "book.yaml").write_text(yaml.safe_dump(meta))
        assert "STAGE STRUCTURE" in flow.next_step(Book(str(d))) and "'planner' agent" in flow.next_step(Book(str(d)))
        import brief
        assert "PLAN chapter 01-a" in brief.plan(Book(str(d)))
    finally:
        os.chdir(here)


def test_the_steps_after_the_sections_go_to_an_agent_with_its_own_briefing(lib):
    import brief
    ch = lib / "books/t/chapters/01-a"
    (ch / "tree.md").write_text("## 01-value: keep a value\nchanges: nothing\n")
    (ch / "chapter.yaml").write_text("why: a till\narchetypes: []\n")
    (ch / "01-value.md").write_text(GOOD)
    (lib / "books/t/research.md").write_text("x " * 700)
    (lib / "books/t/syllabus.md").write_text("x")
    gate.gate_file(str(ch / "01-value.md"))
    b = Book(str(lib / "books/t"))
    assert "'finisher' agent" in flow.next_step(b) and "exercises.md" in flow.next_step(b)
    text = brief.whole(b)
    assert "STEP PRACTICE" in text and "[define variable]" in text and "[asked: predict q1" in text and "till.py" in text


def test_a_program_goes_on_growing_in_the_next_section(lib):
    ch = lib / "books/t/chapters/01-a"
    (ch / "01-value.md").write_text("```python file=grow.py\nimport math\nA = 2\n```\n")
    p = ch / "02-more.md"
    c = Book(str(lib / "books/t")).chapter("01-a")
    run = lambda: gate.runner.run_doc(str(p), write=True, library=gate.earlier_files(c, str(p)), going=gate.going(c, str(p)))
    p.write_text("```python file=grow.py\nprint(math.floor(2.5) + A)\n```\n```output\n```\n")
    assert run() == ([], 1) and gate.parse(str(p)).fences[1].body == "4\n"
    p.write_text("```python file=grow.py replace\nprint(A)\n```\n```output\n```\n")
    assert "NameError" in run()[0][0][1]


def test_a_chapter_can_use_the_files_of_the_chapters_it_needs(lib):
    first = lib / "books/t/chapters/01-a/01-value.md"
    first.write_text("```python file=prices.py\ndef vat(x):\n    return x * 2\n```\n```text file=bank.csv\n3\n4\n```\n")
    lab = lib / "books/t/labs/01-a"
    lab.mkdir(parents=True)
    (lab / "tracker.py").write_text("from prices import vat\n")
    b = Book(str(lib / "books/t"))
    c = b.chapter("02-b")
    assert set(gate.from_before(c)) == {"prices.py", "bank.csv", "tracker.py"} and gate.from_before(b.chapter("01-a")) == {}
    p = lib / "books/t/chapters/02-b/01-next.md"
    p.parent.mkdir()
    p.write_text("```python\nfrom tracker import vat\nprint(vat(len(open('bank.csv').readlines())))\n```\n```output\n```\n")
    assert gate.runner.run_doc(str(p), write=True, library=gate.earlier_files(c, str(p))) == ([], 1)
    d = gate.parse(str(p))
    assert d.fences[1].body == "4\n" and set(gate.borrowed(d, c)) == {"prices.py", "bank.csv", "tracker.py"}


def test_lab_files_are_run(tmp_path):
    (tmp_path / "start.py").write_text("print(1)")
    (tmp_path / "step3_broken.py").write_text("print(nothing)")
    (tmp_path / "ask.py").write_text("x = input('? ')\nprint(x)\n")
    assert gate.lab_files(str(tmp_path)) == []
    (tmp_path / "probe.py").write_text("print(nothing)")
    assert any("probe.py fails" in m for m in gate.lab_files(str(tmp_path)))


def test_a_later_section_imports_an_earlier_program(lib):
    check(lib, GOOD)
    more = "# More\n\n```python\nfrom till import price\nprint(price + 1)\n```\n```output\n5\n6\n```\n"
    errors = check(lib, more, "02-more.md", run=True)
    assert "CODE" not in codes(errors) and any("buries the new output" in m for _, _, m in errors)
    check(lib, GOOD.replace("```python file=till.py\nprint(price)", "```python file=till.py\nshown = price").replace("```output\n5\n```\n", "", 1))
    assert not any("buries" in m or "'till'" in m for _, _, m in check(lib, more, "02-more.md"))


def test_small_edits_get_a_count_and_not_the_list(lib):
    p = lib / "books/t/chapters/01-a/01-value.md"
    p.write_text(GOOD.replace("A till must", "A variable must"))
    out = hook(lib, "PostToolUse", p, tool_name="Edit")
    assert "1 left" in str(out) and "UNDECLARED" not in str(out)


def test_a_small_term_may_be_explained_in_its_sentence(lib):
    terms = {**TERMS, "tail": {"name": "queue", "words": [], "kind": "support"}}
    (lib / "books/t/chapters/01-a/terms.yaml").write_text(yaml.safe_dump(terms))
    good = GOOD.replace("This line keeps the price.", "A **queue** is a line of people who wait. This line keeps the price for the queue.")
    assert check(lib, good) == []
    assert "UNDECLARED" in codes(check(lib, GOOD.replace("This line keeps", "The queue waits. A **queue** is a line of people. This line keeps").replace("A till must", "A queue at the till must")))


def test_boxes_need_their_own_title(lib):
    assert any("title" in m for _, _, m in check(lib, GOOD.replace("::: inside Why names", "::: inside")))


def test_the_brief_holds_what_the_writer_needs(lib):
    import brief
    (lib / "books/t/research.md").write_text("x " * 700)
    (lib / "books/t/syllabus.md").write_text("x")
    (lib / "books/t/chapters/01-a/chapter.yaml").write_text("why: a till\n")
    p = lib / "books/t/chapters/01-a/01-value.md"
    text = brief.whole(Book(str(lib / "books/t")))
    assert "WRITE section 1 of 2" in text and "variable" in text and "nothing. Every technical word is new" in text
    p.write_text(GOOD)
    gate.gate_file(str(p))
    text = brief.whole(Book(str(lib / "books/t")))
    assert "WRITE section 2 of 2" in text and "till.py: price = 5" in text and len(text.split()) < 3000  # this section has a live graph, so its format is included
    tree = lib / "books/t/chapters/01-a/tree.md"
    tree.write_text(tree.read_text().replace("changes: value", "changes: nothing"))
    assert len(brief.whole(Book(str(lib / "books/t"))).split()) < 2650


def test_score_reports_facts_and_marks(lib):
    import score
    check(lib, GOOD)
    c = Book(str(lib / "books/t")).chapter("01-a")
    b = Book(str(lib / "books/t"))
    text = score.as_text(c)
    assert ":::" not in text and "```" not in text and "[Figure: The name price refers to the value 5.]" in text and "Definition: variable" in text
    out = score.report(b, c)
    assert "3 of 3" in out and "2 of 2" in out and "none yet" in out
    os.makedirs(c.path("score"))
    for r, v in (("newcomer", 9), ("developer", 8), ("expert", 6), ("teacher", 9)):
        open(c.path(f"score/{r}.yaml"), "w").write("\n".join(f"{m}: {v}" for m in score.MARKS))
    out = score.report(b, c)
    assert "RATING 8.0" in out and "Not ready" in out and "a mark under 7" in out


def test_a_machine_without_the_libraries_is_told_what_to_do(tmp_path):
    root = os.path.join(os.path.dirname(__file__), "..")
    r = subprocess.run([sys.executable, "-S", "-I", os.path.join(root, "engines/us.py"), "next"], capture_output=True, text=True, cwd=tmp_path)
    assert r.returncode and "setup" in r.stderr and "Traceback" not in r.stderr
    r = subprocess.run([sys.executable, "-S", "-I", os.path.join(root, "engines/us.py"), "hook"], input="{}", capture_output=True, text=True, cwd=tmp_path)
    assert r.returncode == 0 and not r.stderr


def test_a_new_term_does_not_reopen_finished_sections(lib):
    p = lib / "books/t/chapters/01-a/01-value.md"
    p.write_text(GOOD)
    assert gate.gate_file(str(p)) == []
    with open(lib / "books/t/chapters/01-a/terms.yaml", "a") as f:
        f.write("later: {name: later thing, kind: support, at: 2}\n")
    assert gate.passed(Book(str(lib / "books/t")).chapter("01-a"), str(p))


def test_derivations_are_written_as_maths(lib):
    d = "\n```derive\nw = 2 * 3 || Start. ||\nw = \\text{slope} \\times 6 || Multiply. || Because.\n```\n"
    found = [n for n, _, m in check(lib, GOOD + d) if "TeX" in m]
    assert len(found) == 1


def test_new_forms_of_command_come_a_few_at_a_time(lib):
    block = lambda *c: "\nThese commands build one part of the network that we need next, in order.\n\n```bash norun=\"x\"\n" + "\n".join(c) + "\n```\n"
    same = [f"ip -n sw link set p{i} up" for i in range(8)]
    many = ["ip netns add a", "ip link add eth0 netns a type veth peer name b1 netns b", "ip -n a addr add 10.0.0.1/24 dev eth0", "ip -n a link set eth0 up", "ping -c 1 10.0.0.2"]
    assert not any("forms" in m for _, _, m in check(lib, GOOD + block(*same)))
    assert any("5 new forms" in m for _, _, m in check(lib, GOOD + block(*many)))


def test_output_names_no_file_the_reader_lacks(lib):
    errors = check(lib, GOOD + "\nHere is a program that stops with an error, so that you can see how one looks.\n\n```python expect=error\nprint(price2)\n```\n```output\n```\n", run=True)
    assert any("main.py" in m for _, _, m in errors)


def test_work_is_not_done_twice(lib):
    tool = GOOD.replace("```python file=till.py\nprice = 5\n", "```python file=till.py\nprice = 5\ndef total(a):\n    return a\n")
    check(lib, tool)
    again = "# More\n\nHere the function is written once more, in another file, for no good reason at all.\n\n```python file=other.py\ndef total(a):\n    return a + 1\n```\n"
    assert not any("differently" in m for _, _, m in check(lib, again.replace("a + 1", "a"), "02-more.md"))
    assert not any("differently" in m for _, _, m in check(lib, again.replace("file=other.py", "file=other.py again=\"adds one\""), "02-more.md"))
    assert any("written differently in till.py" in m for _, _, m in check(lib, again, "02-more.md"))
    run = "\n::: real Run it\nSave this program.\n\n```bash norun=\"x\"\npython3 lost.py\n```\nYou should see 5. If it differs, look again.\n:::\n"
    assert any("runs lost.py" in m for _, _, m in check(lib, GOOD + run))
    assert not any("runs lost.py" in m for _, _, m in check(lib, GOOD + run.replace("Save this program.", "Save this program as `lost.py`.")))


def test_exercises_ask_something_new(lib):
    check(lib, GOOD)
    q = "# Exercises\n\n::: q change e1 like=ex1\nChange this program so that it shows 9 now.\n:::\n::: a e1\nx\n:::\n"
    assert any("asks again" in m for _, _, m in check(lib, q, "exercises.md"))
    assert not any("asks again" in m for _, _, m in check(lib, q.replace("Change this program so that it shows 9 now.", "Two tills must agree on one price. Say where the name should live and why."), "exercises.md"))


def test_the_reader_is_not_sent_to_our_machine(lib):
    errors = check(lib, GOOD.replace("This line keeps the price.", "This line keeps the price. Copy `books/t/labs/01-a/start.py`, the block with `file=till.py`."))
    assert any("your machine" in m for _, _, m in errors) and any("'file='" in m for _, _, m in errors)


RECALL = "::: recall\nWhat does `print` do with a name?\nanswer: It shows the value that the name refers to.\n:::\n\n"


def test_every_section_is_made_to_the_standard(lib):
    says = lambda text, name="01-value.md": " | ".join(m for _, _, m in check(lib, text, name))
    keep = "::: keep\nA name keeps a value for later lines.\n:::\n"
    assert "::: keep" in says(GOOD.replace(keep, ""))
    assert "At most 35" in says(GOOD.replace("A name keeps a value for later lines.", "word " * 40))
    second = says(GOOD, "02-more.md")
    assert "::: recall" in second and "'value' changes here" in second
    more = says(GOOD.replace("::: words", RECALL + "```try\ntitle: Pay\ninputs: {a: 2}\nsteps: [{name: b, is: a + 1, say: One more.}]\n```\n\n::: words", 1), "02-more.md")
    assert "recall" not in more and "changes here" not in more


ASK = """# Exercises

::: q build b1 like=ex1
Write a function that gives back twice its number.

```python starter file=twice.py
def twice(n):
    return 0
```
```python check file=check_twice.py
from twice import twice
assert twice(4) == 8, "4 should give 8"
print("All checks pass.")
```
hint: Multiply.
:::
::: a b1
```python file=twice.py replace
def twice(n):
    return n * 2
```
The number is multiplied by 2 and handed back. It works for every number, because the sign and the size do not matter to a multiplication at all.
:::
::: q judge j1 like=ex1
Which name is better for a price, `p` or `price`?
hint: Think of the reader in a month.
:::
::: a j1
`price`, because the next reader sees at once what it holds. A short name saves four letters once and costs a moment of thought every time that somebody reads the line.
:::
"""


def test_a_check_must_fail_on_the_starter_and_pass_on_the_answer(tmp_path):
    import runner
    f = tmp_path / "exercises.md"
    say = lambda t: (f.write_text(t), " | ".join(m for _, m in runner.run_doc(str(f))[0]))[1]
    assert say(ASK) == ""
    assert "already passes on the starter" in say(ASK.replace("return 0", "return n + n"))
    assert "fails on our own answer" in say(ASK.replace("n * 2", "n * 3"))
    assert "needs both" in say(ASK.replace("python check", "python")) or "needs both" in say(ASK.replace("python starter", "python"))


def test_exercises_reach_the_level_of_judging(lib):
    says = lambda t: " | ".join(m for _, _, m in check(lib, t, "exercises.md"))
    assert "judge" not in says(ASK) and "hint" not in says(ASK)
    assert "no '::: q judge'" in says(ASK.replace("q judge", "q solve")) and "has no 'hint" in says(ASK.replace("hint: Multiply.\n", ""))


def test_code_beside_plain_words():
    import build
    from book import parse
    d = parse("x.md", "```python beside file=a.py\na = 1\nb = 2\nprint(a)\n---\n1-2: Two names.\n3: Shows the first.\n```\n")
    assert d.fences[0].body.strip().endswith("print(a)") and d.fences[0].notes == [(1, 2, "Two names."), (3, 3, "Shows the first.")]
    h = build.doc_html(d)
    assert h.count('class="row"') == 2 and "Two names." in h and "---" not in h


def test_the_brief_leaves_out_formats_the_plan_does_not_name():
    import brief
    plain, live = brief.formats("a figure of the parts"), brief.formats("changes: value, movement")
    assert "Marks: points" not in plain and "Marks: points" in live and "scene csma" in live and len(plain) < len(live) / 2


def test_audit_names_what_is_missing(lib):
    import audit
    check(lib, GOOD.replace("::: keep\nA name keeps a value for later lines.\n:::\n", ""))
    t = audit.audit([Book(str(lib / "books/t"))])
    assert "0/1" in t and "01-value.md: 1 MISSING" in t


def test_everyday_words_are_not_taken_for_terms(lib):
    assert check(lib, GOOD.replace("because copying", "because Python tries to save work, and copying")) == []


def test_a_trace_sees_earlier_files_and_may_not_end_in_an_unexplained_error(lib):
    use = "```trace\nfrom till import price\nprint(price)\n---\n1: The name comes from the file saved above.\n```\n\n::: inside Why names"
    says = lambda t: " | ".join(m for _, _, m in check(lib, t))
    assert "stops with" not in says(GOOD.replace("::: inside Why names", use))
    lost = says(GOOD.replace("::: inside Why names", use.replace("from till", "from tall")))
    assert "No module named 'tall'" in lost and "Mend it" in lost
    assert "Mend it" not in says(GOOD.replace("::: inside Why names", use.replace("from till", "from tall").replace("above.\n", "above.\nend: The name is misspelt, so Python cannot find the file.\n")))


def test_the_script_mends_what_a_script_can_mend(lib):
    p = lib / "books/t/chapters/01-a/01-value.md"
    p.write_text(GOOD.replace("::: q predict q1 like=ex1", "::: q predict q1").replace("::: q fix q2 like=ex1", "::: q fix q2 like=wrong").replace("```output\n5\n```\n", "", 1))
    assert gate.gate_file(str(p), write=True) == []
    text = p.read_text()
    assert "::: q predict q1 like=ex1" in text and "q2 like=ex1" in text and "```output\n5\n```" in text
    assert "    | 5" in gate.printed(True)


def test_a_failing_file_is_left_as_its_writer_knows_it(lib):
    p = lib / "books/t/chapters/01-a/01-value.md"
    bad = GOOD.replace("A till must", "A variable must").replace("```output\n5\n", "```output\n")
    p.write_text(bad)
    when = os.stat(p).st_mtime_ns
    assert gate.gate_file(str(p), write=True) and p.read_text() == bad and os.stat(p).st_mtime_ns == when
    assert "    | 5" in gate.printed(False)


def test_a_full_program_may_show_lines_of_an_earlier_section(lib):
    (lib / "books/t/chapters/01-a/01-value.md").write_text(GOOD)
    errors = check(lib, "# B\n\nThe whole program of section 1 once more, before we change it.\n\n```python file=till.py full\nprice = 5\nprint(price)\n```\n```output\n5\n```\n", name="02-more.md")
    assert not any("has not seen" in m for _, _, m in errors)


def test_each_writer_gets_its_own_part_of_a_long_plan():
    import brief
    text = "# Plan\nstart\n" + "".join(f"## 0{i}-part{i}\n" + f"line{i} " * 600 + "\n" for i in range(1, 6)) + "## The finished program\nEND\n"
    common, own = brief.split_plan(text, [f"0{i}-part{i}" for i in range(1, 6)])
    assert "line4" in own["04-part4"] and "line2" not in own["04-part4"] and "END" in common and "start" in common and "line4" not in common


def test_cards_keep_their_names(lib):
    import cards
    ch = lib / "books/t/chapters/01-a"
    c = lambda: Book(str(lib / "books/t")).chapter("01-a")
    (ch / "cards.yaml").write_text('- ["What is a variable?", "A name for a value."]\n- ["Why quotes?", "Text."]\n')
    first = {x["f"]: x for x in cards.deck(c())}
    (ch / "cards.yaml").write_text('- ["Why quotes?", "They mark text."]\n- ["What is a  **variable**?", "A name.", {core: false}]\n- ["Old question, better words", "x", {id: %s}]\n' % first["Why quotes?"]["id"])
    again = cards.deck(c())
    assert again[0]["id"] == first["Why quotes?"]["id"] and again[1]["id"] == first["What is a variable?"]["id"] and len(again) == 2
    assert first["What is a variable?"]["terms"] == ["variable"] and first["What is a variable?"]["core"] and not again[1]["core"]
