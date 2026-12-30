"""Hard spots: the topics that confuse beginners. skills/understudy/hardspots.md says how they are found and taught.

Research lists them in '## Hard spots', the syllabus gives each a chapter ('hard: [H1, H5]'), the text and the questions carry 'hard=H1'.
The gate sees that the form is there; the prover says whether a question catches the false belief; the reviewer judges the refutation.
"""
import os
import re

from book import parse

GUIDE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "skills", "understudy", "hardspots.md")
COLUMNS = ("topic", "belief", "pair", "weight", "silent", "word", "source")
MEANT = r"(?:expect|say|said|choos|chose|pick|think|thought|answer|guess|believ|took|take)\w*"
SPEAKS = rf"\b(?:you|your|whoever|those who|many|most|some|people|readers|beginners)\b[^.]{{0,40}}\b{MEANT}"


def _rows(book):
    import flow
    return [[c.strip() for c in l.strip().strip("|").split("|")] for l in flow.part(book, "Hard spots").splitlines() if re.match(r"^\|\s*H\d+\s*\|", l)]


def rows(book):
    """{H1: {topic, belief, pair, weight, silent, word, source}}. Empty for books made before this rule."""
    return {r[0]: dict(zip(COLUMNS, r[1:])) for r in _rows(book) if len(r) == 8} if book.meta.get("hard_spots") else {}


def of(book, c, weight=None):
    """The hard spots of one chapter."""
    have = rows(book)
    return {h: have[h] for h in map(str, c.entry.get("hard") or []) if h in have and weight in (None, have[h]["weight"])}


def _limits(book):
    """(fewest rows, most rows, fewest deep, most deep, most deep in one chapter)"""
    import format2
    if format2.size(book) != "small":
        return 20, 28, min(4, 2 * len(book.chapters) or 4), 12, 2
    most = 2 if int(book.meta.get("pages") or 0) >= 20 else 1
    return 5, 8, 1, most, most


def missing(book):
    """What is still wrong with '## Hard spots', or ''."""
    import flow
    if not book.meta.get("hard_spots"):
        return ""
    text, found = flow.part(book, "Hard spots"), _rows(book)
    if not text:
        return "there is no '## Hard spots' part: the topics that confuse beginners. hardspots.md, beside standard.md, says how to find them"
    low, high, few, many, _ = _limits(book)
    ids, deep = [r[0] for r in found], sum(len(r) == 8 and r[4] == "deep" for r in found)
    if len(found) < low:
        return f"{len(found)} topics are too few in '## Hard spots': {low} to {high}, in rows that begin with H1, H2 ..."
    if len(found) > high:
        return f"{len(found)} topics are too many in '## Hard spots': {low} to {high}"
    for r in found:
        if ids.count(r[0]) > 1:
            return f"{r[0]} stands twice in '## Hard spots'"
        if len(r) != 8 or not all(r):
            return f"{r[0]} has an empty column, or not eight: id, topic, the beginner believes, pair, weight, silent, word, source"
        if r[4] not in ("deep", "brief"):
            return f"the weight of {r[0]} is '{r[4]}'. Use deep or brief"
        if r[5] not in ("yes", "no"):
            return f"Silent of {r[0]} is '{r[5]}'. Use yes, if the wrong version runs without complaint, or no"
    if deep < few:
        return f"{deep} deep ones are too few: {few} to {many}. Deep is what most later chapters rest on"
    if deep > many:
        return f"{deep} deep ones are too many: {few} to {many}"
    if high > 8 and not re.search(r"\b(left out|lost)\b", text, re.I):
        return "'## Hard spots' does not say which topics were lost in merging the two lists"
    return ""


