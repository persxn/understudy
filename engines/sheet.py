"""The cheat sheet and the cards, drafted from what the chapter already says. A model only improves them.

  us cards SLUG CHAPTER     drafts cheatsheet.md (if there is none) and adds cards to cards.yaml
The first line of a draft is a mark. It goes when an agent has improved the sheet and it passes the gate.
"""
import os
import re

import yaml

from book import load_yaml, parse

MARK = "<!-- draft -->"
CARDS = 30


def is_draft(chapter):
    p = chapter.path("cheatsheet.md")
    if not os.path.exists(p):
        return True
    with open(p, encoding="utf-8") as f:
        return f.readline().strip() == MARK


def paragraphs(text):
    """The prose of a block, without its code and tables."""
    text = re.sub(r"^```.*?^```$", "", text, flags=re.M | re.S)
    text = text.replace("**Purpose.** ", "")
    return [" ".join(p.split()) for p in re.split(r"\n\s*\n", text) if p.strip() and not p.lstrip().startswith(("|", "#"))]


def sentences(text, n):
    return " ".join(re.split(r"(?<=[.!?])\s+(?=[A-Z`*])", text)[:n])


def short_code(doc, blocks, limit=10):
    """The first small program, in one of these blocks or else in the text, that shows output and needs nothing else. '' if there is none."""
    parts = [f.opts.get("file") for f in doc.fences]
    for where in (*blocks, None):
        for f, nxt in zip(doc.fences, doc.fences[1:]):
            alone = f.lang in ("python", "bash", "js", "c") and not {"full", "net", "beside"} & set(f.args) and not {"typed", "norun"} & set(f.opts) and parts.count(f.opts.get("file", 0)) < 2
            if f.block is where and alone and nxt.lang == "output" and nxt.block is where and f.body.count("\n") <= limit and not re.search(r"\bimport\b|\bopen\(", f.body):
                return "\n".join(doc.lines[f.line - 1:f.end] + ["", "```output"] + doc.lines[nxt.line:nxt.end])  # nothing is covered on a sheet
    return ""


def mistake(doc):
    """What the section calls the usual mistake: its box, or the sentences that name it."""
    for b in doc.blocks:
        if b.kind == "mistake" and paragraphs(b.text):
            return f"**{' '.join(b.args)}.** {sentences(paragraphs(b.text)[0], 2)}" if b.args else sentences(paragraphs(b.text)[0], 2)
    for p in paragraphs("\n".join(doc.lines)):
        m = re.search(r"[^.!?]*\b(?:usual|common) mistake\b.*", p)
        if m:
            return sentences(m[0].strip(), 2)
    return ""


def ideas(chapter):
    """(section title, key terms with their definition, craft boxes, usual mistake) for each section."""
    for p in chapter.section_files():
        doc = parse(p)
        keys = [(b.args[0], paragraphs(b.text)) for b in doc.blocks if b.kind == "define" and b.args and paragraphs(b.text)]
        yield doc, keys, [b for b in doc.blocks if b.kind == "craft" and "rare" not in b.args], mistake(doc)


def program(chapter):
    """The functions of the finished program, one line each: more use at hand than the whole listing, which the page offers as a file."""
    import runner
    rows = {}
    for body in runner.saved_files(chapter.section_files()).values():
        for head, doc in re.findall(r'^def (\w+\(.*?\)).*?:\n\s+"""(.*?)"""', body, re.M | re.S):
            rows[head.split("(")[0]] = (head, " ".join(doc.split()))
    return list(rows.values())


def cell(text):
    return text.replace("|", "\\|")


def sheet(chapter):
    out = [MARK, f"# {chapter.title}: cheat sheet", ""]
    panel = lambda title, *body: out.extend([f"::: panel {title}", "\n\n".join(b for b in body if b), ":::", ""])
    import format2
    if chapter.meta.get("why") and not format2.small(chapter.book):  # a small chapter has said it a few pages earlier
        panel("What it is for", " ".join(str(chapter.meta["why"]).split()))
    wrong = []
    for doc, keys, crafts, usual in ideas(chapter):
        body = [" ".join(ps[:2]) for _, ps in keys]
        for b in crafts:
            body.append(f"**{' '.join(b.args)}.** {sentences((paragraphs(b.text) or [''])[0], 2)}")
        panel(doc.title(), *body, short_code(doc, crafts))
        if usual:
            wrong.append(f"- {usual}")
    kinds = [a for a in chapter.meta.get("archetypes") or [] if a.get("method")]
    if kinds:
        panel("Which method fits?", "\n".join(["| The task | How you can tell, and what to do |", "|---|---|", *(f"| {cell(a['name'])} | {cell(' '.join(str(a['method']).split()))} |" for a in kinds)]))
    if wrong:
        panel("What usually goes wrong", "\n".join(wrong))
    rows = program(chapter)
    if rows:
        panel("The parts of the finished program", "\n".join(["| Function | What it does |", "|---|---|", *(f"| `{cell(h)}` | {cell(d)} |" for h, d in rows)]))
    return "\n".join(out)


def cards(chapter):
    """[front, back, {terms}] from key terms, kinds of problem, 'why' boxes and keeps, in that order of worth. Never from support words or folded parts."""
    keys, whys, keeps = [], [], []
    for doc, defined, _, _ in ideas(chapter):
        for tid, ps in defined:
            if chapter.terms.get(tid, {}).get("kind") == "key":
                keys.append([f"What is {chapter.terms[tid].get('name', tid)}?", " ".join(ps[:2]), {"terms": [tid]}])
        mine = [tid for tid, _ in defined]
        for b in doc.blocks:
            ps = paragraphs(b.text)
            if b.kind == "why" and ps:
                name = chapter.terms.get(mine[0], {}).get("name", mine[0]) if mine else doc.title()
                whys.append([f"Why does {name} exist? What did people do without it?", sentences(ps[0], 2), {"terms": mine[:1]}])
            elif b.kind == "keep" and ps:
                keeps.append([f"{doc.title()}: which one line should stay with you?", ps[0], {"terms": mine[:1]}])
    kinds = [[f"Which method fits: {a['name']}?", " ".join(str(a["method"]).split())] for a in chapter.meta.get("archetypes") or [] if a.get("method")]
    return (keys + kinds + whys + keeps)[:CARDS]


def draft(chapter):
    """-> (is the sheet new, number of new cards)"""
    p, q = chapter.path("cheatsheet.md"), chapter.path("cards.yaml")
    fresh = not os.path.exists(p)
    if fresh:
        with open(p, "w", encoding="utf-8") as f:
            f.write(sheet(chapter))
    old = load_yaml(q, []) or []
    new = [c for c in cards(chapter) if c[0] not in {str(o[0]) for o in old}][: max(0, CARDS - len(old))]
    if new:
        with open(q, "w", encoding="utf-8") as f:
            yaml.safe_dump([list(c) for c in old] + new, f, allow_unicode=True, sort_keys=False, width=100)
    return fresh, len(new)
