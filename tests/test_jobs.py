"""The tasks of the job: found by research, placed by the syllabus, seen by the user."""
import os

import pytest
import yaml

import brief
import flow
import gate
from book import Book
from test_gate import TEACHERS, hook, lib  # noqa: F401  (lib is a fixture)

HEAD = "\n## Job\n\nLooked in: two certificates, one official list, three adverts.\n\n| id | Task | Sources | Word | Kind |\n|---|---|---|---|---|\n"


def table(n=15, kind="run"):
    return HEAD + "".join(f"| J{i} | do thing {i} at work | CCNA 1.{i}, advert A1 | word{i} | {kind} |\n" for i in range(1, n + 1))


def make(tmp_path, text, **meta):
    d = tmp_path / "books/b"
    d.mkdir(parents=True, exist_ok=True)
    (d / "book.yaml").write_text(yaml.safe_dump({"title": "B", "chapters": [], "jobs": True, **meta}))
    (d / "research.md").write_text("word " * 700 + TEACHERS + text)
    return Book(str(d))


def test_the_table_is_read(tmp_path):
    jobs = flow.jobs(make(tmp_path, table()))
    assert len(jobs) == 15 and jobs["J3"] == {"task": "do thing 3 at work", "sources": "CCNA 1.3, advert A1", "word": "word3", "kind": "run"}


@pytest.mark.parametrize("change, says", [
    (lambda t: t, ""),
    (lambda t: "", "no '## Job' part"),
    (lambda t: table(14), "14 tasks are too few"),
    (lambda t: table(26), "26 tasks are too many"),
    (lambda t: t.replace("| J2 |", "| J1 |"), "J1 stands twice"),
    (lambda t: t.replace("| word4 |", "|  |"), "J4 has an empty column"),
    (lambda t: t.replace("word5 | run", "word5 | maybe"), "J5 is of kind 'maybe'"),
    (lambda t: t.replace("Looked in:", "Here:"), "does not say where you looked"),
])
def test_faults_of_the_table_keep_the_book_in_research(tmp_path, change, says):
    b = make(tmp_path, change(table()))
    got = flow.jobs_missing(b)
    assert says in got and bool(says) == bool(got)
    assert ("STAGE RESEARCH" if says else "STAGE SYLLABUS") in flow.next_step(b)


def test_a_small_book_has_a_short_table(tmp_path):
    assert flow.jobs_missing(make(tmp_path, table(5), size="small", format=2)) == ""
    assert "too many" in flow.jobs_missing(make(tmp_path, table(13), size="small", format=2))


def planned(tmp_path, job, left_out=None, **meta):
    b = make(tmp_path, table(), chapters=[{"id": "01-a", "title": "A", "job": job}], **({"left_out": left_out} if left_out is not None else {}), **meta)
    with open(os.path.join(b.dir, "syllabus.md"), "w") as f:
        f.write("x")
    return b


ALL = [f"J{i}" for i in range(1, 16)]


def test_every_task_has_a_chapter_or_a_reason(tmp_path):
    step = flow.next_step(planned(tmp_path, [j for j in ALL if j != "J3"]))
    assert "STAGE SYLLABUS" in step and "J3 (do thing 3 at work)" in step and "J4" not in step
    assert "STAGE APPROVAL" in flow.next_step(planned(tmp_path, ALL))
    assert "J99" in flow.next_step(planned(tmp_path, [*ALL, "J99"]))
    assert "J3" in flow.next_step(planned(tmp_path, [j for j in ALL if j != "J3"], {"J3": ""}))
    assert "J3 has a chapter and is left out" in flow.next_step(planned(tmp_path, ALL, {"J3": "too dear"}))


def test_an_approval_given_in_advance_does_not_skip_the_check(tmp_path):
    assert "J3 (do thing 3 at work)" in flow.next_step(planned(tmp_path, [j for j in ALL if j != "J3"], approved=True))


def test_the_user_sees_what_is_left_out(tmp_path):
    step = flow.next_step(planned(tmp_path, ALL[:-2], {"J14": "needs a rack", "J15": "known"}))
    assert "STAGE APPROVAL" in step and "13 of the 15 tasks" in step and "do thing 14 at work: needs a rack" in step and "do thing 15 at work: known" in step


