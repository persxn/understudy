"""Everything the agent of the next step needs, and nothing else.

  us brief SLUG [CHAPTER]    the briefing of the next step: plan, section, exercises, lab, review, mending or cheat sheet

Each briefing has two parts. The first is the same, byte for byte, for every agent that follows on the same chapter, so that 'us make'
can send it as system prompt and pay for it once: the others read it from the cache. The second is this step's own.
"""
import os
import re

import yaml

import flow
import format2
import gate
import hard
import reader
import runner
import scene
from book import BookError, parse

HERE = os.path.dirname(os.path.abspath(__file__))
STAGES = os.path.join(HERE, "..", "skills", "understudy", "stages")

BASIC = """Blocks: '::: KIND ...' to ':::', never one inside another.
  problem | recall from=SECTION (a question, then a line 'answer: ...') | define TERM-ID | words (lines 'term | meaning') | remind TERM-ID | example ID Title | inside Title | why Title | craft Title | craft rare Title | real Title | mistake Title | keep | note
  predict (a question, a line 'options: A | B | C', a line 'answer: B, because ...'), directly before the ```output, film, player or figure that it covers
  q KIND ID like=EXAMPLE-ID  then  a ID          KIND: complete predict fix change build (exercises also: solve judge). A line 'hint: ...' in a question folds away.
Code: ```python (or bash, c, js ...). file=NAME makes the next part of a growing file; add 'replace' to start it again, 'full' for the whole program at the end,
  typed="12.50|coffee" answers each input(). ```text file=bank.csv is a data file.
  expect=error when failing is the lesson, norun="reason" when it cannot run here. Put an empty ```output fence after code that shows something; the gate fills it in.
  ```powershell, ```cmd and ```ios (routers) never run here. An output nobody ran names its origin: source="https://PAGE-IN-RESEARCH, Windows 11, 2026-12", or, in a question, made="for this exercise".
  Network commands run for real in a virtual network: ```bash net
  ```python beside: code, then '---', then '2-3: what these lines do'. For a reader's first programs.
Figures: ```diagram flow with 'caption: ...' then 'Read -> Is it valid? -> Run : yes'. Kinds: flow state architecture tree network layers sequence array grid memory bits timeline.
  Add for=TERM-ID to the figure that shows a term marked figure: true."""
FORMATS = {
    "plot": """  ```plot: caption, 'x: label, 0..10', 'y: label', 'line "name": 2*x + 1', 'points "name": (1,2) (2,3)', 'residuals: FORMULA', 'note: (3,4) text'""",
    "derive": """  ```derive: 'title: ...' then one line per move in TeX: 'E = [[2 \\times 3]] || what was done || why it is allowed', [[...]] round what changed, \\text{slope} for words""",
    "trace": """  ```trace: Python that is run and shown line by line; after '---', '3: what to say at line 3'""",
    "try": """  ```try (YAML): title, inputs: {w: 2, r: {value: 0.1, min: 0, max: 1, step: 0.1, label: rate}}, steps: [{name: p, is: w*r, say: ...}]""",
    "steps": """  ```steps (YAML), an algorithm's states: title, alt, kind: table | flow | network | array; for a table cols: [...], rows: [[...]]; for the others base: | with the drawing;
    frames: [{say: what changed and why, set: {"1,2": 5}, mark: ["1,2"], state: {a: 0}, path: [a-b], vars: {i: 1}}]""",
}


def formats(text):
    """The formats a plan names, in full; the others in one line. A page of unused help costs tokens in every section."""
    import play
    import scene
    named = [k for k in (*FORMATS, "play", "scene") if re.search(rf"\b{k}s?\b", text, re.I) or k in ("play", "scene") and re.search(rf"^changes:.*{'value' if k == 'play' else 'movement'}", text, re.M)]
    out = [BASIC] + [FORMATS[k] for k in FORMATS if k in named] + [m.__doc__.strip() for k, m in (("play", play), ("scene", scene)) if k in named]
    rest = [k for k in (*FORMATS, "play", "scene") if k not in named]
    return "\n".join(out) + (f"\n  Also there, but not planned for this chapter: {', '.join(rest)}." if rest else "")


CHECKS = """The gate refuses: a term, symbol or command used before its definition (headings are free); a technical word that is in no term list; more than 10 new lines of code or 4 new forms of command at once;
two code blocks with fewer than 12 words between them; a sentence over 36 words or a paragraph over 110; an example step without its reason, or with two moves; an example that does not
check its answer; a section that never names the usual mistake; a missing why, or one that skips what came before or where it is the wrong choice; a craft without its form, or without when to leave it; a missing recall or keep; a predict that nobody can settle, or that does not stand directly before what it covers; no 'complete' question; a first way through that is too long; a play or scene missing where tree.md says that something changes; a 'real' block without something to do, what the reader should see, and what to look at if it differs; an answer under 25 words; clearly, simply, obviously, imagine."""


