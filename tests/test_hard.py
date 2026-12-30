"""Topics that confuse beginners: found by research, given room by the syllabus, taught in one form, proven by questions that a believer gets wrong."""
import os

import pytest
import yaml

import brief
import flow
import gate
import hard
import saved
from book import Book
from test_gate import TEACHERS, hook, lib  # noqa: F401


def row(i, weight="brief", silent="no", topic=None):
    return f"| H{i} | {topic or f'topic {i}'} | \"belief {i}\" | this {i} beside that {i} | {weight} | {silent} | word{i} | https://example.org/{i} |\n"


def table(n=20, deep=(1, 2, 3, 4), silent=(1,)):
    return ("\n## Hard spots\n\nLeft out in merging: self-joins.\n\n| id | Topic | The beginner believes | Pair | Weight | Silent | Word | Source |\n|---|---|---|---|---|---|---|---|\n"
            + "".join(row(i, "deep" if i in deep else "brief", "yes" if i in silent else "no") for i in range(1, n + 1)))


def make(tmp_path, text, **meta):
    d = tmp_path / "books/b"
    d.mkdir(parents=True, exist_ok=True)
    (d / "book.yaml").write_text(yaml.safe_dump({"title": "B", "chapters": [], "hard_spots": True, "format": 2, **meta}))
    (d / "research.md").write_text("word " * 700 + TEACHERS + text)
    return Book(str(d))


SMALL = {"size": "small", "pages": 12}


@pytest.mark.parametrize("change, more, says", [
    (lambda t: t, {}, ""),
    (lambda t: "", {}, "no '## Hard spots' part"),
    (lambda t: table(19), {}, "19 topics are too few"),
    (lambda t: table(29), {}, "29 topics are too many"),
    (lambda t: table(deep=(1, 2, 3)), {}, "3 deep ones are too few"),
    (lambda t: table(deep=range(1, 14)), {}, "13 deep ones are too many"),
    (lambda t: t.replace("| deep | yes |", "| deep | |"), {}, "H1 has an empty column"),
    (lambda t: t.replace("| deep | yes |", "| heavy | yes |"), {}, "H1 is 'heavy'"),
    (lambda t: t.replace("| deep | yes |", "| deep | maybe |"), {}, "Silent of H1 is 'maybe'"),
    (lambda t: t.replace("| H2 |", "| H1 |"), {}, "H1 stands twice"),
    (lambda t: t.replace("Left out in merging: self-joins.", ""), {}, "which topics were lost"),
    (lambda t: table(6, deep=(1,)).replace("Left out in merging: self-joins.", ""), SMALL, ""),
    (lambda t: table(6, deep=(1, 2)), SMALL, "2 deep ones are too many"),
    (lambda t: table(8, deep=(1, 2)), {"size": "small", "pages": 30}, ""),
])
def test_the_table(tmp_path, change, more, says):
    b = make(tmp_path, change(table()), **more)
    got = hard.missing(b)
    assert says in got and bool(says) == bool(got), got
    assert ("STAGE RESEARCH" if says else "STAGE SYLLABUS") in flow.next_step(b)


def test_older_books_are_left_alone_and_new_ones_have_the_rule(tmp_path, monkeypatch, lib):
    assert hard.missing(make(tmp_path, "", hard_spots=False)) == ""
    (lib / "books/t/book.yaml").write_text(yaml.safe_dump({"title": "T", "chapters": [], "hard_spots": True}))
    (lib / "books/t/research.md").write_text("word " * 700 + TEACHERS)
    assert "'## Hard spots'" in str(hook(lib, "PreToolUse", lib / "books/t/syllabus.md"))
    monkeypatch.chdir(tmp_path)
    flow.new("c", "C")
    assert Book("books/c").meta["hard_spots"] is True