def test_older_books_are_left_alone(tmp_path):
    b = make(tmp_path, "", jobs=False)
    assert flow.jobs_missing(b) == "" and "STAGE SYLLABUS" in flow.next_step(b)


def test_new_books_have_the_rule(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    os.makedirs("books")
    flow.new("b", "B")
    assert Book("books/b").meta["jobs"] is True


def test_the_hook_refuses_a_syllabus_without_job_tasks(lib):
    (lib / "books/t/book.yaml").write_text(yaml.safe_dump({"title": "T", "chapters": [], "jobs": True}))
    (lib / "books/t/research.md").write_text("word " * 700 + TEACHERS)
    assert "'## Job'" in str(hook(lib, "PreToolUse", lib / "books/t/syllabus.md"))
    (lib / "books/t/research.md").write_text("word " * 700 + TEACHERS + table())
    assert hook(lib, "PreToolUse", lib / "books/t/syllabus.md") == {}


def test_whoever_plans_a_chapter_gets_its_tasks_and_no_others(tmp_path):
    b = planned(tmp_path, ["J1", "J2"], {j: "later" for j in ALL[2:]}, approved=True)
    text = brief.plan(b)
    assert "J1: do thing 1 at work" in text and "each task gets a practice the reader does" in text
    assert "J2: do thing 2 at work" in text and "J3: do thing 3" not in text
    small = make(tmp_path, table(5), size="small", format=2, approved=True, chapters=[{"id": "01-a", "title": "A", "job": ["J1"]}])
    assert "J1: do thing 1 at work" in brief.author(small, small.chapters[0])


# --- each task is proven by an exercise -----------------------------------------------------------------------

EXERCISES = """# Exercises

::: q solve e1 like=ex1 job=J1
Do thing 1 with word1.
:::

::: a e1
Done.
:::

::: q solve e2 like=ex1 job=J2
Do thing 2.
:::

::: a e2
Done.
:::
"""


def chapter(tmp_path, exercises=EXERCISES, job=("J1", "J2"), **meta):
    b = planned(tmp_path, list(job), {j: "later" for j in ALL if j not in job}, approved=True, format=2, size="small", **meta)
    with open(os.path.join(b.dir, "research.md"), "w") as f:
        f.write("word " * 700 + TEACHERS + table(12))
    b.meta["left_out"] = {j: "later" for j in ALL[:12] if j not in job}
    with open(os.path.join(b.dir, "book.yaml"), "w") as f:
        yaml.safe_dump(b.meta, f)
    d = os.path.join(b.dir, "chapters/01-a")
    os.makedirs(d, exist_ok=True)
    for name, text in {"01-one.md": "# One\n\n::: real job=J2 Try it\nPress the key.\n:::\n\n::: real Another\nLook around.\n:::\n", "exercises.md": exercises, "tree.md": "## 01-one: one\n",
                       "terms.yaml": "a: {name: a, kind: key, at: 1}\n", "chapter.yaml": "can: [x]\n", "flaws.md": "none\n", "cards.yaml": "- [a, b]\n", "cheatsheet.md": "# Sheet\n"}.items():
        with open(os.path.join(d, name), "w") as f:
            f.write(text)
    return Book(b.dir)


def faults(b):
    return " | ".join(m for _, _, m in gate.check_chapter(b, b.chapters[0])["chapter"])


def test_a_task_without_a_marked_exercise_is_refused(tmp_path):
    assert "job=" not in faults(chapter(tmp_path))
    b = chapter(tmp_path, job=("J1", "J2", "J3"))
    assert "nothing here practises J3 (do thing 3 at work)" in faults(b) and "practises J1" not in faults(b)


def test_a_mark_for_a_task_of_another_chapter_is_refused(tmp_path):
    assert "job=J7" in faults(chapter(tmp_path, EXERCISES.replace("job=J2", "job=J2,J7")))


@pytest.fixture
def calm(monkeypatch):
    """Everything but the proof is in order."""
    import sheet
    monkeypatch.setattr(gate, "check_chapter", lambda *a: {})
    monkeypatch.setattr(gate, "passed", lambda *a: True)
    monkeypatch.setattr(sheet, "is_draft", lambda c: False)


def answer(b, **said):
    """What the prover saves, and what it hears."""
    import saved
    p = b.chapters[0].path("proof.yaml")
    with open(p, "w") as f:
        yaml.safe_dump({j: {"answer": a, "where": "e1" if a != "no" else "", "why": "because"} for j, a in said.items()}, f)
    return saved.check(p)


def asked(b):
    import re
    return set(re.findall(r"^- (J\d+): ", brief.job(b)[3], re.M))


def test_the_prover_sees_exercises_and_mixed_tasks_and_nothing_that_gives_the_answer_away(tmp_path, calm):
    b = chapter(tmp_path)
    assert "'prover' agent" in flow.next_step(b)
    agent, name, _, text = brief.job(b)
    assert (agent, name) == ("prover", "proof") and "Do thing 2." in text and "Press the key." in text and "Look around." not in text
    assert "job=" not in text and "left_out" not in text and "CCNA" not in text
    assert {"J1", "J2"} < asked(b) and len(asked(b)) == 4
    assert "J2: the words that belong to this task (word2) stand in no exercise for it" in text and "J1: the words" not in text


def all_yes(b, **but):
    return answer(b, **{**{j: "yes" for j in asked(b)}, **but})


def right(b, **but):
    """Yes to the chapter's own tasks, no to those nobody claims."""
    mine = b.chapters[0].entry["job"]
    return answer(b, **{**{j: "yes" if j in mine else "no" for j in asked(b)}, **but})


def test_a_proven_chapter_goes_on(tmp_path, calm):
    b = chapter(tmp_path)
    assert right(b, **{j: "no" for j in asked(b) - {"J1", "J2"}}).startswith("PASS")
    assert "STAGE BUILD" in flow.next_step(b)


def test_an_unfinished_answer_is_sent_back(tmp_path, calm):
    b = chapter(tmp_path)
    assert "J2" in answer(b, **{j: "yes" for j in asked(b) - {"J2"}})
    assert "maybe" in right(b, J1="maybe")
    assert "'prover' agent" in flow.next_step(b)


def test_no_sends_the_exercise_back_once(tmp_path, calm):
    b = chapter(tmp_path)
    right(b, J2="no")
    step = flow.next_step(b)
    assert "'finisher' agent" in step and "J2" in step and "J1" not in step
    agent, name, _, text = brief.job(b)
    assert (agent, name) == ("finisher", "proof mending") and "J2: do thing 2 at work" in text and "because" in text
    chapter(tmp_path, EXERCISES.replace("Do thing 2.", "Do thing 2 with word2 yourself."))
    assert "'prover' agent" in flow.next_step(b)  # another exercise, another look
    right(b, J2="no")
    assert "STAGE BUILD" in flow.next_step(b)  # twice no: the user hears of it


def test_the_user_hears_what_is_proven(tmp_path, calm):
    b = chapter(tmp_path, job=("J1", "J2", "J3"))
    right(b, J2="partly", J3="no")
    said = flow.proven(b)
    assert "1 of the 12 tasks" in said and "partly: do thing 2 at work (because)" in said and "not practised: do thing 3 at work" in said and "left out: do thing 4 at work (later)" in said


def test_a_changed_exercise_is_looked_at_again(tmp_path, calm):
    b = chapter(tmp_path)
    right(b)
    assert "STAGE BUILD" in flow.next_step(b)
    chapter(tmp_path, EXERCISES.replace("Do thing 1", "Read about thing 1"))
    assert "'prover' agent" in flow.next_step(b)


def test_older_books_need_no_proof(tmp_path, calm):
    b = chapter(tmp_path)
    b.meta["jobs"] = False
    assert "STAGE BUILD" in flow.next_step(b)


def test_whoever_writes_the_exercises_knows_the_tasks_and_how_to_mark_them(tmp_path):
    text = brief.practice(chapter(tmp_path), chapter(tmp_path).chapters[0], "exercises")
    assert "J1: do thing 1 at work" in text and "job=J1" in text


# --- what did not run here is labelled ------------------------------------------------------------------------

DOCS = "https://learn.microsoft.com/windows-server/ipconfig"


def samples(tmp_path, text, jobs=True):
    b = chapter(tmp_path)
    with open(os.path.join(b.dir, "research.md"), "a") as f:
        f.write(f"\nSample of ipconfig: [page]({DOCS})\n\n```\nIPv4 Address: 192.168.1.7\n```\n")
    b.meta["jobs"] = jobs
    p = b.chapters[0].path("01-one.md")
    with open(p, "w") as f:
        f.write("# One\n\n" + text)
    return " | ".join(m for _, code, m in gate.check_section(b, b.chapters[0], p) if code == "SAMPLE")


def shown(lang, *opts, args=""):
    return f"```{lang}{args}\nipconfig /all\n```\n\n```output{''.join(' ' + o for o in opts)}\nIPv4 Address: 192.168.1.7\n```\n"


@pytest.mark.parametrize("code", [shown("bash", args=' norun="needs Windows"'), shown("powershell"), shown("cmd"), shown("ios"), shown("sql"), "```output\nIPv4 Address: 192.168.1.7\n```\n"])
def test_an_output_nobody_ran_needs_its_source(tmp_path, code):
    assert "did not come from a run" in samples(tmp_path, code)
    assert samples(tmp_path, code, jobs=False) == ""


@pytest.mark.parametrize("opt, says", [
    (f'source="{DOCS}, Windows 11, 2026-12"', ""),
    (f'source="{DOCS}"', "address, version, date"),
    ('source="Microsoft, Windows 11, 2026-12"', "address, version, date"),
    ('source="https://learn.microsoft.com/other, Windows 11, 2026-12"', "research.md does not name"),
])
def test_a_source_has_an_address_a_version_and_a_date_and_was_read(tmp_path, opt, says):
    got = samples(tmp_path, shown("powershell", opt))
    assert says in got and bool(says) == bool(got)


def test_an_exercise_may_make_up_an_output_if_it_says_so(tmp_path):
    q = "::: q solve q1 like=ex1\nWhich setting is wrong?\n\n%s:::\n\n::: a q1\nThe mask.\n:::\n"
    made = shown("powershell", 'made="for this exercise"')
    assert samples(tmp_path, q % made) == ""
    assert "only in a question or an example" in samples(tmp_path, made)


def test_real_runs_need_no_label(tmp_path):
    assert samples(tmp_path, "```bash\necho hi\n```\n\n```output\nhi\n```\n") == ""


def html_of(tmp_path, text):
    import build
    from book import parse
    p = tmp_path / "x.md"
    p.write_text("# x\n" + text)
    return "".join(build.fence_html(f) for f in parse(str(p)).fences)


def test_the_page_says_what_a_sample_is(tmp_path):
    page = html_of(tmp_path, shown("powershell", f'source="{DOCS}, Windows 11, 2026-12"'))
    assert "PowerShell (Windows)" in page and "Not run on the author" in page
    assert f'Sample from <a href="{DOCS}">the maker\'s documentation</a>, Windows 11, 2026-12. Not run here.' in page
    assert "Made up for this exercise. Not run here." in html_of(tmp_path, shown("cmd", 'made="for this exercise"'))
    assert "Command Prompt (Windows)" in html_of(tmp_path, shown("cmd"))


@pytest.mark.parametrize("lang, code, want", [
    ("powershell", "PS C:\\Users\\a> Get-NetIPAddress -AddressFamily IPv4 | Format-Table", {"Get-NetIPAddress", "Format-Table"}),
    ("cmd", "C:\\>ipconfig /all\nREM a remark", {"ipconfig"})])
def test_windows_commands_must_be_taught_like_all_others(lang, code, want):
    assert gate.symbols(code, lang) == want


def test_a_windows_command_nobody_explained_is_reported(tmp_path):
    b = chapter(tmp_path)
    p = b.chapters[0].path("01-one.md")
    with open(p, "w") as f:
        f.write("# One\n\n```powershell\nGet-NetIPAddress\n```\n")
    assert any(code == "UNDECLARED" and "Get-NetIPAddress" in m for _, code, m in gate.check_section(b, b.chapters[0], p))


# --- found by the review -------------------------------------------------------------------------------------

def test_without_the_agents_a_saved_answer_counts_too(tmp_path, calm):
    b = chapter(tmp_path)
    said = {j: {"answer": "yes" if j in ("J1", "J2") else "no", "where": "e1", "why": "because"} for j in asked(b)}
    p = b.chapters[0].path("proof.yaml")
    with open(p, "w") as f:
        yaml.safe_dump({j: a for j, a in said.items() if j != "J2"}, f)
    assert "J2 has no answer" in flow.next_step(b)
    with open(p, "w") as f:
        yaml.safe_dump(said, f)
    assert "STAGE BUILD" in flow.next_step(b)
    chapter(tmp_path, EXERCISES.replace("Do thing 1", "Read about thing 1"))
    assert "'prover' agent" in flow.next_step(b)  # the old answer does not count for new exercises


def test_the_writer_may_hold_that_an_exercise_is_right(tmp_path, calm):
    b = chapter(tmp_path)
    all_yes(b, J2="no", **{j: "no" for j in asked(b) - {"J1", "J2"}})
    assert "proof-kept.yaml" in brief.job(b)[3]
    with open(b.chapters[0].path("proof-kept.yaml"), "w") as f:
        yaml.safe_dump({"J2": "e2 asks for exactly this"}, f)
    assert "STAGE BUILD" in flow.next_step(b)
    assert "not practised: do thing 2 at work (because; the writer holds: e2 asks for exactly this)" in flow.proven(b)


def test_make_does_not_ask_for_the_same_mending_twice(tmp_path, calm):
    b = chapter(tmp_path)
    all_yes(b, J2="no", **{j: "no" for j in asked(b) - {"J1", "J2"}})
    assert "'finisher' agent" in flow.next_step(b)
    flow.tried(b.chapters[0])
    assert "STAGE BUILD" in flow.next_step(b)


def test_yes_to_everything_is_doubted_once(tmp_path, calm):
    b = chapter(tmp_path)
    got = all_yes(b)
    assert "FAIL" in got and "nobody claims" in got and "'prover' agent" in flow.next_step(b)
    assert all_yes(b).startswith("PASS")  # it looked again and stays with it


def test_the_briefing_does_not_show_which_tasks_are_claimed(tmp_path):
    b = chapter(tmp_path, EXERCISES.replace("job=J2", 'job="J2, J1"'))
    text = brief.prove(b, b.chapters[0])
    assert "J1\"" not in text and "job" not in text.split("## What the reader does")[1]
    twice = text.split("## Look twice")[1].split("## What the reader does")[0]
    assert all(f"{j}: the words" in twice for j in asked_of(text) - {"J1"})


def asked_of(text):
    import re
    return set(re.findall(r"^- (J\d+): ", text, re.M))


def test_a_task_counts_once_and_unwritten_chapters_are_named(tmp_path, calm):
    b = chapter(tmp_path, job=("J1", "J2"))
    b.meta["chapters"] = [*b.meta["chapters"], {"id": "02-b", "title": "Later on", "job": ["J1", "J3"]}]
    b.meta["left_out"].pop("J3")
    b.meta["write"] = ["01-a"]
    with open(os.path.join(b.dir, "book.yaml"), "w") as f:
        yaml.safe_dump(b.meta, f)
    b = Book(b.dir)
    all_yes(b, **{j: "no" for j in asked(b) - {"J1", "J2"}})
    said = flow.proven(b)
    assert "2 of the 12 tasks" in said and "not yet written: do thing 3 at work (chapter Later on)" in said and said.count("do thing 1 at work") == 0


def test_a_sample_must_be_what_the_research_has_seen(tmp_path):
    ok = shown("powershell", f'source="{DOCS}, Windows 11, 2026-12"')
    b = samples  # the notes hold the address and this line
    assert b(tmp_path, ok) == ""
    assert "does not show 'IPv4 Address: 9.9.9.9'" in b(tmp_path, ok.replace("192.168.1.7", "9.9.9.9"))
    assert "does not name" in b(tmp_path, shown("powershell", 'source="https://learn.microsoft.com/windows-server, Windows 11, 2026-12"'))
    assert b(tmp_path, ok.replace("IPv4 Address: 192.168.1.7", "...\nIPv4   Address:  192.168.1.7")) == ""


def test_an_output_in_disguise_is_refused(tmp_path):
    assert "```output" in samples(tmp_path, "```powershell\nipconfig\n```\n\n```text\nIPv4 Address: 9.9.9.9\n```\n")
    assert samples(tmp_path, "```powershell\nipconfig\n```\n\nNow write down your plan like this:\n\n```text\nname, address\n```\n") == ""
    assert samples(tmp_path, "```powershell\nipconfig\n```\n\n```text file=plan.txt\nname, address\n```\n") == ""
