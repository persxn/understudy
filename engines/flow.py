"""Which step comes next, worked out from the files on disk, so the order cannot drift."""
import hashlib
import os
import re

import yaml

from book import Book, load_yaml

US = "sh " + os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "us")

BOOK = """title: {title}
subtitle: ""          # one line: who it takes from where to where
format: 2             # the reader predicts before looking, rare things are folded, problems are mixed: 'us help format2'
# size: small         # a short chapter: two to four sections, no lab
# pages: 12           # the most pages a chapter may have on paper
wish: ""              # what the reader asked for, in their own words
approved: false       # set to true only when the user has approved the syllabus
thread: ""            # the one working thing the reader builds through the whole book
writer: opus          # who writes the sections: opus scored about a point higher in our tests, sonnet costs less
jobs: true            # every task of '## Job' in research.md has a chapter that practises it, or stands under left_out
hard_spots: true      # every topic of '## Hard spots' in research.md is cleared up in a chapter
left_out: {{}}          # J7: "the reason the user will read"
chapters: []
# - id: 01-name       folder name
#   title: Chapter title
#   needs: []         ids of the chapters a reader truly cannot skip
#   can: [what the reader can do afterwards]
#   covers: [topics]
#   job: [J1, J4]     tasks of '## Job' that the reader practises here
#   hard: [H1, H5]    topics of '## Hard spots' that are first needed here
#   craft: [short forms, lesser-known tools and professional habits, each where the reader can first use it]
#   notes: [headings in research.md that support it]
#   thread: what this chapter adds to the working thing
"""


def new(slug, title):
    d = os.path.join("books", slug)
    if os.path.exists(os.path.join(d, "book.yaml")):
        return f"{d} already exists. Continue it with 'us next {slug}'."
    os.makedirs(os.path.join(d, "chapters"), exist_ok=True)
    with open(os.path.join(d, "book.yaml"), "w", encoding="utf-8") as f:
        f.write(BOOK.format(title=yaml.safe_dump(title, allow_unicode=True).split("\n")[0]))
    return f"made {d}/book.yaml\n" + next_step(Book(d))


def known(book, cid, upto=None):
    import gate
    from book import parse
    out = []
    for c in book.chapters:
        if c.id == cid:
            files = c.section_files()[: (upto - 1) if upto else None]
            ids = set()
            for p in files:
                ids |= set(gate.definitions(parse(p), c.terms))
            out += [t.get("name", k) for k, t in c.terms.items() if k in ids]
            break
        out += [t.get("name", k) for k, t in c.terms.items()]
    return "The reader has met: " + (", ".join(out) if out else "nothing yet. Every technical word, symbol and command is new.")


def planned_sections(chapter):
    """Section file names from tree.md: lines such as '## 01-name: what it teaches'."""
    p = chapter.path("tree.md")
    if not os.path.exists(p):
        return []
    with open(p, encoding="utf-8") as f:
        return re.findall(r"^## (\d\d-[\w-]+)", f.read(), re.M)


def pages(pdf):
    try:
        from pypdf import PdfReader
        return len(PdfReader(pdf).pages)
    except Exception:  # no PDF yet, or no reader for it: then nothing is measured
        return 0


def trimming(book, c, rel):
    """The step that shortens a chapter, if its last PDF is up to date and over the page limit."""
    pdf = os.path.join(book.dir, "print", c.id + ".pdf")
    if not book.meta.get("pages") or not os.path.exists(pdf) or os.path.getmtime(pdf) < max(os.path.getmtime(c.path(f)) for f in os.listdir(c.dir) if f.endswith(".md")):
        return ""
    n = pages(pdf)
    return fresh("TRIM", f"shorten {rel(c.dir)}: it has {n} pages on paper and may have {book.meta['pages']}", book) if n > int(book.meta["pages"]) else ""


def step(stage, do, read, write, slug, extra=""):
    return (f"STAGE {stage}\nDO    {do}\nREAD  stages/{stage.lower()}.md; {'; '.join(read) or 'nothing else'}\nWRITE {write}" + (f"\n{extra}" if extra else "")
            + f"\nTHEN  run 'us next {slug}' again")