def standard(section=False):
    """The shared standard; for the writer of one section, without what concerns whole chapters and other subjects."""
    with open(os.path.join(HERE, "..", "skills", "understudy", "standard.md"), encoding="utf-8") as f:
        text = f.read().strip()
    if section:
        text = re.sub(r"^## Every chapter ends with.*?(?=^## )", "", text, flags=re.M | re.S)
        text = re.sub(r"^\| Subject \|.*?(?=^## )", "", text, flags=re.M | re.S)
        text = re.sub(r"^The same for every subject.*?\n\n", "", text, flags=re.M | re.S)
    return text.replace("# The standard", "## The standard", 1).replace("\n## ", "\n### ")


def part(text, name):
    m = re.search(rf"^## {re.escape(name)}.*?(?=^## |\Z)", text, re.M | re.S)
    return m[0].strip() if m else ""


def ending(path):
    """The last words of a section before its questions, which the next section picks up."""
    doc = parse(path)
    asked = [b for b in doc.blocks if b.kind in ("q", "a")]
    inside = {n for b in doc.blocks for n in range(b.line, b.end + 1)} | {n for f in doc.fences for n in range(f.line, f.end + 1)}
    free = [l for n, l in enumerate(doc.lines, 1) if n not in inside and l.strip() and not l.startswith("#")]
    return "\n".join(free[-3:]) if asked or free else ""


def plan(book):
    """What the planner of the next chapter needs."""
    for c in (x for x in book.chapters if x.id in (book.meta.get("write") or [y.id for y in book.chapters])):
        if c.terms and flow.planned_sections(c) and c.meta:
            continue
        read = lambda p: open(p, encoding="utf-8").read().strip() if os.path.exists(p) else ""
        entry = yaml.safe_dump(c.entry, allow_unicode=True, sort_keys=False, width=200).strip()
        research = notes_only(book, read(os.path.join(book.dir, "research.md")))
        notes = [n for n in re.split(r"(?=^## )", research, flags=re.M) if any(str(k).lower() in n.split("\n")[0].lower() for k in c.entry.get("notes") or [])]
        taught = re.search(r"^## Teachers\b.*?(?=^## |\Z)", research, re.M | re.S)
        if notes and taught and taught[0] not in notes:
            notes.append(taught[0])
        return "\n\n".join([f"PLAN chapter {c.id}. Write plan.md, tree.md, terms.yaml and chapter.yaml in {os.path.abspath(c.dir)}/" + begun(book, c), read(os.path.join(STAGES, "structure.md")),
                            f"## The book\n{book.title}. The project: {book.meta.get('thread', '')}\nChapters: " + "; ".join(x.title for x in book.chapters), "## This chapter\n" + entry + "\n\n" + part_of_syllabus(c), *tasks(book, c), *hard.briefing(book, c), *refused(book, c),
                            "## Research\n" + ("\n".join(notes) if notes else research), "## The reader\n" + flow.known(book, c.id), *fading(book, c), so_far(c), *sizes(book, c=c), standard(), "## How sections are written\n" + BASIC + "\n" + "\n".join(FORMATS.values()) + "\n  ```play: live graphs. Simulators to choose from:\n" + scene.catalogue(), "## The gate\n" + CHECKS])
    raise BookError(f"every chapter of {book.slug} has its plan. Run 'us next {book.slug}'.")


def notes_only(book, text):
    """research.md without the two tables of which each chapter gets its own rows. Older books have no such rows and keep all their notes."""
    for flag, name in (("jobs", "Job"), ("hard_spots", "Hard spots")):
        if book.meta.get(flag):
            text = re.sub(rf"^## {name}[ \t]*\n.*?(?=^## |\Z)", "", text, flags=re.M | re.S)
    return text


def kept(c):
    """The words that mended a flaw, for everybody who edits the chapter."""
    rows = gate.mends(c)
    return ["## Words that must stay\nThey mended flaws. If you have to reword one, keep what it explains and correct the quotation in flaws.md in the same way.\n" + "\n".join(f'- {name}: "{words}"' for _, name, words in rows)] if rows else []


def refused(book, c):
    """The technical words of this subject that the gate knows and no earlier chapter has taught. Told before, not after: they were half of all reports."""
    text = open(os.path.join(book.dir, "research.md"), encoding="utf-8").read().lower() if os.path.exists(os.path.join(book.dir, "research.md")) else ""
    text = re.sub(r"https?://\S+", " ", text) + " " + " ".join(map(str, c.entry.get("covers") or [])).lower()
    there = set(re.findall(r"[a-z0-9][a-z0-9.-]*", text)) | {w.replace(" ", "-") for w in re.findall(r"(?=\b([a-z]+ [a-z]+)\b)", text)}
    met = [f for x in book.chapters[: book.chapters.index(c)] for k, t in x.terms.items() if (f := gate.Finder(k, t)).re]
    words = sorted(w for w in gate.lexicon() if w.lower() in there and not any(f.re.search(w.replace("-", " ")) for f in met))
    return ["## Words the gate refuses\nUse one of these only if terms.yaml has it and the text has explained it before: " + ", ".join(words[:80]) + "."] if words else []


