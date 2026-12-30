"""Are all chapters of all books made to the same standard? One line each, and the parts that are missing.

  us audit [SLUG]      costs no tokens; runs no programs
"""
import os
from collections import Counter

import gate
from book import parse

PARTS = ["problem", "recall", "define", "example", "inside", "why", "real", "keep"]
OPERATE = {"play", "scene", "try", "steps", "trace"}


def audit(books):
    head = ["chapter", "sections", *PARTS, "craft", "operate", "live", "figures", "judge", "hints", "tests", "faults"]
    rows, notes = [], []
    for b in books:
        for c in b.chapters:
            if not c.written:
                continue
            docs = [parse(p) for p in c.section_files()]
            n, has = len(docs), Counter()
            faults = []
            for d in docs:
                kinds, langs = {x.kind for x in d.blocks}, {f.lang for f in d.fences}
                for p in PARTS:
                    has[p] += p in kinds
                has["craft"] += sum(x.kind == "craft" for x in d.blocks)
                has["operate"] += bool(langs & OPERATE)
                has["live"] += sum(f.lang in ("play", "scene") for f in d.fences)
                has["figures"] += sum(f.lang in gate.build.widgets_and_figures for f in d.fences)
                faults += [(d.name, x) for x in gate.check_section(b, c, d.path, run=False)]
            ex = parse(c.path("exercises.md")) if os.path.exists(c.path("exercises.md")) else None
            if ex:
                has["judge"] = sum(q.kind == "q" and q.args[:1] == ["judge"] for q in ex.blocks)
                has["hints"] = sum("\nhint:" in "\n" + q.text for q in ex.blocks if q.kind == "q")
                has["tests"] = sum("check" in f.args for f in ex.fences)
                faults += [("exercises.md", x) for x in gate.check_section(b, c, ex.path, run=False)]
            want = lambda p: n - 1 if p == "recall" else n
            rows.append([f"{b.slug}/{c.id}", str(n), *[f"{has[p]}/{want(p)}" for p in PARTS], *[str(has[k]) for k in ("craft", "operate", "live", "figures", "judge", "hints", "tests")], str(len(faults))])
            by = Counter((name, code) for name, (_, code, _) in faults)
            notes += [f"  {b.slug}/{c.id}/{name}: " + ", ".join(f"{k} {code}" for (m, code), k in sorted(by.items()) if m == name) for name in sorted({m for m, _ in by})]
    w = [max(len(r[i]) for r in [head, *rows]) for i in range(len(head))]
    line = lambda r: "  ".join(x.ljust(w[i]) if i == 0 else x.rjust(w[i]) for i, x in enumerate(r))
    return "\n".join([line(head), *map(line, rows), "", *(notes or ["Every chapter meets the standard."])])
