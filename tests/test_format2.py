"""Format 2: the reader commits first, rare things are folded, help fades, problems are mixed."""
import pytest
import yaml

import build
import format2
import gate
from book import Book
from test_gate import BOOK, GOOD, lib  # noqa: F401

PREDICT = """::: predict
What does the program show?
options: price | 5 | nothing
answer: 5, because the name stands without quotes and leads to its value.
:::
"""
NEW = (GOOD.replace("print(price)\n```\n```output", "print(price)\n```\n" + PREDICT.replace("::: predict", "@@").replace("\n:::", "\n@@") + "```output")
       .replace("::: q change q3", "::: q complete q3"))


def second(lib, small=True, **more):
    (lib / "books/t/book.yaml").write_text(yaml.safe_dump({**BOOK, "format": 2, **({"size": "small"} if small else {}), **more}))
    return Book(str(lib / "books/t"))


def section(text):
    """The example holds its program; a prediction cannot stand inside another box, so the program stands after it."""
    code = "```python file=till.py\nprint(price)\n```\n```output\n5\n```\n"
    out = "The file now asks for its value.\n\n```python file=till.py\nprint(price)\n```\n" + PREDICT + "```output\n5\n```\n\nThe name led to 5.\n\n"
    return text.replace(code, "").replace("::: inside", out + "::: inside", 1).replace("::: q change q3", "::: q complete q3")


OK = section(GOOD)


def check(lib, text, name="01-value.md", run=False, **more):
    b = second(lib, **more)
    p = lib / "books/t/chapters/01-a" / name
    p.write_text(text)
    return gate.check_section(b, b.chapter("01-a"), str(p), run=run)


def test_a_good_small_section_passes(lib):
    assert check(lib, OK, run=True) == []


@pytest.mark.parametrize("change, says", [
    (lambda t: t.replace(PREDICT, "Here is the run.\n"), "'::: predict' blocks"),
    (lambda t: t.replace("answer: 5, because", "answer: five, because"), "begins with one of its options"),
    (lambda t: t.replace("answer: 5, because", "answer: nothing, because"), "the real output shows '5'"),
    (lambda t: t.replace("options: price | 5 | nothing\n", ""), "options: A | B | C"),
    (lambda t: t.replace(PREDICT, PREDICT + "\nHere it is, as promised, after many words of delay for everybody.\n\n"), "directly before"),
    (lambda t: t.replace("::: q complete q3", "::: q change q3"), "q complete"),
    (lambda t: t.replace("::: why Before there were names", "::: note"), "'::: why'"),
    (lambda t: t.replace("This line keeps the price.", "This line keeps the price. " + "A till has a drawer and a roll of paper for the buyer. " * 130), "before a reader tires"),
])
def test_each_fault_of_format_2_is_stopped(lib, change, says):
    assert change(OK) != OK
    assert any(says in m for _, _, m in check(lib, change(OK), run=False)), [m for _, _, m in check(lib, change(OK))]


def test_folded_words_do_not_count(lib):
    long = "A till has a drawer and a roll of paper for the buyer. " * 130
    folded = OK.replace("Python keeps the value once", long + "\n\nPython keeps the value once")
    assert not any("before a reader tires" in m for _, _, m in check(lib, folded))
    assert not any("before a reader tires" in m for _, _, m in check(lib, OK + "\n::: craft rare A form\n" + long + "\n:::\n"))


def test_a_recall_says_where_it_goes_back_to(lib):
    check(lib, OK)
    text = "# B\n\n::: recall{}\nWhat does a name keep?\nanswer: a value.\n:::\n"
    assert any("which section a recall" in m for _, _, m in check(lib, text.format(""), name="02-more.md"))
    assert not any("which section a recall" in m for _, _, m in check(lib, text.format(" from=01-value"), name="02-more.md"))


def test_mixed_problems_do_not_name_their_method(lib):
    (lib / "books/t/chapters/01-a/chapter.yaml").write_text(yaml.safe_dump({"archetypes": [{"name": "Keep a price", "example": "ex1", "exercises": ["m1"]}]}))
    check(lib, OK)
    q = lambda i, ask="What does the till show at the end of the day?": f"::: q judge {i} like=ex1\n{ask}\nhint: look\n:::\n::: a {i}\n" + "It shows the price, because the name leads to it, and nothing else has changed since the first line gave the name its value there. Check it by running.\n:::\n"
    text = "# Exercises\n\n" + q("e1") + q("e2", "Which of two names is better for a rent?") + "\n## Mixed problems\n\n" + q("m1", "A shop closes at six. What is left?") + q("m2", "Two bags, one label. Which?") + q("m3", "What is wrong here?")
    says = lambda t: [m for _, _, m in check(lib, t, name="exercises.md")]
    assert not any("ixed" in m for m in says(text))
    assert any("ends with '## Mixed problems'" in m for m in says(text.replace("## Mixed problems", "## More")))
    assert any("names its own method" in m for m in says(text.replace("What is wrong here?", "How do you keep a price here?")))
    assert any("gives the method away" in m for m in says(text.replace("::: q judge m2", "## Bags\n\n::: q judge m2")))