def tasks(book, c):
    """The tasks of the job that this chapter must practise."""
    have = flow.jobs(book)
    rows = [f"- {j}: {have[j]['task']} (kind: {have[j]['kind']}; words that belong to it: {have[j]['word']})" for j in map(str, c.entry.get("job") or []) if j in have]
    return ["## Tasks of the job for this chapter\nPeople are paid to do these: each task gets a practice the reader does, in an exercise, a '::: real' part or the lab. Naming it is not enough. "
            "Mark the block that does it: '::: q build e4 like=EXAMPLE job=J1' or '::: real job=J1 Title'. A reader who sees only the marked parts and the exercises will judge whether the whole task is done there. "
            "kind run: the reader does it on their machine. sample: they work on a real output or form that is printed for them. hands: they plan it, choose, or check it on paper, and are told what the hands would do.\n" + "\n".join(rows)] if rows else []


def prove(book, c):
    """For a reader who sees only what the reader of the book does."""
    have, text = flow.jobs(book), flow.practices(c)
    blocks = {j: "\n".join(b.text for p in [*c.section_files(), *(c.path(f) for f in ("exercises.md", "lab.md") if os.path.exists(c.path(f)))] for b in parse(p).blocks if j in flow.marks(b)) for j in have}
    asked, beliefs = flow.to_prove(book, c), list(hard.of(book, c, "deep"))
    dry = [f"{j}: the words that belong to this task ({have[j]['word']}) stand in no exercise for it. That may be right, or a sign that it is missing." for j in asked if not any(w.strip().lower() in blocks[j].lower() for w in have[j]["word"].split(","))]
    return "\n\n".join([
        f"# Your step\nSTEP PROOF: below is everything the reader does in one chapter of a study book. " + ("Somebody claims that the tasks from a job, listed here, are practised there. Some claims may be wrong. " if asked else "") + f"Write {os.path.abspath(c.path('proof.yaml'))}.",
        *([] if not asked else ["For each task decide from the exercises alone:\n- yes: a reader who completes the named exercise or step has done this whole task themselves, with a result that can be checked\n- partly: they do a real part of it, and a part is missing\n- no: it is only named, or not there\n"
        "A word that appears in the text is not practice. Judge what the reader has to do. A task of kind 'sample' may be done on a real output that is printed there, one of kind 'hands' by planning, choosing or checking on paper."]),
        "## The file\n```yaml\n" + "\n".join(f'{j}: {{answer: "yes, partly or no", where: "exercise or step, or empty", why: "at most 15 words"}}' for j in asked)
        + ("\n" if asked and beliefs else "") + "\n".join(f'{h}: {{answer: "yes, partly or no", where: "exercise or step, or empty", holder: "what a believer answers there", right: "what is right", why: "at most 15 words"}}' for h in beliefs) + "\n```",
        *(["## The tasks\n" + "\n".join(f"- {j}: {have[j]['task']} (kind: {have[j]['kind']})" for j in asked)] if asked else []), *([hard.questions(book, c)] if beliefs else []), *(["## Look twice\n" + "\n".join(dry)] if dry else []), "## What the reader does\n\n" + text])


def idle(book, c):
    """The exercises again, for tasks that nobody practises in them."""
    said, have = flow.proof(book, c)[0] or {}, flow.jobs(book)
    rows = [f"- {j}: {have[j]['task']} (kind: {have[j]['kind']}). The reader of the exercises says: {(said.get(j) or {}).get('why')}" for j in map(str, c.entry.get("job") or []) if (said.get(j) or {}).get("answer") == "no"]
    rows += [f"- {h}: no question catches the false belief {r['belief']}. The reader of the exercises says: {said[h].get('why')}. Change one question so that somebody with this belief gives another answer than is right, and sees it. Mark it hard={h}." for h, r in hard.of(book, c, "deep").items() if (said.get(h) or {}).get("answer") == "no"]
    return "\n\n".join([f"# Your step\nSTEP PROOF: a reader who saw only the exercises of chapter {c.id}, '{c.title}', found no practice of these tasks:\n" + "\n".join(rows),
                        f"Read {os.path.abspath(c.path('exercises.md'))}. Change one exercise, or replace the weakest one, so that the reader does the whole task there and can check the result. Use only what the chapter has taught. Do not add length: the page limit and the number of exercises stay. Keep the mark job=ID on it. "
                        f"If an exercise does practise the whole task and that reader is wrong, leave it as it is and write {os.path.abspath(c.path('proof-kept.yaml'))} with one line for each such task: 'J1: which exercise does it, and how the result is checked'. The user will see both views.",
                        *kept(c), "## The gate\n" + CHECKS, "## Format\n" + BASIC])


def begun(book, c):
    """What an earlier planner left, and what is wrong with it."""
    there = [f for f in ("plan.md", "tree.md", "terms.yaml", "chapter.yaml") if os.path.exists(c.path(f))]
    if not there:
        return ""
    import saved
    return f"\n\nAlready there: {', '.join(there)}. Read them and go on from them.\n" + "\n".join(saved.plan_faults(book, c))


