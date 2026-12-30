"""Flashcards: drafted by sheet.py, then improved by an agent.

  us cards SLUG CHAPTER      drafts the cheat sheet, if there is none, and cards.yaml: a list of [front, back]
Drafting again keeps the cards that are there, and never goes beyond 30 a chapter.
"""
import hashlib
import os
import re

from book import load_yaml


def load(chapter):
    return [(str(c[0]), str(c[1])) for c in (load_yaml(chapter.path("cards.yaml"), []) or [])]


def deck(chapter):
    """Every card with a name that stays the same when cards are added, moved or better answered, and the ideas it belongs to.
    A card may carry a third part: {id: NAME, terms: [...], core: false}. Change a question and keep its id, and its history stays."""
    import gate
    finders = [gate.Finder(k, t) for k, t in chapter.terms.items()]
    out, seen = [], set()
    for c in load_yaml(chapter.path("cards.yaml"), []) or []:
        front, back, more = str(c[0]), str(c[1]), (c[2] if len(c) > 2 and isinstance(c[2], dict) else {})
        plain = re.sub(r"[^a-z0-9]+", " ", front.lower()).strip()
        cid = str(more.get("id") or hashlib.sha256(plain.encode()).hexdigest()[:8])
        if cid in seen:
            continue
        seen.add(cid)
        clean = re.sub(r"[`*$]", "", front)
        terms = more.get("terms") or [f.id for f in finders if f.re and f.re.search(clean) or any(re.search(rf"(?<![\w.]){re.escape(x)}(?!\w)", front) for x in f.code if len(x) > 2)]
        at = max([int(chapter.terms[t].get("at", 1)) for t in terms if t in chapter.terms] or [len(chapter.section_files()) or 1])
        core = bool(more.get("core", not terms or any(chapter.terms.get(t, {}).get("kind") == "key" for t in terms)))
        out.append({"id": cid, "f": front, "b": back, "terms": terms, "at": at, "core": core})
    return out


def draft(chapter):
    import sheet
    return sheet.draft(chapter)[1], os.path.relpath(chapter.path("cards.yaml"))
