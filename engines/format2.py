"""Format 2: the reader commits before looking, rare things are folded away, help fades, problems are mixed. 'format: 2' in book.yaml; new books have it.

  ::: predict                    the next output, film or player stays covered until the reader has chosen
  What does the last line show?
  options: [12.5, 3.2] | [12.5, 3.2, 42.3] | an error
  answer: [12.5, 3.2, 42.3], because both names lead to one list.
  :::

  ::: inside Title               folded on the page: 'Go deeper: Title'
  ::: craft rare Title           folded too: a form that is good to know and not needed today
  ::: q complete ID like=EX      the worked example again with new values; the last two steps are left to the reader
  ::: recall from=01-lists       which section it asks about; reach further back than the last one
  exercises.md ends with '## Mixed problems': nothing in it says which method fits

  size: small                    (book.yaml) a short chapter: two to four sections, no lab, fewer required parts
  pages: 12                      (book.yaml) the most pages a chapter may have on paper; answers are a PDF of their own, folds stay on the page
"""
import os
import re

LIMITS = {"normal": {"words": 2400, "predict": 2, "asked": 3, "mixed": 6, "exercises": 8, "cards": 30},
          "small": {"words": 1300, "predict": 1, "asked": 1, "mixed": 3, "exercises": 5, "cards": 12}}
FOLDED = {"inside"}
A_PAGE = 330  # words of a finished chapter on one compact page, figures and boxes included (measured on CSMA/CD)


def limits(book, chapter=None):
    """What this book asks of a section and of the exercises. A page limit is shared out in words."""
    lim = dict(LIMITS[size(book)])
    if book.meta.get("pages"):
        import flow
        n = len(flow.planned_sections(chapter)) if chapter else 0  # 'Looking deeper' counts as one
        room = max(int(book.meta["pages"]) - 2.5, 3) * A_PAGE  # the opening, the cheat sheet and the answers take two pages and a half
        lim["section"] = int(room * .74 / (n or 4))
        lim["practice"] = int(room * .26)
        lim["words"] = min(max(int(lim["section"] * .85), 350), 2400)
    return lim


def paper_words(doc):
    """Words of a file that reach the paper: everything but folds and answers."""
    drop = {n for b in doc.blocks if b.kind == "a" or b.kind in FOLDED or rare(b) for n in range(b.line, b.end + 1)}
    return sum(len(l.split()) for i, l in enumerate(doc.lines, 1) if i not in drop)


def on(book):
    return int(book.meta.get("format") or 1) >= 2


def size(book):
    return "small" if str(book.meta.get("size", "")).lower() == "small" else "normal"


def small(book):
    return on(book) and size(book) == "small"


def rare(b):
    return b.kind == "craft" and b.args[:1] == ["rare"]


def split_predict(text):
    """-> question, options, answer"""
    m = re.match(r"(.*?)\noptions:(.*?)\nanswer:(.*)", "\n" + text.strip("\n"), re.S)
    return (m[1].strip(), [o.strip() for o in m[2].replace("\n", " ").split(" | ") if o.strip()], m[3].strip()) if m else (text, [], "")


def bare(s):
    return re.sub(r"[`*$\"' ]", "", s).lower()


def right(options, answer):
    """Which option the answer begins with; the longest wins, so that '3' does not hide '3.5'."""
    fits = [i for i, o in enumerate(options) if bare(answer).startswith(bare(o))]
    return max(fits, key=lambda i: len(options[i])) if fits else None


def open_words(doc, whole_why):
    """Words a reader meets on the first way through: no code, no questions, nothing folded."""
    from gate import lines_of
    n = 0
    for b in doc.blocks:
        if b.kind == "why" and not whole_why:
            n -= max(0, len(b.text.split()) - 70)  # the page folds what follows the first paragraph
    for _, kind, text, b in lines_of(doc):
        if kind == "prose" and not (b and (b.kind in ("q", "a") or b.kind in FOLDED or rare(b))):
            n += len(re.findall(r"[\w'-]+", text))
    return n


def is_deeper(name):
    return re.fullmatch(r"\d\d-looking-deeper(\.md)?", os.path.basename(str(name))) is not None