def part_of_syllabus(c):
    """What syllabus.md says about this chapter, and the rules it gives for the project."""
    p = os.path.join(c.book.dir, "syllabus.md")
    if not os.path.exists(p):
        return ""
    with open(p, encoding="utf-8") as f:
        parts = re.split(r"(?=^##? )", f.read(), flags=re.M)
    return "\n".join(x.strip() for x in parts if x.startswith(f"## {c.id}") or re.match(r"## Rules", x))


def so_far(c):
    """The project as the chapters before this one left it. New work continues these files, with the same names and results."""
    files = gate.from_before(c)
    if not files:
        return "## Files from earlier chapters\nNone."
    last = [k for n in c.entry.get("needs") or [] for k in runner.saved_files(c.book.chapter(n).section_files())]
    named = " ".join(map(str, c.entry.values())) + part_of_syllabus(c)
    whole = "\n".join(f"### {k}, as it stands now\n```\n{files[k].strip()[:6000]}\n```" for k in last if k in named)
    return ("## Files from earlier chapters\nThe reader has them, and programs here can import or open them; the page offers them for download. Continue the project from its latest state.\n"
            + "All: " + ", ".join(files) + "\n" + whole[:9000])


def digest(c):
    """What a chapter taught, without the chapter: headings, definitions, worked examples, keeps, and what was asked."""
    out = []
    for p in c.section_files():
        doc = parse(p)
        out.append(f"### {os.path.basename(p)}: {doc.title()}\nParts: " + "; ".join(l[3:] for l in doc.lines if l.startswith("## ")))
        for b in doc.blocks:
            if b.kind in ("define", "keep", "example"):
                out.append(f"[{b.kind} {' '.join(b.args)}] " + re.sub(r"\n{2,}", "\n", b.text.strip()))
            elif b.kind == "q":
                out.append(f"[asked: {' '.join(b.args)}] " + " ".join(b.text.split())[:160])
    return "\n".join(out)


def taught(book, c):
    """The first part of the briefing for exercises and lab: the chapter in short."""
    read = lambda p: open(p, encoding="utf-8").read().strip() if os.path.exists(p) else ""
    files = {**gate.from_before(c), **runner.saved_files(c.section_files())}
    return "\n\n".join([f"# The chapter this step belongs to\nChapter {c.id}, '{c.title}', of {book.title}.", standard(), "## Format\n" + BASIC, "## The gate\n" + CHECKS, "## chapter.yaml\n" + read(c.path("chapter.yaml")),
                        "## The project\n" + str(book.meta.get("thread", "")) + "\nThis chapter adds: " + str(c.entry.get("thread", "")), "## What the chapter taught\n" + digest(c), "## What the reader knows (use nothing else)\n" + flow.known(book, c.id, 99),
                        "## Programs and data the reader has\n" + "\n".join(f"{k}: {len(v.splitlines())} lines" for k, v in files.items()),
                        "## The finished program of the chapter\n" + split_plan(read(c.path("plan.md")), flow.planned_sections(c))[0][:9000]])


def practice(book, c, what):
    import saved
    path = c.path(what + ".md")
    return f"# Your step\nSTEP PRACTICE: write {os.path.abspath(path)}, and nothing else." + state(c, path) + "\n\n" + "\n\n".join([*tasks(book, c), *hard.briefing(book, c), *kept(c)]) + "\n\n" + rules("practice", what + ".md") + "".join("\n\n" + x for x in (sizes(book, "exercises", c) if what == "exercises" else [])) + ("" if what == "exercises" else f"\n\n## {os.path.abspath(c.path('labfiles.txt'))}\n{saved.LAB}\nSave it before lab.md, so that you can quote what the programs really print.")


def fading(book, c):
    """Ideas of earlier books and chapters that this reader is about to forget: worth a recall."""
    note = reader.fading_note(os.path.dirname(os.path.dirname(book.dir)), book, c)
    return [note] if note else []


def sizes(book, what="section", c=None):
    """The limits of this book, for sections or for exercises."""
    if not format2.on(book):
        return []
    lim, small = format2.limits(book, c), format2.size(book) == "small"
    paged = book.meta.get("pages")
    if what == "exercises":
        return [f"## How much\nAt least {lim['exercises']} exercises in all, {lim['mixed']} of them under '## Mixed problems' at the end." + (f" The chapter may have {paged} pages on paper, so all questions together may have about {lim['practice']} words (answers are printed apart)." if paged else "")]
    return [f"## The size of a section\nAt most {lim['words']} words on the first way through (code, questions and folds not counted; aim at three quarters of that), {lim['predict']} or more predictions, {lim['asked']} or more questions."
            + (" This is a small chapter: 'why', 'inside', 'craft' and 'real' are needed once in the chapter, so only where the plan puts them." if small else "")
            + (f" The chapter may have {paged} pages on paper. For that, everything in one section that is not folded, questions, code and tables included, may have about {lim['section']} words, with two or three figures. Folds and answers do not reach the paper: depth goes there." if paged else "")]


