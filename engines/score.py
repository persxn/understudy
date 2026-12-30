"""The measured facts about a chapter, and the readers' marks beside them. The rubric is skills/score/rubric.md.

  us score SLUG CHAPTER            the report
  us score SLUG CHAPTER --text     the chapter as a reader sees it, figures described in words
"""
import os
import re
import statistics as st

import build
import format2
import gate
import runner
from book import load_yaml, parse

MARKS = ["clarity", "pacing", "depth", "practical", "textbook", "enjoyable", "overall"]
READERS = ["newcomer", "developer", "expert", "teacher"]
SKIP = {"words", "define", "remind", "q", "a", "note"}


def files(c):
    return c.section_files() + [c.path(f) for f in ("exercises.md", "lab.md") if os.path.exists(c.path(f))]


def facts(book, c):
    errors = [e for errs in gate.check_chapter(book, c).values() for e in errs]
    docs = [parse(p) for p in files(c)]
    sections = [parse(p) for p in c.section_files()]
    early = {m for _, code, m in errors if code == "UNDECLARED"}
    steps = sum(len(re.findall(r"^\*\*Step \d+", b.text, re.M)) for d in docs for b in d.blocks if b.kind == "example")
    steps += sum(sum("||" in l for l in f.body.splitlines()) for d in docs for f in d.fences if f.lang == "derive")
    bare = sum(code == "LOST" and "why" in m for _, code, m in errors)
    ran = kept = 0
    for d in docs:
        ran += len(runner.jobs(d, gate.presets(c, d.path), {})[0])
        kept += sum("norun" in f.opts for f in d.fences)
    jump, seen, again, code = 0, set(), 0, 0
    for d in sections:
        mine = set()
        for f in d.fences:
            if f.lang in runner.RUNNABLE and not (f.block and f.block.kind in ("q", "a")) and "full" not in f.args:
                lines = {l.strip() for l in f.body.splitlines() if len(l.strip()) > 3 and not l.strip().startswith("#")}
                jump = max(jump, len({l.strip() for l in f.body.splitlines() if l.strip()} - mine - seen))
                code += len(lines - mine)
                again += len((lines - mine) & seen)
                mine |= lines
        seen |= mine
    shapes = {tuple(dict.fromkeys(b.kind for b in d.blocks if b.kind not in SKIP)) for d in sections}
    asked = sum(b.kind == "q" for d in docs for b in d.blocks)
    kinds = c.meta.get("archetypes") or []
    flaws = open(c.path("flaws.md"), encoding="utf-8").read() if os.path.exists(c.path("flaws.md")) else ""
    found, still = len(re.findall(r"^- \[[ x]\]", flaws, re.M)), len(re.findall(r"^- \[ \]", flaws, re.M))
    figs = sum(f.lang in build.widgets_and_figures for d in docs for f in d.fences)
    real = sum(any(b.kind == "real" for b in d.blocks) for d in sections)
    words = sum(len(build.plain(d).split()) for d in docs)
    return [("Gate", "passes" if not errors else f"{len(errors)} faults", not errors),
            ("Terms explained before use", f"{len(c.terms) - min(len(early), len(c.terms))} of {len(c.terms)}", not early),
            ("Steps that give their reason", f"{steps - bare} of {steps}", not bare),
            ("Largest jump in code", f"{jump} new lines", jump <= 10),
            ("Programs really run", f"{ran}, and {kept} marked as not run", not any(x[1] == "CODE" for x in errors)),
            ("Sections with something real to do", f"{real} of {len(sections)}", real == len(sections)),
            ("Practice", f"{asked} questions, {sum(bool(a.get('example') and a.get('exercises')) for a in kinds)} of {len(kinds)} kinds of problem covered", bool(kinds)),
            ("Figures and players", f"{figs}, {figs / max(len(sections), 1):.1f} a section", None),
            ("Code printed twice", f"{100 * again // max(code, 1)}% of {code} lines", None),
            ("Section patterns", f"{len(shapes)} orders in {len(sections)} sections", None),
            ("Flaws found by the reviewer", f"{found}, {still} open" if flaws else "not reviewed yet", bool(flaws) and not still),
            ("Length", f"{words} words", None)]