def deeper(doc, lim, add):
    """The last section of a small chapter. The lesson is over; here are the questions an expert would ask, answered in full."""
    heads = [i for i, l in enumerate(doc.lines, 1) if l.startswith("## ")]
    parts = [(i, doc.lines[i:j - 1]) for i, j in zip(heads, heads[1:] + [len(doc.lines) + 1])]
    full = 0
    for i, lines in parts:
        n = len(re.findall(r"[\w'-]+", " ".join(lines)))
        full += n >= 90
        if n < 90:
            add(i, "SHALLOW", f"'{doc.lines[i - 1][3:]}' has {n} words. Answer the question completely, with numbers and reasons, or leave it out.")
    if full < 3:
        add(1, "SHALLOW", f"{full} questions answered in full; at least three, each under its own '## ' heading that asks it.")
    if not any(b.kind == "example" for b in doc.blocks):
        add(1, "MISSING", "no '::: example': work one of the deeper questions out in numbers, or in a program.")
    if not any(b.kind == "q" for b in doc.blocks):
        add(1, "MISSING", "no question. End with one that needs two of these answers together.")
    if not re.search(r"\]\(https?://", "\n".join(doc.lines)):
        add(1, "MISSING", "no source. Link the measurement, the standard or the maker's own words where the text uses them.")
    for b in doc.blocks:
        if b.kind in FOLDED or rare(b):
            add(b.line, "FORMAT", "no folds here: whoever reads this section came for the depth.")
    n = open_words(doc, True)
    if n > lim["words"] * 1.35:
        add(1, "RUSHED", f"{n} words; {int(lim['words'] * 1.2)} is the most. Keep the three or four best questions.")


def section(book, chapter, doc, here, add):
    lim, small = limits(book, chapter), size(book) == "small"
    if small and is_deeper(doc.path):
        return deeper(doc, lim, add)
    kinds = [b.kind for b in doc.blocks]
    opening = book.chapters[0].id == chapter.id and not here
    for k, why in (("problem", "Open on the problem this section solves."), ("define", "Give the main idea a Definition block."), ("example", "Work one problem in full."),
                   ("inside", "Show how it works underneath and why it was designed so; the page folds it away."),
                   ("why", "Say why this idea or tool exists: what people did before it, what it replaced, who uses it today, and where it is the wrong choice."),
                   ("real", "Give the reader something to do for real.")):
        if k not in kinds and not (small and k in ("inside", "why", "real") and not (k == "why" and opening)):
            add(1, "MISSING", f"no '::: {k}' block. {why}")
    asked = [b.args[0] for b in doc.blocks if b.kind == "q" and b.args]
    if "complete" not in asked:
        add(1, "MISSING", "no '::: q complete ID like=EXAMPLE': the worked example again with other values, the first steps given and the last two left to the reader.")
    if len(asked) < lim["asked"]:
        add(1, "MISSING", f"{len(asked)} questions; ask at least {lim['asked']}, the last one with no help at all.")
    if not small and "build" not in asked:
        add(1, "MISSING", "no 'build' question: something small made from nothing.")
    told = [b for b in doc.blocks if b.kind == "predict"]
    if len(told) < lim["predict"]:
        add(1, "MISSING", f"{len(told)} '::: predict' blocks; a section needs {lim['predict']}. The reader chooses an answer before the output, film or player below it opens.")
    predictions(doc, add)
    n = open_words(doc, opening)
    if n > lim["words"] * 1.1:  # nobody is sent back for a handful of words
        add(1, "RUSHED", f"the first way through takes {n} words; {lim['words']} is the most before a reader tires. Fold what is not needed today into '::: inside' or '::: craft rare', or leave it out.")
    for b in doc.blocks:
        if b.kind == "recall":
            back = b.opts.get("from", "")
            earlier = {p.rsplit("/", 1)[-1][:-3] for p in chapter.section_files()[:here]}
            if not back or (back not in earlier and back.split("/")[0] not in {c.id for c in book.chapters[: book.chapters.index(chapter)]}):
                add(b.line, "FORMAT", "say which section a recall goes back to: '::: recall from=01-name', or 'from=CHAPTER-ID/01-name' for an earlier chapter.")