def split_plan(text, names):
    """plan.md as (what every section must fit into, {section: its own part}). A short plan is shared whole."""
    if len(text) < 9000:
        return text, {}
    head, *parts = re.split(r"(?=^## )", text, flags=re.M)
    own = {}
    for p in parts:
        for name in names:
            number, word = name.split("-", 1)
            if re.match(rf"## .*(\b{number}\b|\bsection {int(number)}\b|{re.escape(word)})", p.split("\n")[0], re.I) and not re.search(r"\b(finished|final|whole|end)\b", p.split("\n")[0], re.I):
                own[name] = own.get(name, "") + p
                break
        else:
            head += p
    return head[:20000], own


def rules(stage, *parts):
    """A stage's file, or only some of its parts, without how to run the gate: the agents have no shell, and saving does it."""
    with open(os.path.join(STAGES, stage + ".md"), encoding="utf-8") as f:
        text = f.read().strip()
    text = "\n\n".join(part(text, p) for p in parts) if parts else re.sub(r"^## Finish\n.*?(?=^## |\Z)", "", text, flags=re.M | re.S)
    return re.sub(r"^Finish with `us gate.*\n?", "", text, flags=re.M).strip()


def shared(book, c):
    """The first part of every writer's briefing: nothing in it depends on the section."""
    with open(c.path("tree.md"), encoding="utf-8") as f:
        tree = f.read()
    out = ["# What holds for every section of this chapter", f"Book: {book.title}. Chapter: {c.title}. The project: {book.meta.get('thread', '')} This chapter adds: {c.entry.get('thread', '')}",
           rules("compose"), rules("practice", "After every section"), *sizes(book, c=c), standard(True), "## Format\n" + formats(tree), "## The gate\n" + CHECKS, *hard.briefing(book, c)]
    if os.path.exists(c.path("plan.md")):
        with open(c.path("plan.md"), encoding="utf-8") as f:
            out.append("## Where the chapter ends (every piece you write must fit into this unchanged)\n" + split_plan(f.read().strip(), flow.planned_sections(c))[0].strip())
    out.append("## What the reader knew before this chapter\n" + (", ".join(first(t) for x in book.chapters[: book.chapters.index(c)] for t in x.terms.values()) or "nothing. Every technical word is new."))
    files = gate.from_before(c)
    if files:
        out.append("## Files from earlier chapters (import or open them by name; say in the text which chapter they come from)\n" + "\n".join(
            f"{fn}: " + "; ".join(l for l in body.splitlines() if re.match(r"^(def |class |[A-Z_]+ = )", l))[:400] for fn, body in files.items()))
    notes = os.path.join(os.path.dirname(os.path.dirname(book.dir)), "mistakes.md")
    if os.path.exists(notes):
        with open(notes, encoding="utf-8") as f:
            out.append("## Mistakes to avoid\n" + f.read().strip())
    return "\n\n".join(out)


def first(t):
    code = " ".join(map(str, (t.get("code") or []) + (t.get("tex") or [])))
    return str(t.get("name", "")) + (f" [{code}]" if code else "")


def state(c, path):
    """Why a file that exists is not finished."""
    if not os.path.exists(path):
        return ""
    errors = gate.check_section(c.book, c, path)
    return "\n\nThe file exists and has not passed. Read it and mend it; do not start again.\n" + (gate.report(os.path.basename(path), errors, 25) if errors else "The checks find nothing now: save it once more, with one small improvement, to record the pass.")


def packet(book, c, plan, i, name, path):
    """The second part: this section."""
    with open(c.path("tree.md"), encoding="utf-8") as f:
        tree = f.read()
    mine = {k: t for k, t in c.terms.items() if t.get("at", i) == i}
    before = [t for t in c.terms.values() if t.get("at", 99) < i]
    out = [f"# Your section\nWRITE section {i} of {len(plan)} to {os.path.abspath(path)}" + state(c, path), "## Plan for this section\n" + part(tree, name)]
    if os.path.exists(c.path("plan.md")):
        with open(c.path("plan.md"), encoding="utf-8") as f:
            own = split_plan(f.read().strip(), plan)[1].get(name)
        if own:
            out.append("## Its programs, from the plan\n" + own.strip())
    out += fading(book, c)
    if i < len(plan):
        out.append("Next comes: " + (re.search(rf"^## ({re.escape(plan[i])}.*)$", tree, re.M) or [0, plan[i]])[1])
    out.append("## Terms this section defines\n" + (yaml.safe_dump(mine, allow_unicode=True, sort_keys=False, default_flow_style=None, width=200).strip() or "none")
               + f"\nNeed another? Add it to {os.path.abspath(c.path('terms.yaml'))}, or use everyday words.")
    out.append("## What earlier sections of this chapter explained\n" + (", ".join(map(first, before)) or "nothing yet."))
    written = {b.args[0] for p in c.section_files() if p != path for b in parse(p).blocks if b.kind == "example" and b.args}
    open_ = [f"{a['example']} ({a.get('name', '')})" for a in c.meta.get("archetypes") or [] if a.get("example") and a["example"] not in written]
    if open_:
        out.append("The exercises count on worked examples with these ids. If yours is one of them, use its id: " + ", ".join(open_))
    if i > 1:
        prev = c.path(plan[i - 2] + ".md")
        shape = [b.kind for b in parse(prev).blocks if b.kind not in ("q", "a", "words", "define", "remind")]
        out.append(f"## How section {i - 1} ended\n" + ending(prev) + f"\nOrder of its parts: {', '.join(shape)}. Use a different order here if the idea allows it.")
        files = runner.saved_files(c.path(p + ".md") for p in plan[: i - 1])
        if files:
            out.append("## Programs saved so far (import from them, do not retype them)")
            for fn, body in files.items():
                lines = [l for l in body.splitlines() if re.match(r"^(def |class |[A-Za-z_]\w* = |from |import )", l)]
                noisy = re.search(r"^(?:print\(|for |while )", body, re.M)
                out.append(f"{fn}: " + "; ".join(dict.fromkeys(lines))[:500] + (" (shows output when imported: put what you need into tools.py instead)" if noisy else ""))
    return "\n\n".join(out)