def planned(tmp_path, *chapters, left=None, text=None, **meta):
    b = make(tmp_path, text or table(), chapters=[{"id": f"0{i}-c", "title": f"C{i}", "hard": list(h)} for i, h in enumerate(chapters, 1)], left_out=left or {}, **meta)
    with open(os.path.join(b.dir, "syllabus.md"), "w") as f:
        f.write("x")
    return b


H = [f"H{i}" for i in range(1, 21)]


def test_every_hard_spot_has_one_home(tmp_path):
    fine = planned(tmp_path, ["H1", "H2", *H[4:]], ["H3", "H4"])
    step = flow.next_step(fine)
    assert "STAGE APPROVAL" in step and "special room" in step and "topic 1" in step and "topic 5" not in step
    assert "H9 (topic 9)" in flow.next_step(planned(tmp_path, ["H1", "H2", *[h for h in H[4:] if h != "H9"]], ["H3", "H4"]))
    assert "H77" in flow.next_step(planned(tmp_path, ["H1", "H2", *H[4:], "H77"], ["H3", "H4"]))
    assert "H1 is taught in two chapters" in flow.next_step(planned(tmp_path, ["H1", "H2", *H[4:]], ["H3", "H4", "H1"]))


def test_room_does_not_decide_what_is_hard(tmp_path):
    step = flow.next_step(planned(tmp_path, ["H1", "H2", "H3", *H[4:]], ["H4"]))
    assert "STAGE SYLLABUS" in step and "3 deep hard spots" in step and "Split the chapter" in step
    left = flow.next_step(planned(tmp_path, ["H1", "H2", *H[4:]], ["H3"], left={"H4": "no room"}))
    assert "STAGE APPROVAL" in left and "topic 4" in left and "no room" in left  # only the user may agree to that


# --- the form --------------------------------------------------------------------------------------------------

ONE = """# One

## Which lines wait

::: predict hard=H1
What is shown?
options: nothing | Stop
answer: Stop, because the line stands at the left edge.
:::

```output
Stop
```

If you expected nothing, you read the meaning. Python reads only the spaces.

::: define block hard=H1
A **block** is a group of lines with the same indentation.

In plain words: the lines pushed in wait.
:::

::: q predict q1 like=ex1 hard=H1
What does this show?
:::

::: a q1
Nothing at all.
:::
"""
EXERCISES = """# Exercises

::: q solve e1 like=ex1 hard=H1,H5
What now?
:::

::: a e1
Done.
:::
"""


def chapter(tmp_path, one=ONE, exercises=EXERCISES, ids=("H1", "H5"), **meta):
    b = planned(tmp_path, ids, left={h: "later" for h in H[:8] if h not in ids}, text=table(8, deep=(1,)), approved=True, **{**SMALL, **meta})
    d = os.path.join(b.dir, "chapters/01-c")
    os.makedirs(d, exist_ok=True)
    for name, text in {"01-one.md": one, "exercises.md": exercises, "tree.md": "## 01-one: one\nchanges: nothing\n", "terms.yaml": "block: {name: block, words: [word1], kind: key, at: 1}\nfive: {name: word5, kind: support, at: 1}\n",
                       "chapter.yaml": "can: [x]\n", "flaws.md": "none\n", "cards.yaml": "- [a, b]\n", "cheatsheet.md": "# Sheet\n"}.items():
        with open(os.path.join(d, name), "w") as f:
            f.write(text)
    return Book(b.dir)


def faults(b):
    return " | ".join(m for _, _, m in gate.check_chapter(b, b.chapters[0])["chapter"] if "H1" in m or "H5" in m or "H7" in m)


