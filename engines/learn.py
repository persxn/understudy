"""What a page has to know so that a reader can revise and see what they know: cards, ideas, tasks and sections, each with a name that never changes.

The names ("refs") look like python/04-lists-dictionaries/c-ab12cd34. The reader's log uses them, so they must survive every edit of the book.
docs/contract.md holds the contract that the page, the app and 'us reader' share.
"""
import os
import re

import format2


def rests(chapter, tid, keys, seen=()):
    """The key ideas that one idea needs, through the small words in between."""
    out = set()
    for n in chapter.terms[tid].get("needs") or []:
        if n in keys:
            out.add(n)
        elif n in chapter.terms and n not in seen:
            out |= rests(chapter, n, keys, (*seen, n))
    return out - {tid}


def of_chapter(book, c):
    from build import glossary, inline, prose
    from book import parse
    from cards import deck
    base = f"{book.slug}/{c.id}"
    files = c.section_files()
    stem = lambda p: os.path.basename(p)[:-3]
    sections = [{"ref": f"{base}/{stem(p)}", "title": inline(parse(p).title()), "ch": c.id, "href": f"#/{c.id}/{i}"} for i, p in enumerate(files, 1)]
    by_at = lambda n: sections[min(max(int(n), 1), len(sections)) - 1]["ref"]
    gloss = glossary(c)
    keys = [k for k, t in c.terms.items() if t.get("kind") == "key" and k in gloss]
    earlier = {k: x.id for x in book.chapters[: book.chapters.index(c)] for k, t in x.terms.items() if t.get("kind") == "key"}
    ideas = []
    for k in keys:
        old = [n for n in c.terms[k].get("needs") or [] if n in earlier and n not in c.terms]
        ideas.append({"ref": f"{book.slug}/{k}", "name": inline(str(c.terms[k].get("name", k))), "html": gloss[k]["html"], "sec": by_at(c.terms[k].get("at", 1)), "ch": c.id,
                      "needs": [f"{book.slug}/{n}" for n in [*sorted(rests(c, k, keys)), *old]]})
    cards, left = [], format2.LIMITS[format2.size(book)]["cards"]
    for x in deck(c):
        core = x["core"] and left > 0
        left -= core
        cards.append({"ref": f"{base}/c-{x['id']}", "f": inline(x["f"]), "b": prose(x["b"]), "terms": [f"{book.slug}/{t}" for t in x["terms"] if t in keys], "sec": by_at(x["at"]), "ch": c.id, "core": bool(core)})
    # a task belongs to a kind of problem; that names the worked example, and its section the ideas
    where = {b.args[0]: i for i, p in enumerate(files, 1) for b in parse(p).blocks if b.kind == "example" and b.args}
    method = {e: a for a in c.meta.get("archetypes") or [] for e in a.get("exercises") or []}
    at = lambda n: [f"{book.slug}/{k}" for k in keys if int(c.terms[k].get("at", 1)) == n]
    tasks = []
    for name in ("exercises",):
        if not os.path.exists(c.path(name + ".md")):
            continue
        d = parse(c.path(name + ".md"))
        mixed = next((i for i, l in enumerate(d.lines, 1) if re.match(r"^## Mixed problems\b", l)), 10**9)
        for b in d.blocks:
            if b.kind == "q" and len(b.args) > 1 and b.args[0] != "lab":
                a = method.get(b.args[1]) or {}
                like = [where[x] for x in b.opts.get("like", "").split(",") if x in where] or ([where[a["example"]]] if a.get("example") in where else [])
                first = re.sub(r"[`*#]", "", next((l for l in b.text.splitlines() if l.strip() and not l.startswith(("```", "hint:"))), "")).strip()
                tasks.append({"ref": f"{base}/{b.args[1]}", "ch": c.id, "kind": b.args[0], "method": inline(str(a.get("name", ""))), "terms": sorted({t for n in like for t in at(n)}),
                              "mixed": b.line > mixed, "title": first if len(first) < 90 else first[:87].rsplit(" ", 1)[0] + " …", "href": f"#/{c.id}/{name}~{b.args[1]}"})
    return {"cards": cards, "ideas": ideas, "tasks": tasks, "sections": sections,
            "chapters": [{"ref": base, "title": inline(c.title), "book": book.slug, "ideas": [i["ref"] for i in ideas]}]}


def of_books(books, inside=True):
    """inside: links stay in the page (a book); otherwise they lead from the library into the books."""
    out = {"book": books[0].slug if inside else "", "cards": [], "ideas": [], "tasks": [], "sections": [], "chapters": []}
    for b in books:
        for c in b.chapters:
            if c.written:
                for k, rows in of_chapter(b, c).items():
                    for r in rows:
                        if not inside and "href" in r:
                            r["href"] = f"books/{b.slug}/index.html{r['href']}"
                        out[k].append(r)
    return out