def passages(c, marks):
    """marks: {file: [(line, text)]} -> each marked place with its surroundings, so that nobody has to read the whole chapter again."""
    out = []
    for name, rows in marks.items():
        path = c.path(name)
        if not os.path.exists(path):
            path = os.path.join(c.book.dir, "labs", c.id, os.path.basename(name))
        out.append(f"### {os.path.abspath(path)}")
        doc = parse(path) if path.endswith(".md") and os.path.exists(path) else None
        spans = []
        for n, text in sorted(rows):
            if doc and 0 < n <= len(doc.lines):
                a, b = max(1, n - 6), min(len(doc.lines), n + 6)
                for x in [*doc.blocks, *doc.fences]:  # never half a box or half a program
                    if x.line <= b and x.end >= a and x.end - x.line < 60:
                        a, b = min(a, x.line), max(b, x.end)
                if spans and a <= spans[-1][1] + 3:
                    spans[-1] = [spans[-1][0], max(b, spans[-1][1]), spans[-1][2] + [text]]
                else:
                    spans.append([a, b, [text]])
            else:
                out.append(text + "\n(No place is named: read the file.)")
        for a, b, texts in spans:
            out.append("\n".join(texts) + f"\n~~~~ lines {a} to {b}\n" + "\n".join(doc.lines[a - 1:b]) + "\n~~~~")
    return "\n\n".join(out)


def mending(book, c):
    marks = {}
    with open(c.path("flaws.md"), encoding="utf-8") as f:
        for i, l in enumerate((l for l in f if l.startswith("- [")), 1):
            m = re.match(r"- \[ \] +([\w./-]+?)(?::(\d+)\S*)? +(.+)", l)
            if m:
                marks.setdefault(os.path.basename(m[1]), []).append((int(m[2] or 0), f"FLAW {i}, line {m[2] or '?'}: {m[3]}"))
    return "\n\n".join([f"STEP REVIEW: mend the open flaws of chapter {c.id}, '{c.title}', of {book.title}.",
                        "The passages stand below exactly as they are in the files; edit them directly. Read more of a file only where a passage is not enough. Settle a DOUBT by working it out or by a small program in the file, never by rewording it. "
                        "Look for the same flaw elsewhere in the chapter if the flaw is of that kind. Send all edits of a file in one message.\n"
                        f"At the end write {os.path.abspath(c.path('mended.txt'))}, one line for each flaw: its number, then 'fixed in 01-name.md \"exact words that now stand there\": what you did', or 'cut: what is gone', or 'no flaw: why'. That ticks flaws.md; do not edit flaws.md. The words you name are kept from now on, so name those that carry the explanation.",
                        "## Room\nWhat you add must fit from the start; nobody shortens it afterwards. Put something weaker out for it, or fold it.\n" + "\n".join(room(book, c)),
                        "## Format\n" + BASIC, "## The gate\n" + CHECKS, "## What the reader knows\n" + flow.known(book, c.id, 99), "## The flaws\n" + passages(c, marks)])


def room(book, c):
    """How full every file is, before anything is added."""
    out = []
    if not format2.on(book):
        return ["This book has no fixed lengths. Add no more than the flaw needs."]
    lim, small = format2.limits(book, c), format2.small(book)
    for p in [*c.section_files(), c.path("exercises.md")]:
        if os.path.exists(p):
            doc, name = parse(p), os.path.basename(p)
            row = f"- {name}: "
            if name != "exercises.md":
                shut = sum(b.kind in format2.FOLDED or format2.rare(b) for b in doc.blocks)
                row += f"{format2.open_words(doc, False)} words on the first way through, {int(lim['words'] * 1.1)} at most" + (f"; {shut} folds, {2 if int(book.meta.get('pages') or 0) >= 20 else 1} at most" if small else "")
            if book.meta.get("pages"):
                row += ("; " if not row.endswith(": ") else "") + f"{format2.paper_words(doc)} words on paper, about {lim['practice'] if name == 'exercises.md' else lim['section']} is its share (folds and answers do not count)"
            out.append(row)
    return out