def unplaced(book):
    """Hard spots without a chapter, taught twice, or too many deep ones in one place. '' if all have their home."""
    have, out, home = rows(book), [], {}
    if not have:
        return ""
    for c in book.chapters:
        for h in map(str, c.entry.get("hard") or []):
            home.setdefault(h, []).append(c)
    left = {str(k): str(v or "").strip() for k, v in (book.meta.get("left_out") or {}).items() if str(k).startswith("H")}
    free = [f"{h} ({r['topic']})" for h, r in have.items() if h not in home and not left.get(h)]
    if free:
        out.append(f"no chapter clears up {'; '.join(free)}. Add each to the 'hard:' list of the chapter that first needs it")
    out += [f"{h} is no row of '## Hard spots'" for h in sorted((set(home) | set(left)) - set(have))]
    out += [f"{h} is taught in two chapters. It belongs where it is first needed; later chapters ask for it in a recall" for h, cs in home.items() if h in have and have[h]["weight"] == "deep" and len(cs) > 1]
    most = _limits(book)[4]
    for c in book.chapters:
        n = len(of(book, c, "deep"))
        if n > most:
            out.append(f"chapter {c.id} has {n} deep hard spots; {most} at most. Split the chapter, or move one to where it is first needed. A topic does not become easy because there is no room for it")
    return ". ".join(out)


def announced(book):
    """For the approval: what gets special room, and what was left out."""
    have = rows(book)
    if not have:
        return ""
    left = {str(k): v for k, v in (book.meta.get("left_out") or {}).items()}
    deep = [r["topic"] for h, r in have.items() if r["weight"] == "deep" and h not in left]
    gone = "".join(f"\n      - left out: {have[h]['topic']}: {why}" for h, why in left.items() if h in have)
    return f"\nTELL  the user: these topics confuse beginners most and get special room: {', '.join(deep)}." + gone + "\n      Ask whether something else has confused them, or somebody they know. That goes into the table."


def guide(name):
    with open(GUIDE, encoding="utf-8") as f:
        m = re.search(rf"^## {re.escape(name)}\n.*?(?=^## |\Z)", f.read(), re.M | re.S)
    return m[0].strip().replace("## ", "### ", 1)


def briefing(book, c):
    """For whoever plans or writes this chapter: its rows, and the form."""
    deep, brief_ = of(book, c, "deep"), of(book, c, "brief")
    if not deep and not brief_:
        return []
    out = ["## Hard spots of this chapter\nThese topics stop beginners. Mark what clears them up with the id."]
    for h, r in deep.items():
        out.append(f"- {h} deep: {r['topic']}. The beginner believes: {r['belief']}. Pair: {r['pair']}." + (" The wrong version runs without complaint: show a case that hides it." if r["silent"] == "yes" else ""))
    out += [f"- {h}: {r['topic']}. The beginner believes: {r['belief']}. Pair: {r['pair']}." for h, r in brief_.items()]
    return ["\n".join(out) + ("\n\n" + guide("Teaching a deep one") if deep else "") + ("\n\n" + guide("The brief ones") if brief_ else "")]


def ids_of(x):
    """hard=H1 or hard=H1,H5 on a block."""
    return [h.strip() for h in x.opts.get("hard", "").split(",") if h.strip()]


def faults(book, c, sections, exercises, add):
    """Is the form there? sections: the section files, exercises: exercises.md and lab.md, as docs."""
    have, mine = rows(book), of(book, c)
    if not have or not exercises:
        return
    docs = [*sections, *exercises]
    used = {h for d in docs for b in d.blocks for h in ids_of(b)}
    for h in sorted(used - set(mine)):
        add("FORMAT", f"hard={h}: this chapter's 'hard:' list in book.yaml does not have {h}.")
    for h, r in mine.items():
        name = f"{h} ({r['topic']})"
        asked = [d for d in docs for b in d.blocks if b.kind == "q" and h in ids_of(b)]
        if r["weight"] != "deep":
            if not any(h in ids_of(b) for d in docs for b in d.blocks if b.kind in ("q", "predict")):
                add("MISSING", f"{name}: no question catches the belief {r['belief']}. Change one that is there so that a believer gets it wrong, and mark it hard={h}.")
            continue
        guess = next(((d, b) for d in sections for b in d.blocks if b.kind == "predict" and h in ids_of(b)), None)
        rule = next(((d, b) for d in sections for b in d.blocks if b.kind == "define" and h in ids_of(b)), None)
        if not guess:
            add("MISSING", f"{name} needs a prediction, with the false belief as one option: '::: predict hard={h}'.")
        else:
            d, b = guess
            cover = next((f for f in d.fences if f.line > b.end), None)
            text = []
            for l in d.lines[cover.end if cover else b.end:]:
                if text and not l.strip():
                    break
                if l.strip():
                    text.append(l)
            if not re.search(SPEAKS, " ".join(text), re.I):
                add("LOST", f"{name}: the first paragraph after its prediction must speak to the reader who chose the wrong answer ('If you expected ...'), and say why the wrong idea looks right and is not.")
        if not rule:
            add("MISSING", f"{name} needs its rule: '::: define TERM hard={h}'.")
        elif guess and rule[0].path == guess[0].path and rule[1].line < guess[1].line:
            add("FORMAT", f"{name}: the rule stands after its prediction. Before it, it gives the answer away.")
        elif not re.search(r"\bin plain words\b", rule[1].text, re.I):
            add("WEAK", f"{name}: after the official sentence say the rule once more in plain words ('In plain words: ...').")
        if len(asked) < 2:
            add("MISSING", f"{name} needs 2 questions marked hard={h} that a reader with the false belief gets wrong.")
        elif guess and all(d.path == guess[0].path for d in asked):
            add("MISSING", f"{name}: one of its questions stands in a later section or among the exercises, so that the idea comes back.")