def teachers(book):
    """What is still missing from the '## Teachers' part of research.md, or ''. teachers.md, beside standard.md, says how it is made."""
    p = os.path.join(book.dir, "research.md")
    text = open(p, encoding="utf-8").read() if os.path.exists(p) else ""
    m = re.search(r"^## Teachers\b.*?(?=^## |\Z)", text, re.M | re.S)
    if not m:
        return "there is no '## Teachers' part: find skills and MCP servers for this subject and work out what they can teach"
    rows = [[c.strip() for c in l.strip().strip("|").split("|")] for l in m[0].splitlines() if re.match(r"^\|\s*`?(skill|mcp|guide)\b", l, re.I)]
    kinds = {re.match(r"`?(\w+)", r[0])[1].lower() for r in rows}
    if len(rows) < 6:
        return f"{len(rows)} habits in the table of '## Teachers' are too few: at least six rows that begin with skill, MCP or guide"
    if any(len(r) != 6 or not all(r) for r in rows):
        return "every row of '## Teachers' has six filled columns: teacher, licence and link, habit, mistake it prevents, chapter, how the reader proves it"
    if "skill" not in kinds:
        return "no skill among the teachers. Look here and on the web for one a professional of this field would use"
    if not kinds & {"mcp", "guide"}:
        return "no MCP server among the teachers, and no official guide in its place"
    if not re.search(r"\b(looked|searched)\b", m[0], re.I):
        return "'## Teachers' does not say where you looked"
    return ""


def part(book, name):
    p = os.path.join(book.dir, "research.md")
    text = open(p, encoding="utf-8").read() if os.path.exists(p) else ""
    m = re.search(rf"^## {name}\b.*?(?=^## |\Z)", text, re.M | re.S)
    return m[0] if m else ""


def _job_rows(book):
    return [[c.strip() for c in l.strip().strip("|").split("|")] for l in part(book, "Job").splitlines() if re.match(r"^\|\s*J\d+\s*\|", l)]


def jobs(book):
    """The tasks of the job from '## Job' in research.md: {J1: {task, sources, word, kind}}. Empty for books made before this rule."""
    return {r[0]: dict(zip(("task", "sources", "word", "kind"), r[1:])) for r in _job_rows(book) if len(r) == 5} if book.meta.get("jobs") else {}


KINDS = ("run", "sample", "hands")


def jobs_missing(book):
    """What is still wrong with '## Job', or ''. stages/research.md says how it is made."""
    if not book.meta.get("jobs"):
        return ""
    if not part(book, "Job"):
        return "there is no '## Job' part: a table of the tasks that people who work with this subject are paid to do"
    import format2
    rows, (low, high) = _job_rows(book), (5, 12) if format2.size(book) == "small" else (15, 25)
    ids = [r[0] for r in rows]
    if len(rows) < low:
        return f"{len(rows)} tasks are too few in '## Job': {low} to {high}, in rows that begin with J1, J2 ..."
    if len(rows) > high:
        return f"{len(rows)} tasks are too many in '## Job': {low} to {high}. Join small ones; a task is something a person is asked to do"
    for r in rows:
        if ids.count(r[0]) > 1:
            return f"{r[0]} stands twice in '## Job'"
        if len(r) != 5 or not all(r):
            return f"{r[0]} has an empty column, or not five: id, task, sources, word, kind"
        if r[4] not in KINDS:
            return f"{r[0]} is of kind '{r[4]}'. Use run (can be tried here), sample (shown from the maker's documentation) or hands (needs a thing in the hand)"
    if not re.search(r"\b(looked|searched)\b", part(book, "Job"), re.I):
        return "'## Job' does not say where you looked, and what could not be found"
    return ""


def jobs_unplaced(book):
    """Tasks without a chapter and without a reason, and names that are no task. '' if every task has its place."""
    have, out = jobs(book), []
    if not have:
        return ""
    placed = {str(j) for c in book.chapters for j in c.entry.get("job") or []}
    left = {str(k): str(v or "").strip() for k, v in (book.meta.get("left_out") or {}).items() if str(k).startswith("J")}
    free = [f"{j} ({t['task']})" for j, t in have.items() if j not in placed and not left.get(j)]
    if free:
        out.append(f"no chapter practises {'; '.join(free)}. Add each to the 'job:' list of the chapter whose exercises will practise it, or to 'left_out:' with the reason the user will read")
    out += [f"{j} is no task of '## Job'" for j in sorted((placed | set(left)) - set(have))]
    out += [f"{j} has a chapter and is left out; one of the two" for j in sorted(placed & {k for k, v in left.items() if v})]
    return ". ".join(out)