def quiz(c, key=False):
    """Ten questions drawn from the cards and the sections, the same ones every time. Answered from memory, they show what a chapter taught."""
    from cards import load
    deck = load(c)
    step = max(len(deck) // 6, 1)
    asked = [(a, b) for a, b in deck[::step][:6]]
    blocks = [b for p in c.section_files() for b in parse(p).blocks]
    for q in [b for b in blocks if b.kind == "q" and b.args[0] in ("predict", "change")][1::3][:4]:
        asked.append((q.text.strip(), next((a.text.strip() for a in blocks if a.kind == "a" and a.args[:1] == q.args[1:2]), "")))
    return "\n\n".join(f"{i}. {b if key else a}" for i, (a, b) in enumerate(asked, 1))


def report(book, c):
    rows = facts(book, c)
    out = [f"{book.title} / {c.title}", "", "FACTS, measured by script"]
    out += [f"  {'ok ' if ok else '   ' if ok is None else 'NO '} {name:36} {value}" for name, value, ok in rows]
    marks = {r: load_yaml(c.path(os.path.join("score", r + ".yaml"))) for r in READERS}
    marks = {r: m for r, m in marks.items() if m}
    if not marks:
        return "\n".join(out + ["", "MARKS  none yet. The score skill asks four readers."])
    out += ["", "MARKS, given by AI readers, 1 to 10", "  " + " " * 12 + "".join(f"{r:>11}" for r in marks) + f"{'average':>11}"]
    low, avgs = [], {}
    known = marks.get("expert", {}).get("quiz")
    if known is not None:
        out.insert(-1, f"  closed-book quiz, answered by the newcomer after one reading: {known} of 10 right")
    for k in MARKS:
        vs = [int(m.get(k, 0)) for m in marks.values()]
        avgs[k] = st.mean(vs)
        low += [v for v in vs if v < 7]
        out.append(f"  {k:12}" + "".join(f"{v:11}" for v in vs) + f"{avgs[k]:11.1f}")
    wrong = [w for m in marks.values() for w in m.get("wrong") or []]
    ready = len(marks) == len(READERS) and all(ok is not False for _, _, ok in rows) and min(avgs.values()) >= 8 and not low and not wrong
    out += ["", f"RATING {avgs['overall']:.1f} out of 10, from {len(marks)} of {len(READERS)} readers" + ("" if ready else ". Not ready: " + "; ".join(filter(None, [
        "facts marked NO" if any(ok is False for _, _, ok in rows) else "", ", ".join(f"{k} {v:.1f}" for k, v in avgs.items() if v < 8) + " under 8" if min(avgs.values()) < 8 else "",
        "a mark under 7" if low else "", f"{len(wrong)} facts called wrong" if wrong else "", "readers missing" if len(marks) < len(READERS) else ""])))]
    for r, m in marks.items():
        out += ["", f"{r}: {m.get('why', '')}"] + [f"  - {x}" for x in (m.get("wrong") or [])[:4] + (m.get("faults") or [])[:5]]
    return "\n".join(out)


def as_text(c):
    """Plain text without the marks of how it was made. Figures become their descriptions."""
    label = {**build.LABEL, "q": "Question", "a": "Answer", "predict": "The reader must choose an answer before the page shows what follows"}
    if format2.on(c.book):
        label["inside"] = "Folded on the page, opens on request. How it works inside"
    out = [f"# {c.title}", "", str(c.meta.get("why", "")), "", str(c.meta.get("summary", "")), ""]
    for p in files(c):
        d = parse(p)
        fence = {f.line: f for f in d.fences}
        block = {b.line: b for b in d.blocks}
        out += ["", f"[{d.name}]"]
        n, seen = 1, set()
        while n <= len(d.lines):
            line = d.lines[n - 1]
            if n in fence:
                f = fence[n]
                if f.lang in ("diagram", "plot"):
                    alt = re.search(r"^alt:\s*(.+)$", f.body, re.M) or re.search(r"^caption:\s*(.+)$", f.body, re.M)
                    out.append(f"[Figure: {alt[1] if alt else f.lang}]")
                elif f.lang == "derive":
                    out += ["[Steps the reader clicks through]"] + [f"  {l.replace('||', ' | ').replace('[[', '').replace(']]', '')}" for l in f.body.splitlines() if l.strip()]
                elif f.lang == "trace":
                    out += ["[The page steps through this program, showing every variable]"] + ["    " + l for l in f.body.split("\n---\n")[0].splitlines()]
                elif f.lang in ("steps", "try", "play", "scene"):
                    said = re.findall(r"\b(?:say|do):\s*(.+?)(?:,\s*(?:mark|state|set|path|vars|text|move|lost|glow|when)\b.*|\})?$", f.body, re.M)
                    title = re.search(r"^title:\s*(.+)$", f.body, re.M)
                    out += [f"[{'The reader changes the numbers' if f.lang == 'try' else 'Live graphs: the reader moves the inputs and sees the picture change' if f.lang == 'play' else 'A film the reader can play, stop, step through and change' if f.lang == 'scene' else 'Steps the reader clicks through'}: {title[1] if title else ''}]"] + ["  " + s.strip("\"' ") for s in said]
                else:
                    out += [("Output:" if f.lang == "output" else (f"Program, saved in {f.opts['file']}{' (this part is added below what is there)' if f.opts['file'] in seen and not {'replace', 'full'} & set(f.args) else ''}:" if f.opts.get("file") else "Command:" if f.lang == "bash" else "Program:") if f.lang in runner.RUNNABLE else "")] + ["    " + l for l in f.body.splitlines()]
                seen.add(f.opts.get("file"))
                n = f.end + 1
                continue
            if n in block:
                b = block[n]
                name = c.terms.get(b.args[0], {}).get("name", "") if b.kind in ("define", "remind") and b.args else " ".join(b.args[1:]) if b.kind == "example" else "" if b.kind in ("q", "a") else " ".join(b.args[1:] if format2.rare(b) else b.args)
                out.append(f"\n**{label.get(b.kind, b.kind)}{': ' + name if name else ''}**")
            elif not line.startswith(":::"):
                out.append(line)
            n += 1
        whole = build.lab_files(c) if d.name == "lab.md" else build.whole_files(d)
        for name, body in whole.items():
            body = body.decode("utf-8", "replace") if isinstance(body, bytes) else body
            out += [f"[The page offers {name} here, whole, to open or download]"] + (["    " + l for l in body.splitlines()] if d.name == "lab.md" else [])
    return "\n".join(out)