def words_lacking(book, c):
    """Hard spots whose word is no term of the chapter."""
    out = []
    import gate
    for h, r in of(book, c).items():
        words = [w.strip() for w in r["word"].split(",") if w.strip()]
        fits = [t for k, t in [*c.terms.items(), *(kt for x in book.chapters[: book.chapters.index(c)] for kt in x.terms.items())] if any((f := gate.Finder(k, t)).re and f.re.search(w) or w in f.code for w in words)]
        if not fits:
            out.append(f"terms.yaml: {h} turns on '{words[0]}', and no term covers that word. Everyday words with a special meaning are terms too.")
        elif r["weight"] == "deep" and not any(t.get("kind") == "key" for t in fits):
            out.append(f"terms.yaml: {h} is a deep hard spot, so the term for '{words[0]}' is kind: key.")
    return out


ASK = """For each false belief look for one exercise that a reader who still holds it gets wrong. Work out what the holder would answer, and what is right.
- yes: the two differ and the reader can see it
- partly: they differ only if the reader happens to choose a certain way
- no: they are the same everywhere, or no exercise touches it"""


def questions(book, c):
    return "## False beliefs\n" + ASK + "\n" + "\n".join(f"- {h}: {r['belief']}" for h, r in of(book, c, "deep").items())


def told(book, chapters, answers):
    """For the user, at the end. answers(c) -> what the prover said."""
    from book import load_yaml
    deep, have = [], rows(book)
    for c in chapters:
        said, holds = answers(c) or {}, load_yaml(c.path("proof-kept.yaml"), {}) or {}
        for h, r in of(book, c, "deep").items():
            a = dict(said.get(h) or {})
            if a.get("answer") != "yes" and holds.get(h):
                a["why"] = f"{a.get('why') or 'no'}; the writer holds: {holds[h]}"
            deep.append((h, r, a))
    left = {str(k): v for k, v in (book.meta.get("left_out") or {}).items()}
    more = [f"left out: {r['topic']} ({left[h]})" for h, r in have.items() if r["weight"] == "deep" and h in left]
    more += [f"not yet written: {r['topic']} (chapter {c.title})" for c in book.chapters if c not in chapters for r in of(book, c, "deep").values()]
    if not deep and not more:
        return ""
    good = sum(a.get("answer") == "yes" for _, _, a in deep)
    return (f"\n      Of the topics that confuse beginners, {good} of the {len(deep)} topics that got special room have a question that catches the false belief."
            + "".join(f"\n      - {'only partly caught' if a.get('answer') == 'partly' else 'no question catches'}: {r['topic']} ({a.get('why') or 'nobody has looked'})" for _, r, a in deep if a.get("answer") != "yes") + "".join("\n      - " + m for m in more))


def for_review(book, c):
    """What a script cannot see."""
    deep = of(book, c, "deep")
    return ("\n\nThese topics confuse beginners and got special room. For each ask: do its two cases differ in one thing only? Does the paragraph after the prediction give a reason why the wrong idea is wrong, or does it only say so? "
            "Does the false belief stand among the options of the prediction, as sensible as the others? Are the plain words plain? Write a flaw (WEAK or LOST) where the answer is no.\n" + "\n".join(f"- {r['topic']}. The beginner believes: {r['belief']}." for r in deep.values())) if deep else ""