def jobs_left_out(book):
    """For the user: how many tasks the book practises, and which it leaves out and why."""
    have, left = jobs(book), book.meta.get("left_out") or {}
    if not have:
        return ""
    lines = "".join(f"\n      - {have[str(j)]['task']}: {why}" for j, why in left.items() if str(j) in have)
    return f"\nTELL  the user: the book is planned to practise {len(have) - lines.count(chr(10))} of the {len(have)} tasks that its own research listed. The real job has more" + (". It leaves out:" + lines + "\n      Ask whether one of these matters to them." if lines else ".")


def marks(block):
    """The tasks a block says it practises: job=J1 or job=J1,J4."""
    return [j.strip() for j in block.opts.get("job", "").split(",") if j.strip()] if block.kind in ("q", "real") else []


def practices(c):
    """What a reader does in this chapter, without the marks: all exercises, the lab, and the marked questions and real parts of the sections."""
    from book import parse
    out = []
    marks = lambda b: b.kind in ("q", "real") and (b.opts.get("job") or b.opts.get("hard"))
    for p in c.section_files():
        doc = parse(p)
        ids = {b.args[1] for b in doc.blocks if marks(b) and b.kind == "q" and len(b.args) > 1}
        mine = [b for b in doc.blocks if marks(b) or b.kind == "a" and b.args and b.args[0] in ids]
        if mine:
            out.append(f"## From the section '{doc.title()}'\n\n" + "\n\n".join("\n".join(doc.lines[b.line - 1:b.end]) for b in mine))
    for name in ("exercises.md", "lab.md"):
        if os.path.exists(c.path(name)):
            with open(c.path(name), encoding="utf-8") as f:
                out.append(f.read().strip())
    return re.sub(r"^(:::.*?)[ \t]+(?:job|hard)=(?:\"[^\"]*\"|\S+)", r"\1", re.sub(r"^(:::.*?)[ \t]+(?:job|hard)=(?:\"[^\"]*\"|\S+)", r"\1", "\n\n".join(out), flags=re.M), flags=re.M)


def to_prove(book, c):
    """The tasks the prover is asked about, in mixed order: those of this chapter, and up to two that it does not claim."""
    have = jobs(book)
    mine = [j for j in map(str, c.entry.get("job") or []) if j in have]
    mix = lambda j: hashlib.sha256(f"{c.id} {j} {have[j]['task']}".encode()).hexdigest()
    return sorted(mine + sorted((j for j in have if j not in mine), key=mix)[:2], key=mix) if mine else []


def proof_stamp(book, c):
    import hard
    return hashlib.sha256("\n".join([practices(c), *(jobs(book)[j]["task"] for j in to_prove(book, c)), *(r["belief"] for r in hard.of(book, c, "deep").values())]).encode()).hexdigest()[:16]


def tried(c):
    """'us make' has asked for a mending once. The writer may be right and the prover wrong, so it is not asked again."""
    seen = load_yaml(c.path(".proof.yaml"), {}) or {}
    with open(c.path(".proof.yaml"), "w", encoding="utf-8") as f:
        yaml.safe_dump({**seen, "round": 2}, f)


def taken_in(book, c):
    """proof.yaml saved without the plugin's agents, whose saves are checked by the hook: check it here. -> what is wrong with it"""
    p = c.path("proof.yaml")
    if not os.path.exists(p) or os.stat(p).st_mtime_ns <= int((load_yaml(c.path(".proof.yaml"), {}) or {}).get("saved") or 0):
        return []
    import saved
    return saved.judged(book, c)


def proof(book, c):
    """-> (answers {J1: {answer, where, why}} or None if they are missing or out of date, how often the prover has looked)"""
    seen = load_yaml(c.path(".proof.yaml"), {}) or {}
    fits = seen.get("stamp") == proof_stamp(book, c)
    return (load_yaml(c.path("proof.yaml"), {}) or None) if fits else None, int(seen.get("round") or 0)