@pytest.mark.parametrize("one, ex, says", [
    (lambda t: t, lambda t: t, ""),
    (lambda t: t.replace("::: predict hard=H1", "::: predict"), lambda t: t, "H1 (topic 1) needs a prediction"),
    (lambda t: t.replace("If you expected nothing, you read the meaning.", "It reads the edge."), lambda t: t, "speak to the reader who chose the wrong answer"),
    (lambda t: t.replace("In plain words: the", "The"), lambda t: t, "in plain words"),
    (lambda t: t.replace("::: define block hard=H1", "::: define block"), lambda t: t, "needs its rule"),
    (lambda t: t, lambda t: t.replace("hard=H1,H5", "hard=H5"), "2 questions"),
    (lambda t: t.replace("like=ex1 hard=H1", "like=ex1").replace("# One\n", "# One\n\n"), lambda t: t.replace("hard=H1,H5", "hard=H1,H5") + EXERCISES.replace("e1", "e2").replace("# Exercises", "").replace(",H5", ""), ""),
    (lambda t: t, lambda t: t.replace("hard=H1,H5", "hard=H1"), "H5 (topic 5)"),
    (lambda t: t, lambda t: t.replace("hard=H1,H5", "hard=H1,H5,H7"), "hard=H7"),
])
def test_the_form_of_a_deep_one_and_the_mark_of_a_brief_one(tmp_path, one, ex, says):
    got = faults(chapter(tmp_path, one(ONE), ex(EXERCISES)))
    assert says in got and bool(says) == bool(got), got


def test_one_question_must_come_later(tmp_path):
    both = ONE + ONE[ONE.index("::: q predict q1"):].replace("q1", "q2")
    assert "in a later section or among the exercises" in faults(chapter(tmp_path, both, EXERCISES.replace("hard=H1,H5", "hard=H5")))


def test_the_word_it_turns_on_is_a_term(tmp_path):
    b = chapter(tmp_path)
    said = lambda: (lambda n: " | ".join(saved.plan_faults(n, n.chapters[0])))(Book(b.dir))
    assert "H1" not in said()
    p = os.path.join(b.dir, "chapters/01-c/terms.yaml")
    with open(p, "w") as f:
        f.write("block: {name: block, kind: key, at: 1}\n")
    assert "H1 turns on 'word1'" in said() and "H5 turns on 'word5'" in said()
    with open(p, "w") as f:
        f.write("block: {name: word1, kind: support, at: 1}\nfive: {name: word5, kind: support, at: 1}\nx: {name: x, kind: key, at: 1}\n")
    assert "kind: key" in said()


# --- who hears of it -------------------------------------------------------------------------------------------

def test_planner_author_and_writer_get_the_rows_and_the_form(tmp_path):
    b = chapter(tmp_path)
    c = b.chapters[0]
    for text in (brief.author(b, c), brief.shared(b, c), brief.practice(b, c, "exercises")):
        assert "H1 deep: topic 1" in text and "belief 1" in text and "H5: topic 5" in text and "If you expected" in text and "H7" not in text and "example.org/1" not in text
    assert "wrong version runs without complaint" in brief.author(b, c)


@pytest.fixture
def calm(monkeypatch):
    import sheet
    monkeypatch.setattr(gate, "check_chapter", lambda *a: {})
    monkeypatch.setattr(gate, "passed", lambda *a: True)
    monkeypatch.setattr(sheet, "is_draft", lambda c: False)


def answer(b, **a):
    p = b.chapters[0].path("proof.yaml")
    with open(p, "w") as f:
        yaml.safe_dump({"H1": {"answer": "yes", "where": "e1", "holder": "nothing", "right": "Stop", "why": "they differ", **a}}, f)
    return saved.check(p)


def test_the_prover_is_asked_whether_a_believer_fails(tmp_path, calm):
    b = chapter(tmp_path)
    agent, name, _, text = brief.job(b)
    assert (agent, name) == ("prover", "proof") and "- H1: \"belief 1\"" in text and "H5" not in text and "who still holds it gets wrong" in text and "hard=" not in text
    assert "holder" in answer(b, holder="") and "same answer" in answer(b, holder="stop ")
    assert answer(b).startswith("PASS") and "STAGE BUILD" in flow.next_step(b)
    assert "1 of the 1 topics that got special room" in flow.told(b)