def test_the_page_folds_and_asks(lib):
    b = second(lib)
    p = lib / "books/t/chapters/01-a/01-value.md"
    p.write_text(OK)
    h = build.doc_html(gate.parse(str(p)), b.chapter("01-a"))
    assert 'data-right="1"' in h and '<details class="blk inside fold">' in h and "Why names" in h
    assert "<details class=\"blk inside" not in build.doc_html(gate.parse(str(p)), Book(str(second(lib, format=1).dir)).chapter("01-a"))
    long = "<p>" + "word " * 50 + "</p><p>" + "more " * 60 + "</p>"
    assert "fold more" in build.short_why(long).replace("more fold", "fold more") and "fold" not in build.short_why("<p>" + "word " * 50 + "</p>")


def test_a_small_book_asks_for_no_lab(lib):
    b = second(lib)
    errors = gate.check_chapter(b, b.chapter("01-a"))["chapter"]
    assert not any("lab" in m for _, _, m in errors) and any("one '::: craft'" in m or "one '::: real'" in m for _, _, m in errors)


def test_a_small_chapter_has_one_author_who_may_mend_in_any_order(lib):
    import brief
    import flow
    from test_gate import TEACHERS, hook
    second(lib, wish="I want to keep prices", pages=12)
    (lib / "books/t/research.md").write_text("word " * 700 + TEACHERS)
    (lib / "books/t/syllabus.md").write_text("x")
    b = Book(str(lib / "books/t"))
    assert "'author' agent" in flow.next_step(b)
    agent, name, _, text = brief.job(b)
    assert (agent, name) == ("author", "chapter") and "I want to keep prices" in text and "12 pages" in text and "One case runs through" in text
    d = lib / "books/t/chapters/01-a"
    assert hook(lib, "PreToolUse", d / "02-more.md") == {} and "plans no section" in str(hook(lib, "PreToolUse", d / "09-x.md"))


def test_nothing_open_may_need_a_fold(lib):
    text = OK.replace("Python keeps the value once", "A **till** is a box for money. Python keeps the value once") + "\n\nThe till is shut at six.\n"
    p = lib / "books/t/chapters/01-a/terms.yaml"
    p.write_text(p.read_text() + "tillbox: {name: till, kind: support, at: 1}\n")
    errors = check(lib, text.replace("A till must remember", "A shop must remember"))
    assert any("explained only inside a fold" in m for _, _, m in errors)
    assert any("folds in one section" in m for _, _, m in check(lib, OK + "\n::: inside More\nMore words.\n:::\n"))


DEEP = "# Looking deeper\n\n" + "\n\n".join(f"## Why does it cost {n}?\n\n" + "It costs that much because the shop pays for it, see [the list](https://example.org/list). " * 6 for n in (1, 2, 3)) + "\n\n::: example ex-deep One case\n**Step 1.** 2 + 3 = 5, because both are paid.\n:::\n\n::: q solve deep1 like=ex-deep\nWhat do 3 and 4 cost together?\n:::\n\n::: a deep1\nThey cost 7 together, because both are paid. Next time, add the parts one by one and check the sum by taking one part away again: 7 - 3 = 4.\n:::\n"


def deep(text):
    from book import parse
    errors = []
    format2.deeper(parse("03-looking-deeper.md", text), {"words": 600}, lambda line, code, msg: errors.append(msg))
    return errors


@pytest.mark.parametrize("change, says", [
    (lambda t: t, None),
    (lambda t: t.replace("## Why does it cost 3?", ""), "at least three"),
    (lambda t: t.replace("https://example.org", "example"), "no source"),
    (lambda t: t + "\n::: inside More\nMore words.\n:::\n", "no folds here"),
    (lambda t: t.replace("::: example ex-deep One case", "::: note"), "no '::: example'"),
])
def test_looking_deeper_answers_in_full(change, says):
    errors = deep(change(DEEP))
    assert errors == [] if says is None else any(says in e for e in errors)


def test_a_longer_small_book_may_have_two_folds_in_a_section(lib):
    twice = OK + "\n::: inside More\nMore words.\n:::\n"
    many = lambda t, **more: any("folds in one section" in m for _, _, m in check(lib, t, **more))
    assert many(twice, pages=12) and not many(twice, pages=30) and many(twice + "\n::: inside Still more\nMore words.\n:::\n", pages=30)