def proven(book):
    """For the user, at the end: which tasks of the job the written chapters practise, by the word of a reader who saw only the exercises."""
    have = jobs(book)
    if not have:
        return ""
    todo, best, later, order = book.meta.get("write") or [c.id for c in book.chapters], {}, {}, ("yes", "partly", "no")
    for c in book.chapters:
        said, kept = (proof(book, c)[0] or {}, load_yaml(c.path("proof-kept.yaml"), {}) or {}) if c.id in todo else ({}, {})
        for j in (j for j in map(str, c.entry.get("job") or []) if j in have):
            if c.id not in todo:
                later.setdefault(j, c.title)
                continue
            a = said.get(j) or {"answer": "no", "why": "nobody has looked"}
            why = a["why"] + (f"; the writer holds: {kept[j]}" if a["answer"] != "yes" and kept.get(j) else "")
            if j not in best or order.index(a["answer"]) < order.index(best[j][0]):  # a task may stand in two chapters; the better practice counts
                best[j] = (a["answer"], why)
    yes = [j for j, (a, _) in best.items() if a == "yes"]
    paper = sum(have[j]["kind"] != "run" for j in yes)
    rows = [f"{'partly' if a == 'partly' else 'not practised'}: {have[j]['task']} ({why})" for j, (a, why) in best.items() if a != "yes"]
    rows += [f"not yet written: {have[j]['task']} (chapter {title})" for j, title in later.items() if j not in best]
    rows += [f"left out: {have[str(j)]['task']} ({why})" for j, why in (book.meta.get("left_out") or {}).items() if str(j) in have]
    return (f"\nTELL  the user: the reader does {len(yes)} of the {len(have)} tasks that the research listed; the real job has more" + (f", {paper} of them only on paper or on a printed sample" if paper else "") + "."
            + "".join("\n      - " + r for r in rows) + "\n      Never call this 'job-ready', and promise no job, promotion or exam.")


def told(book):
    """What the user hears when the book is done: tasks of the job, and hard spots."""
    import hard
    todo = book.meta.get("write") or [c.id for c in book.chapters]
    said = hard.told(book, [c for c in book.chapters if c.id in todo], lambda c: proof(book, c)[0])
    jobs_ = proven(book)
    return jobs_ + (said if jobs_ else said.replace("\n      Of", "\nTELL  the user: of", 1))


def fresh(stage, do, book, agent="finisher", model=""):
    """A step for an agent with a short context of its own. In one long conversation these steps cost more than all sections together.
    The agent has no shell, so it cannot ask for its briefing: 'us next' leaves it in a file."""
    return (f"STAGE {stage}\nDO    {do}\nHOW   start the plugin's '{agent}' agent with exactly: Your briefing is {os.path.join(book.dir, '.brief.txt')}. Read all of it, then do that one step.\n"
            + (f"      Give it the model '{model}'. " if model else "      ") + f"Wait for it. Do not read its work yourself. Without agents: do what that file says.\nTHEN  run 'us next {book.slug}' again")


