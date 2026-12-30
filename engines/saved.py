"""What an agent hears after it has saved files of a chapter. The agents have no shell, so saving is how they run things.

  section, exercises, lab, cheat sheet   the full gate with all programs; outputs are pasted when it passes
  plan.md                                its programs run
  tree.md, terms.yaml, chapter.yaml      do the plan's files fit together?
  cards.yaml                             can it be read, and are there too many?
  proof.yaml                             is every task of the job answered? Then it is stamped, so that a changed exercise is looked at again
  labfiles.txt                           makes the files in labs/CHAPTER/ and runs them (see LAB)
  mended.txt                             ticks the flaws in flaws.md: '3 fixed: what you did', or '4 no flaw: why'
"""
import os
import re

import gate
import runner
from book import Book, BookError, load_yaml, locate, parse

LIMIT = 9500  # Claude Code hands on at most 10,000 characters of a hook's answer
LAB = """The files of the lab come from one short script, labfiles.txt in the chapter's folder. Write only what changes; saving it makes and runs the files:
== lab_start.py from tracker.py
== lab_changed.py from lab_start.py
-BUDGET = 1300.0
+BUDGET = 1200.0
run bank.csv|2026-01
'-' lines are found in the file (they must stand there exactly once, as one piece) and give way to the '+' lines after them; '+' lines alone go to the end. An empty line separates two changes.
'== NAME' without 'from' starts an empty file. 'from' takes a program or data file of this or an earlier chapter, or one made above. 'run' starts the file, with one answer between each |."""


def make_lab(chapter):
    """-> (faults, what the 'run' lines printed)"""
    with open(chapter.path("labfiles.txt"), encoding="utf-8") as f:
        parts = re.split(r"^== *", f.read(), flags=re.M)[1:]
    have = {**gate.from_before(chapter), **runner.saved_files(chapter.section_files())}
    made, runs, faults = {}, [], []
    for part in parts:
        head, _, body = part.partition("\n")
        name, _, base = (w.strip() for w in head.partition(" from "))
        if not re.fullmatch(r"[\w.-]+", name) or name.startswith("."):
            faults.append(f"'{name}' is not a plain file name.")
            continue
        if base and base not in have:
            faults.append(f"{name}: there is no file '{base}'. There are: {', '.join(sorted(have))}.")
            continue
        text = have[base].rstrip("\n") + "\n" if base else ""
        for old, new in re.findall(r"((?:^-.*\n?)*)((?:^\+.*\n?)*)", body, re.M):
            old, new = (re.sub(r"^[-+]", "", x if x.endswith("\n") or not x else x + "\n", flags=re.M) for x in (old, new))
            if old and ("\n" + text).count("\n" + old) != 1:
                faults.append(f"{name}: a piece to replace must stand in it exactly once: {old.strip()[:80]!r}")
            elif old:
                text = ("\n" + text).replace("\n" + old, "\n" + new, 1)[1:]
            else:
                text += new
        have[name] = made[name] = text
        runs += [(name, r.strip()) for r in re.findall(r"^run\b(.*)$", body, re.M)]
    folder = os.path.join(chapter.book.dir, "labs", chapter.id)
    if made and not faults:
        os.makedirs(folder, exist_ok=True)
        for name, text in made.items():
            with open(os.path.join(folder, name), "w", encoding="utf-8") as f:
                f.write(text)
    shown = []
    for name, answers in runs if not faults else []:
        why = runner.refused(made[name])
        got = f"not run: {why}" if why else runner.execute("python" if name.endswith(".py") else "bash", have, name, answers.split("|") if answers else None)[0]
        shown.append(f"{name} {answers}\n" + "\n".join("    | " + l for l in got.splitlines()[:40]))
    return faults, "\n".join(shown)


def lab_faults(chapter):
    folder = os.path.join(chapter.book.dir, "labs", chapter.id)
    return gate.lab_files(folder) if os.path.isdir(folder) else []