def repair(book, c, bad):
    marks = {k: [(n, f"{code}, line {n}: {msg}") for n, code, msg in v] for k, v in bad.items() if k != "chapter" and v}
    ids = [f"{os.path.basename(p)}: {b.args[0]}" for p in c.section_files() for b in parse(p).blocks if b.kind == "example" and b.args]
    return "\n\n".join([f"STEP REPAIR: mend what the gate reports about chapter {c.id}, '{c.title}', of {book.title}. Change nothing else. Send all edits in one message.", *kept(c),
                        "## The chapter as a whole\n" + ("\n".join(m for _, _, m in bad.get("chapter") or []) or "no report"),
                        "Ids of the worked examples in the sections: " + ", ".join(ids) + f"\n\n## {os.path.abspath(c.path('chapter.yaml'))}\n" + yaml.safe_dump(c.meta, allow_unicode=True, sort_keys=False, width=200),
                        "## Format\n" + BASIC, "## The gate\n" + CHECKS, "## The places\n" + passages(c, marks)])


def review(book, c):
    files = [*c.section_files(), *(c.path(f) for f in ("exercises.md", "lab.md"))]
    return (f"STEP REVIEW: read chapter {c.id}, '{c.title}', and write your list to {os.path.abspath(c.path('flaws.md'))}.\nRead these files whole, in this order, several in one message:\n" + "\n".join(map(os.path.abspath, files))
            + ("\n\nThis is a small chapter, read in one evening. Write down at most ten flaws: the places where a reader would stop, get lost, be bored or learn something wrong, worst first. Two of them may be 'cut this: ...'. Leave the rest unsaid."
               + (f"\nThe reader's wish was: {str(book.meta['wish']).strip()}\nSay so if a part of it is missing, folded away or thin." if book.meta.get("wish") else "") if format2.small(book) else "")
            + hard.for_review(book, c) + "\n\n" + flow.known(book, c.id, 1))


def improve(book, c):
    import sheet
    return "\n\n".join([f"STEP CHEATSHEET: two drafts, made by a script from the chapter's own words, wait for a human hand. Chapter {c.id}, '{c.title}', of {book.title}.",
                        f"""1. Read {os.path.abspath(c.path('cheatsheet.md'))}. Someone who never read the chapter should get a sound idea of it, and someone who did should be able to work from it. Improve it with edits, not by writing it again:
   - shorten each definition to one sentence, and join what is said twice
   - where two things are easily confused, put a small table: which one, when
   - add what is missing to use the ideas at work: a form, a command, the first thing to look at when it fails
   - add one small figure if it carries the main idea; at most {'450' if format2.small(book) else '1,900'} words in all
   - take out rows and programs nobody would look up. Keep the examples that run
2. Read {os.path.abspath(c.path('cards.yaml'))}. Each card is [question, answer, {{terms: [...]}}]; keep the third part. At most {sheet.CARDS} cards.
   - one question, one fact; an answer of one or two sentences
   - turn 'which one line should stay with you?' into a question whose answer is that line
   - turn 'Why does X exist?' into the reason itself: why was it designed so, what breaks without it
   - for 'Which method fits', describe a small case and do not name the method
   - drop a card that only tests a word, a spelling or history
Send all edits in one message. The answer to your save holds the report of the gate.""",
                        "## Format\n" + BASIC, "## What the reader knows (use nothing else)\n" + flow.known(book, c.id, 99)])


def author(book, c):
    """Everything for the one author of a small chapter."""
    lim = format2.limits(book, c)
    read = lambda p: open(p, encoding="utf-8").read().strip() if os.path.exists(p) else ""
    there = [f for f in sorted(os.listdir(c.dir)) if f.endswith((".md", ".yaml"))] if os.path.isdir(c.dir) else []
    paged = book.meta.get("pages")
    size = (f"The chapter may have {paged} pages on paper: about {(lim['section'] * 4 + lim['practice'])} words in all that are not folded, tables, code and questions included, answers not. Of these about {lim['practice']} for exercises.md. With three sections and 'Looking deeper' that is about {lim['section']} words each, and at most {lim['words']} of running text ({int(lim['words'] * 1.2)} in 'Looking deeper'). Two or three figures a section, no more."
            if paged else f"At most {lim['words']} words of running text in a section, questions, code and the fold not counted.")
    return "\n\n".join([f"# Your step\nWRITE the chapter {c.id}, '{c.title}', of {book.title}, into {os.path.abspath(c.dir)}/"
                        + (f"\nAlready there from an earlier try: {', '.join(there)}. Read them and go on from them." if there else ""),
                        "## The reader's wish\n" + (str(book.meta.get("wish") or "").strip() or "See the chapter's entry.") + "\nWhat they know already: " + flow.known(book, c.id), *fading(book, c),
                        "## This chapter\n" + yaml.safe_dump(c.entry, allow_unicode=True, sort_keys=False, width=200).strip(), *tasks(book, c), *hard.briefing(book, c), *refused(book, c), "## Its size\n" + size + f" At least {lim['exercises']} exercises, {lim['mixed']} of them mixed.",
                        rules("small"), rules("compose", "Showing change", "Voice"), "## Format\n" + formats("value movement play scene try steps derive diagram plot trace"), "## The gate\n" + CHECKS, "## Research\n" + notes_only(book, read(os.path.join(book.dir, "research.md")))])