def next_step(book):
    import gate
    import hard
    import sheet
    book.now = None  # the chapter this step belongs to
    rel = lambda p: os.path.relpath(p)
    d, s = book.dir, book.slug
    research, syllabus = os.path.join(d, "research.md"), os.path.join(d, "syllabus.md")
    if not os.path.exists(research):
        return step("RESEARCH", "find out what someone who knows this subject can do", [], rel(research), s)
    with open(research, encoding="utf-8") as f:
        n = len(f.read().split())
    if n < 600 and not book.chapters:
        return step("RESEARCH", f"go on with the research: {n} words of notes are too few to plan from (at least 600). Look for the standard terms, how it works inside, the hard spots and the real work", [rel(research)], rel(research), s)
    lacking = teachers(book)
    find = step("RESEARCH", f"find the teachers of this subject: {lacking}", ["teachers.md (beside standard.md)", rel(research)], f"the part '## Teachers' of {rel(research)}", s)
    if not book.chapters or not os.path.exists(syllabus):
        if lacking:
            return find
        if jobs_missing(book):
            return step("RESEARCH", f"find the tasks of the job: {jobs_missing(book)}", [rel(research)], f"the part '## Job' of {rel(research)}", s)
        if hard.missing(book):
            return step("RESEARCH", f"find what confuses beginners: {hard.missing(book)}", ["hardspots.md (beside standard.md)", rel(research)], f"the part '## Hard spots' of {rel(research)}", s)
        return step("SYLLABUS", "plan the book", [rel(research)], f"{rel(syllabus)} and the chapters in {rel(d)}/book.yaml", s)
    if jobs_missing(book):
        return step("RESEARCH", f"mend the tasks of the job: {jobs_missing(book)}", [rel(research)], f"the part '## Job' of {rel(research)}", s)
    if jobs_unplaced(book):
        return step("SYLLABUS", f"give every task of the job its place: {jobs_unplaced(book)}", [rel(research), rel(syllabus)], f"{rel(d)}/book.yaml, and the chapters it changes in {rel(syllabus)}", s)
    if hard.missing(book):
        return step("RESEARCH", f"mend the hard spots: {hard.missing(book)}", ["hardspots.md (beside standard.md)", rel(research)], f"the part '## Hard spots' of {rel(research)}", s)
    if hard.unplaced(book):
        return step("SYLLABUS", f"give every hard spot its place: {hard.unplaced(book)}", [rel(research), rel(syllabus)], f"{rel(d)}/book.yaml, and the chapters it changes in {rel(syllabus)}", s)
    if not book.meta.get("approved"):
        return f"STAGE APPROVAL\nDO    show the user the chapters, one line each on what the reader can do, and wait for a yes. Then set 'approved: true' in {rel(d)}/book.yaml" + jobs_left_out(book) + hard.announced(book)
    todo = book.meta.get("write") or [c.id for c in book.chapters]
    for c in (c for c in book.chapters if c.id in todo):
        book.now, cd = c, rel(c.dir)
        plan = planned_sections(c)
        import format2
        if format2.small(book) and not (c.terms and plan and c.meta and all(os.path.exists(c.path(n + ".md")) for n in [*plan, "exercises"])):
            if lacking:
                return find
            return fresh("SMALL", f"write the whole chapter {c.id}, '{c.title}'", book, "author", book.meta.get("writer", "opus"))
        if not c.terms or not plan or not c.meta:
            if lacking:  # a book begun before this rule looks for its teachers before the next chapter is planned
                return find
            return fresh("STRUCTURE", f"plan chapter {c.id}, '{c.title}'", book, "planner")
        for i, name in enumerate(plan, 1):
            p = c.path(name + ".md")
            if not os.path.exists(p) or not gate.passed(c, p):
                verb = "write" if not os.path.exists(p) else "finish"
                return fresh("COMPOSE", f"{verb} section {i} of {len(plan)}: {name}", book, "writer", book.meta.get("writer", "opus"))
        small = format2.small(book)
        for name in ("exercises",) if small else ("exercises", "lab"):
            p = c.path(name + ".md")
            if not os.path.exists(p) or not gate.passed(c, p):
                return fresh("PRACTICE", f"write {cd}/{name}.md" + (f" and the files in {rel(d)}/labs/{c.id}/" if name == "lab" else ""), book)
        flaws = c.path("flaws.md")
        if not os.path.exists(flaws):
            return fresh("REVIEW", f"read chapter {c.id} once and write {cd}/flaws.md", book, "reviewer")
        with open(flaws, encoding="utf-8") as f:
            still = [l for l in f if l.startswith("- [ ]")]
        if still:
            return fresh("REVIEW", f"fix the {len(still)} open flaws in {cd}/flaws.md, tick each one, and gate the files you change", book)
        if sheet.is_draft(c) or not load_yaml(c.path("cards.yaml")):
            return fresh("CHEATSHEET", f"improve the drafts {cd}/cheatsheet.md and {cd}/cards.yaml", book)
        too_long = trimming(book, c, rel)
        if too_long:  # known from the last PDF; trimming mends the lengths that the gate would report one by one
            return too_long
        bad = {k: v for k, v in gate.check_chapter(book, c).items() if v}
        if bad:
            return "STAGE COMPOSE\nDO    fix what the chapter gate reports\n" + "\n".join(gate.report(k, v, 12) for k, v in bad.items())
        if to_prove(book, c) or hard.of(book, c, "deep"):
            wrong = taken_in(book, c)
            said, looks = proof(book, c)
            if said is None:
                return fresh("PROOF", ("mend proof.yaml: " + " ".join(wrong) + " Then " if wrong else "") + f"say what the exercises of {c.id} really practise and which false beliefs they catch, and write {cd}/proof.yaml", book, "prover", "sonnet")
            kept = load_yaml(c.path("proof-kept.yaml"), {}) or {}
            idle = [j for j in [*map(str, c.entry.get("job") or []), *hard.of(book, c, "deep")] if (said.get(j) or {}).get("answer") == "no" and not kept.get(j)]
            if idle and looks < 2:  # once; after that the user hears of it
                return fresh("PROOF", f"give the reader a real practice of {', '.join(idle)} in {cd}/exercises.md", book)
    book.now = None
    out = os.path.join(d, "index.html")
    newest = max((os.path.getmtime(os.path.join(r, f)) for r, _, fs in os.walk(d) if os.path.basename(r) != "score" for f in fs if f.endswith((".md", ".yaml"))), default=0)
    if not os.path.exists(out) or os.path.getmtime(out) < newest or not os.path.exists(os.path.join(d, "book.pdf")):
        return f"STAGE BUILD\nDO    us build {s} --pdf, then open the pages and the PDF and look at them"
    import capstone
    return f"DONE  every chapter of '{book.title}' asked for is written, checked and built. Tell the user where it is." + told(book) + capstone.offers(book)