def plan_faults(book, c):
    """Faults that would come back in every section, found before the first one is written."""
    import flow
    names, out = flow.planned_sections(c), []
    if not (names and c.terms and c.meta):
        return [f"still to write: {', '.join(n for n, there in (('tree.md with headings such as ## 01-name: what it teaches', names), ('terms.yaml', c.terms), ('chapter.yaml', c.meta)) if not there)}."]
    out += [f"tree.md: {n} has no line 'changes: value', 'changes: movement', both, or 'changes: nothing'." for n, w in gate.planned_changes(c).items() if w is None]
    met = {k: t for x in book.chapters[: book.chapters.index(c)] for k, t in x.terms.items()}
    for k, t in c.terms.items():
        if t.get("kind") not in ("key", "support") or not isinstance(t.get("at"), int) or not 1 <= t["at"] <= len(names):
            out.append(f"terms.yaml: {k} needs kind: key or support, and at: a section from 1 to {len(names)}.")
        out += [f"terms.yaml: {k} needs '{n}', which no chapter defines." for n in t.get("needs") or [] if n not in c.terms and n not in met]
    import format2
    if format2.small(book) and not format2.is_deeper(names[-1]):
        out.append(f"tree.md: the last section must be called {len(names) + 1:02}-looking-deeper.")
    import hard
    out += hard.words_lacking(book, c)
    for i, n in enumerate(names, 1):
        if not format2.is_deeper(n) and not any(t.get("at") == i and t.get("kind") == "key" for t in c.terms.values()):
            out.append(f"terms.yaml: section {i}, {n}, defines no term of kind: key.")
    with open(c.path("tree.md"), encoding="utf-8") as f:
        tree = f.read()
    for a in c.meta.get("archetypes") or [{}]:
        if not (a.get("name") and a.get("method") and a.get("exercises")):
            out.append(f"chapter.yaml: archetype '{a.get('name', '?')}' needs name, method, example and exercises.")
        if str(a.get("example")) not in tree:
            out.append(f"chapter.yaml: the example '{a.get('example')}' is not in tree.md. Write its id beside the worked example there, so that the writer uses the same one.")
    out += [f"chapter.yaml has no '{k}'." for k in ("can", "why", "summary", "thread") if not c.meta.get(k)]
    if os.path.exists(c.path("plan.md")):
        covered = {str(s) for t in [*met.values(), *c.terms.values()] for s in t.get("code") or []}
        code = {s for f in parse(c.path("plan.md")).fences if f.lang in ("python", "bash", "trace") for s in gate.symbols(f.body, "bash" if f.lang == "bash" else "python")}
        loose = sorted(code - covered)
        if loose:
            out.append(f"plan.md uses notation that no term covers: {', '.join(loose)}. Put each into the 'code:' list of the term that explains it.")
    return out