def folds(book, doc, terms, add):
    """A fold is an offer: nobody may need it, and there are few."""
    shut = [b for b in doc.blocks if b.kind in FOLDED or rare(b)]
    most = 2 if int(book.meta.get("pages") or 0) >= 20 else 1
    if size(book) == "small" and len(shut) > most:
        add(shut[most].line, "RUSHED", f"{len(shut)} folds in one section of a small chapter; {('one', 'two')[most - 1]} at most. Keep the one a curious reader would open, and leave the others out.")
    from gate import Finder, definitions, lines_of
    where = definitions(doc, terms)
    for tid, n in where.items():
        b = next((b for b in shut if b.line <= n <= b.end), None)
        if not b:
            continue
        find = Finder(tid, terms[tid])
        used = next((i for i, kind, text, o in lines_of(doc) if i > b.end and kind == "prose" and o not in shut and find.re and find.re.search(re.sub(r"`[^`]*`", " ", text))), None)
        if used:
            add(used, "UNDECLARED", f"'{terms[tid].get('name', tid)}' is explained only inside a fold (line {n}), which most readers leave shut. Explain it in the open text, or do without the word here.")


def predictions(doc, add):
    """Every prediction can be settled by the page itself, and by the real output."""
    for b in doc.blocks:
        if b.kind != "predict":
            continue
        ask, options, answer = split_predict(b.text)
        if not answer or not 2 <= len(options) <= 5:
            add(b.line, "FORMAT", "a predict has a question, a line 'options: A | B | C' (two to five, all believable) and a line 'answer: B, because ...'.")
            continue
        r = right(options, answer)
        if r is None:
            add(b.line, "FORMAT", "the answer of a predict begins with one of its options, word for word.")
            continue
        if len(answer.split()) < 5:
            add(b.line, "LOST", "say why, in the answer of the predict, not only which.")
        nxt = next((f for f in doc.fences if f.line > b.end), None)
        between = [l for l in doc.lines[b.end:(nxt.line - 1 if nxt else b.end)] if l.strip()]
        if not nxt or between or nxt.lang in ("python", "bash", "c", "java", "js", "text", "json"):
            add(b.line, "FORMAT", "a predict stands directly before what it covers: the ```output of the program above it, a film, a player or a figure.")
        elif nxt.lang == "output" and nxt.body.strip():
            shown = {bare(x) for l in nxt.body.splitlines() for x in (l, *l.split())} | {bare(nxt.body)}
            wrong = [o for i, o in enumerate(options) if i != r and bare(o) in shown]
            if wrong and bare(options[r]) not in bare(nxt.body):
                add(b.line, "CODE", f"the real output shows '{wrong[0]}', not '{options[r]}'.")


def exercises(book, chapter, doc, add):
    lim = limits(book, chapter)
    qs = [b for b in doc.blocks if b.kind == "q" and len(b.args) > 1]
    if len(qs) < lim["exercises"]:
        add(1, "SHALLOW", f"{len(qs)} exercises; write at least {lim['exercises']}, the mixed ones included.")
    start = next((i for i, l in enumerate(doc.lines, 1) if re.match(r"^## Mixed problems\s*$", l)), None)
    if not start:
        return add(1, "MISSING", "exercises.md ends with '## Mixed problems': the reader must find out which method fits.")
    mixed = [b for b in qs if b.line > start]
    if len(mixed) < lim["mixed"]:
        add(start, "SHALLOW", f"{len(mixed)} mixed problems; at least {lim['mixed']}.")
    for i, l in enumerate(doc.lines[start:], start + 1):
        if l.startswith("#"):
            add(i, "LOST", "a heading among the mixed problems gives the method away. Leave it out.")
    from book import parse
    old = {b.args[0] for c in book.chapters[: book.chapters.index(chapter)] if c.written for p in c.section_files() for b in parse(p).blocks if b.kind == "example" and b.args}
    if old and sum(bool(set(b.opts.get("like", "").split(",")) & old) for b in mixed) < 2:
        add(start, "SHALLOW", "at least two mixed problems need a method of an earlier chapter: like=EXAMPLE of that chapter.")
    names = {str(a.get("name", "")).lower() for a in chapter.meta.get("archetypes") or []} - {""}
    for b in mixed:
        ask = b.text.split("\nhint:")[0].lower()
        for n in names:
            if n in ask:
                add(b.line, "LOST", f"this mixed problem names its own method, '{n}'.")


def chapter(book, c, docs, add):
    """What a small chapter needs once, and every section of a normal one has."""
    if size(book) != "small":
        return
    kinds = {b.kind for d in docs for b in d.blocks}
    if docs and not is_deeper(docs[-1].path):
        add("SHALLOW", "the last section must be NN-looking-deeper.md: three or four questions an expert would ask, answered in full.")
    for k, why in (("real", "something to do with a real tool, or with paper and pencil"), ("craft", "a habit or short form of professionals")):
        if k not in kinds:
            add("MISSING", f"a small chapter still needs one '::: {k}': {why}.")