def test_a_belief_no_question_catches_goes_back_once(tmp_path, calm):
    b = chapter(tmp_path)
    answer(b, answer="no", where="", holder="", right="", why="same everywhere")
    agent, name, _, text = brief.job(b)
    assert (agent, name) == ("finisher", "proof mending") and "belief 1" in text and "same everywhere" in text
    flow.tried(b.chapters[0])
    assert "STAGE BUILD" in flow.next_step(b) and "no question catches: topic 1" in flow.told(b)


def test_the_reviewer_judges_the_refutation(tmp_path):
    b = chapter(tmp_path)
    text = brief.review(b, b.chapters[0])
    assert "topic 1" in text and "reason" in text and "topic 5" not in text


# --- cheaper without losing anything ---------------------------------------------------------------------------

def flawed(tmp_path):
    b = chapter(tmp_path)
    p = b.chapters[0].path("flaws.md")
    with open(p, "w") as f:
        f.write("- [ ] 01-one.md:5 LOST why\n- [ ] 01-one.md:9 VOICE cut this: the joke\n- [ ] 01-one.md:12 DOUBT is it so?\n")
    return b, b.chapters[0]


def mend(c, text):
    with open(c.path("mended.txt"), "w") as f:
        f.write(text)
    return saved.check(c.path("mended.txt"))


def test_a_mend_names_the_words_that_mend_it(tmp_path):
    b, c = flawed(tmp_path)
    said = mend(c, '1 fixed: explained\n2 cut: the joke is gone\n3 no flaw: it is so\n')
    assert "1:" in said and "words" in said and open(c.path("flaws.md")).read().count("- [x]") == 2
    assert "not in 01-one.md" in mend(c, '1 fixed in 01-one.md "words that are nowhere": explained\n')
    assert "none is open" in mend(c, '1 fixed in 01-one.md "Python reads only   the spaces": explained\n')


def test_what_mended_a_flaw_cannot_vanish(tmp_path):
    b, c = flawed(tmp_path)
    mend(c, '1 fixed in 01-one.md "Python reads only the spaces": explained\n2 cut: x\n3 no flaw: y\n')
    gone = lambda: " | ".join(m for _, _, m in gate.check_chapter(b, c)["chapter"] if "flaw" in m)
    assert gone() == ""
    assert "Python reads only the spaces" in brief.trim(b, c)
    with open(c.path("01-one.md"), "w") as f:
        f.write(ONE.replace(" Python reads only the spaces.", ""))
    assert "Python reads only the spaces" in gone() and "01-one.md" in gone()


def test_the_mender_sees_the_lengths_before_writing(tmp_path):
    b, c = flawed(tmp_path)
    text = brief.mending(b, c)
    assert "## Room" in text and "01-one.md" in text.split("## Room")[1] and "folds" in text.split("## Room")[1] and "on paper" in text.split("## Room")[1]


def test_the_author_knows_the_words_the_gate_will_refuse(tmp_path):
    b = chapter(tmp_path)
    with open(os.path.join(b.dir, "research.md"), "a") as f:
        f.write("\n## Notes\nA buffer and a compiler and a table.\n")
    b = Book(b.dir)
    text = brief.author(b, b.chapters[0])
    part = text.split("## Words the gate refuses")[1].split("\n## ")[0]
    assert "buffer" in part and "compiler" in part and "table" not in part


def test_a_save_says_how_much_paper_it_takes(tmp_path):
    b = chapter(tmp_path)
    assert "On paper:" in saved.check(b.chapters[0].path("01-one.md"))


# --- found by the review ---------------------------------------------------------------------------------------

def test_a_book_without_the_rule_keeps_its_own_notes(tmp_path):
    b = chapter(tmp_path)
    with open(os.path.join(b.dir, "research.md"), "a") as f:
        f.write("\n## Hard spots in subnetting\nThe mask is hard.\n\n## Job market\nMany posts.\n")
    text = brief.author(b, b.chapters[0])
    assert "The mask is hard." in text and "Many posts." in text and "this 7 beside that 7" not in text
    b.meta["hard_spots"] = False
    assert "this 7 beside that 7" in brief.author(b, b.chapters[0])