def tick(chapter):
    """mended.txt -> marks in flaws.md. The numbers are those of the briefing: the order of the lines in flaws.md."""
    with open(chapter.path("mended.txt"), encoding="utf-8") as f:
        said, wrong = dict(re.findall(r"^(\d+)[.:]?\s+(.+)$", f.read(), re.M)), []
    for n, what in list(said.items()):
        if not what.lower().startswith("fixed"):
            continue  # 'cut: ...' and 'no flaw: ...' leave no words behind
        m = re.match(r'fixed in (\S+) "([^"]{12,})"', what)
        path = chapter.path(os.path.basename(m[1])) if m else ""
        if not m:
            wrong.append(f"{n}: name the file and at least three words that now stand there and mend the flaw: '{n} fixed in 01-name.md \"the exact words\": what you did'. They are protected from later cuts.")
        elif not os.path.exists(path) or " ".join(m[2].split()) not in " ".join(open(path, encoding="utf-8").read().split()):
            wrong.append(f"{n}: the words '{m[2]}' are not in {os.path.basename(m[1])}. Copy them as they stand there.")
        if wrong and wrong[-1].startswith(n + ":"):
            del said[n]
    with open(chapter.path("flaws.md"), encoding="utf-8") as f:
        lines = f.read().splitlines()
    n = 0
    for i, l in enumerate(lines):
        if l.startswith("- ["):
            n += 1
            if l.startswith("- [ ]") and str(n) in said:
                lines[i] = "- [x]" + l[5:] + " -> " + said[str(n)].strip()
    with open(chapter.path("flaws.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    os.remove(chapter.path("mended.txt"))
    left = sum(l.startswith("- [ ]") for l in lines)
    if wrong:
        return "FAIL mended.txt: write it again with these lines only:\n" + "\n".join("  " + w for w in wrong)
    return f"flaws.md is ticked; {left} still open." if left else "flaws.md is ticked; none is open."


def on_paper(book, c, path):
    """In a book with a page limit: how much of its share this file takes. Known now, not when the PDF is there."""
    import format2
    if not (format2.on(book) and book.meta.get("pages")):
        return ""
    lim = format2.limits(book, c)
    share = {"exercises.md": lim["practice"], "cheatsheet.md": 330}.get(os.path.basename(path), lim["section"])
    return f"\nOn paper: {format2.paper_words(parse(path))} words of about {share} for this file."


def listed(rel, faults):
    return f"FAIL {rel}: {len(faults)} to fix\n" + "\n".join(f"  {m}" for m in faults) if faults else f"PASS {rel}"


def judged(book, c):
    """The prover's answers. When they are complete, notes for which exercises they hold, and how often the prover has looked."""
    import yaml
    import flow
    import hard
    said, out, beliefs = load_yaml(c.path("proof.yaml"), {}) or {}, [], hard.of(book, c, "deep")
    plain = lambda s: re.sub(r"\W+", " ", str(s)).strip().lower()
    for j in [*flow.to_prove(book, c), *beliefs]:
        a = said.get(j)
        if not isinstance(a, dict) or not a.get("why"):
            out.append(f"{j} has no answer. Write {j}: {{answer: ..., where: ..., why: ...}}.")
            continue
        word = {True: "yes", False: "no"}.get(a.get("answer"), str(a.get("answer")).strip().lower())  # YAML reads a bare yes as true
        if word not in ("yes", "partly", "no"):
            out.append(f"{j}: '{word}' is no answer. Use yes, partly or no.")
        elif word != "no" and not a.get("where"):
            out.append(f"{j}: say in which exercise or step.")
        elif word != "no" and j in beliefs and not (plain(a.get("holder")) and plain(a.get("right"))):
            out.append(f"{j}: say what somebody with the false belief would answer there (holder), and what is right (right).")
        elif word == "yes" and j in beliefs and plain(a["holder"]) == plain(a["right"]):
            out.append(f"{j}: holder and right are the same answer, so that exercise does not catch the belief.")
        a["answer"] = word
    mine, stamp = [str(j) for j in c.entry.get("job") or []], flow.proof_stamp(book, c)
    old, notes = load_yaml(c.path(".proof.yaml"), {}) or {}, lambda d: open(c.path(".proof.yaml"), "w", encoding="utf-8").write(yaml.safe_dump(d))
    extra = [j for j in flow.to_prove(book, c) if j not in mine]
    if not out and extra and all(said[j]["answer"] == "yes" for j in extra) and old.get("doubt") != stamp:
        notes({**old, "doubt": stamp, "saved": os.stat(c.path("proof.yaml")).st_mtime_ns})  # once: whoever says yes to everything looks again
        out.append("some of these tasks are here although nobody claims that the exercises practise them, and you say yes to those too. Look at every yes again: which exercise makes the reader do the whole task? Then save the file again.")
    if not out:
        with open(c.path("proof.yaml"), "w", encoding="utf-8") as f:
            yaml.safe_dump(said, f, allow_unicode=True, sort_keys=False, width=200)
        notes({"stamp": stamp, "round": int(old.get("round") or 0) + 1 if old.get("job") == mine else 1, "job": mine, "doubt": old.get("doubt", ""), "saved": os.stat(c.path("proof.yaml")).st_mtime_ns})
    return out


def check(path):
    """The answer to one saved file, or '' if it is not a chapter's."""
    import sheet
    rel = os.path.relpath(path)
    m = re.match(r"^(.*/books/[^/]+)/labs/([^/]+)/", os.path.abspath(path))
    if m:
        book = Book(m[1])
        return listed(f"labs/{m[2]}", lab_faults(book.chapter(m[2])))
    book, c, name = locate(path)
    if not c or not os.path.exists(path):
        return ""
    if re.match(r"^(\d\d-.+|exercises|lab|cheatsheet)\.md$", name):
        errors = gate.gate_file(path, write=True)
        shown = gate.printed(not errors)
        if name == "cheatsheet.md" and not errors and sheet.is_draft(c):
            with open(path, encoding="utf-8") as f:
                text = f.read()
            with open(path, "w", encoding="utf-8") as f:
                f.write(text.split("\n", 1)[1])
        out = gate.report(rel, errors, 25) + ("\n" + shown if shown else "") + on_paper(book, c, path)
        if name == "lab.md":
            out += "".join(f"\n  {x}" for x in lab_faults(c))
        if re.match(r"^\d\d-", name) and re.search(r"^```scene", open(path, encoding="utf-8").read(), re.M):
            try:
                import films
                out += "\nWhat happens in the films (write from this):\n" + films.events(path)[:3000]
            except Exception as e:  # no browser here: the gate has checked the film's settings all the same
                out += f"\n(The films could not be played here: {type(e).__name__}.)"
        return out
    if name == "plan.md":
        errors, n = runner.run_doc(path, write=True)
        shown = gate.printed(not errors)
        return listed(f"{rel} ({n} programs)", [f"{a}: {b}" for a, b in errors]) + ("\n" + shown if shown else "")
    if name in ("tree.md", "terms.yaml", "chapter.yaml"):
        return listed("the plan (tree.md, terms.yaml, chapter.yaml)", plan_faults(book, c))
    if name == "cards.yaml":
        rows = load_yaml(path, [])
        bad = [f"card {i} is not [front, back]." for i, r in enumerate(rows, 1) if not isinstance(r, list) or len(r) < 2]
        return listed(rel, bad + ([f"{len(rows)} cards. Keep the best {sheet.CARDS}."] if len(rows) > sheet.CARDS else []))
    if name == "proof.yaml":
        return listed(rel, judged(book, c))
    if name == "labfiles.txt":
        faults, shown = make_lab(c)
        return listed(f"labs/{c.id}", faults or lab_faults(c)) + ("\n" + shown if shown else "")
    if name == "mended.txt":
        return tick(c)
    return ""


def answer(paths):
    out = []
    for p in dict.fromkeys(paths):  # each file once, however many edits it got
        try:
            text = check(p)
        except BookError as e:
            text = f"FAIL {e}"
        if text and text not in out:
            out.append(text)
    text = "\n\n".join(out)
    return text if len(text) <= LIMIT else text[:LIMIT] + "\n... (cut here)"