def trim(book, c):
    """Shorten a chapter that is too long on paper, by numbers."""
    lim, pages = format2.limits(book, c), flow.pages(os.path.join(book.dir, "print", c.id + ".pdf"))
    rows = []
    for name in [*flow.planned_sections(c), "exercises", "cheatsheet"]:
        p = c.path(name + ".md")
        if os.path.exists(p):
            now, may = format2.paper_words(parse(p)), lim["practice"] if name == "exercises" else 330 if name == "cheatsheet" else lim["section"]
            may = min(may, int(now * int(book.meta["pages"]) / pages)) if pages > int(book.meta["pages"]) else may  # every file gives its share of what is still too much
            rows.append(f"- {os.path.abspath(p)}: {now} words reach the paper, about {may} may" + (": leave it" if now <= may else ""))
    return (f"# Your step\nSTEP TRIM: chapter {c.id}, '{c.title}', has {pages} pages on paper and may have {book.meta['pages']}.\n" + "\n".join(rows)
            + "\n\nRead each file that is over, then write it again whole, once, at its length. Shorten by choosing, not by squeezing sentences:\n"
            "1. One example, one film, one calculator, one table for each point. The second one that shows the same thing goes.\n"
            "2. What a reader does not need on the first way through goes into '::: inside TITLE' (folded on the page, not printed), in its short form.\n"
            "3. A word that is used once is explained in its sentence, not in a table.\n"
            "4. Keep: the problem, every '::: define', at least one '::: predict' in each section, the worked example, the mistake, the 'complete' question, '::: keep', the mixed problems. Every question that stays must still be answerable from the text.\n"
            "5. A hard spot (marked hard=H1) keeps its pair, its prediction, the paragraph after it and its questions.\n"
            "6. Numbers, names and file names stay the same in all files, and what one section promises another still finds.\n\n"
            + "".join(x + "\n\n" for x in kept(c)) + "## Format\n" + BASIC + "\n\n## The gate\n" + CHECKS)


def job(book, cid=None, draft=True):
    """The next step, if it is one for an agent: (agent, name, shared part, own part). None: the script, Claude or the user has to do it."""
    if cid:
        book.meta["write"] = [book.chapter(cid).id]
    todo = flow.next_step(book).split("\n")
    c = book.now
    if c is None or todo[0] == "STAGE RESEARCH":  # done, the user's turn, or a step that needs the web
        return None
    stage, do = todo[0].split()[-1], todo[1]
    if stage == "STRUCTURE":
        return "planner", "plan", "", plan(book)
    if stage == "COMPOSE" and "section" in do:
        name = do.split(": ")[-1]
        names = flow.planned_sections(c)
        return "writer", name, shared(book, c), packet(book, c, names, names.index(name) + 1, name, c.path(name + ".md"))
    if stage == "PRACTICE":
        return "finisher", "lab" if "lab.md" in do else "exercises", taught(book, c), practice(book, c, "lab" if "lab.md" in do else "exercises")
    if stage == "REVIEW" and os.path.exists(c.path("flaws.md")):
        return "finisher", "mending", "", mending(book, c)
    if stage in ("REVIEW", "COMPOSE"):
        bad = {k: v for k, v in gate.check_chapter(book, c).items() if v}
        return ("finisher", "repair", "", repair(book, c, bad)) if bad else ("reviewer", "review", "", review(book, c))
    if stage == "SMALL":
        return "author", "chapter", "", author(book, c)
    if stage == "PROOF":
        return ("prover", "proof", "", prove(book, c)) if "proof.yaml" in do else ("finisher", "proof mending", "", idle(book, c))
    if stage == "TRIM":
        return "finisher", "trim", "", trim(book, c)
    if stage == "CHEATSHEET":
        import sheet
        if draft:
            sheet.draft(c)
        return "finisher", "cheat sheet", "", improve(book, c)


def whole(book, cid=None):
    """Both parts together, for an agent that gets its briefing as one file."""
    j = job(book, cid)
    if not j:
        raise BookError(f"the next step of {book.slug} has no briefing:\n{flow.next_step(book)}")
    return "\n\n".join(p for p in j[2:] if p)


def hand_out(book):
    """What 'us next' prints. If the step is one for an agent, its briefing is waiting in the file that the text names."""
    todo = flow.next_step(book)
    j = job(book) if "\nHOW   " in todo or todo.startswith("STAGE COMPOSE") else None
    if not j:
        return todo
    with open(os.path.join(book.dir, ".brief.txt"), "w", encoding="utf-8") as f:
        f.write("\n\n".join(p for p in j[2:] if p) + "\n")
    return flow.fresh("REPAIR", f"mend what the gate reports about chapter {book.now.id}", book) if j[1] == "repair" else todo