def test_everybody_who_edits_knows_the_protected_words(tmp_path, calm):
    b, c = flawed(tmp_path)
    mend(c, '1 fixed in 01-one.md "Python reads only the spaces": explained\n2 cut: x\n3 no flaw: y\n')
    for text in (brief.repair(b, c, {"chapter": [(0, "LOST", "x")]}), brief.practice(b, c, "exercises"), brief.trim(b, c)):
        assert "Python reads only the spaces" in text and "flaws.md" in text
    answer(b, answer="no", where="", holder="", right="", why="same everywhere")
    assert "Python reads only the spaces" in brief.idle(b, c)


def test_a_mend_may_be_reworded_if_the_note_follows(tmp_path):
    b, c = flawed(tmp_path)
    mend(c, '1 fixed in 01-one.md "Python reads only the spaces": explained\n2 cut: x\n3 no flaw: y\n')
    with open(c.path("01-one.md"), "w") as f:
        f.write(ONE.replace("Python reads only the spaces", "Python looks only at the spaces"))
    said = " | ".join(m for _, _, m in gate.check_chapter(b, c)["chapter"] if "flaw" in m)
    assert "correct the quotation in flaws.md" in said


def test_the_user_hears_of_what_was_dropped_kept_and_not_written(tmp_path, calm):
    b = chapter(tmp_path)
    answer(b, answer="no", where="", holder="", right="", why="same everywhere")
    with open(b.chapters[0].path("proof-kept.yaml"), "w") as f:
        yaml.safe_dump({"H1": "e1 does catch it"}, f)
    assert "the writer holds: e1 does catch it" in flow.told(b)
    gone = chapter(tmp_path, ids=("H5",))
    assert "left out: topic 1 (later)" in flow.told(gone) and "topic 7" not in flow.told(gone)
    late = chapter(tmp_path)
    late.meta["chapters"] = [{"id": "00-x", "title": "X"}, *late.meta["chapters"]]
    late.meta["write"] = ["00-x"]
    with open(os.path.join(late.dir, "book.yaml"), "w") as f:
        yaml.safe_dump(late.meta, f)
    assert "not yet written: topic 1" in flow.told(Book(late.dir))


@pytest.mark.parametrize("words", ["If you expect nothing, you read the meaning.", "You expected nothing? Then you read the meaning.", "If you think that nothing appears, you read the meaning.",
                                   "If your answer was nothing, you read the meaning.", "Did you guess nothing? You read the meaning.", "Those who chose nothing read the meaning.", "Was your guess nothing? You read the meaning.",
                                   "Many readers say nothing, because they read the meaning."])
def test_the_refutation_may_be_worded_freely(tmp_path, words):
    assert faults(chapter(tmp_path, ONE.replace("If you expected nothing, you read the meaning.", words))) == ""


def test_the_rule_comes_after_the_guess(tmp_path):
    rule = ONE[ONE.index("::: define"):ONE.index("::: q predict")]
    early = ONE.replace(rule, "").replace("::: predict", rule + "::: predict")
    assert "after its prediction" in faults(chapter(tmp_path, early))


def test_a_short_book_needs_no_more_deep_ones_than_it_can_hold(tmp_path):
    one = make(tmp_path, table(deep=(1, 2)), chapters=[{"id": "01-c", "title": "C"}])
    assert hard.missing(one) == ""
    assert "too few" in hard.missing(make(tmp_path, table(deep=(1, 2)), chapters=[{"id": f"0{i}-c", "title": "C"} for i in (1, 2)]))


def test_the_reviewer_looks_for_the_belief_among_the_options(tmp_path):
    b = chapter(tmp_path)
    assert "among the options" in brief.review(b, b.chapters[0])


def test_with_beliefs_only_the_prover_hears_nothing_of_a_job(tmp_path, calm):
    assert "tasks from a job" not in brief.job(chapter(tmp_path))[3]
