"""The gate. A section or chapter is finished only when it prints no errors.

  us gate books/SLUG/chapters/ID/01-name.md      one section
  us gate SLUG CHAPTER                           a whole chapter
  add --write to paste real program output first
"""
import concurrent.futures as cf
import difflib
import hashlib
import io
import json
import keyword
import multiprocessing as mp
import os
import re
import tokenize
from collections import Counter

import build
import draw
import format2
import runner
from book import Book, BookError, locate, parse

HERE = os.path.dirname(os.path.abspath(__file__))
QUESTIONS = ["predict", "fix", "change", "build"]
FILLER = ["clearly", "simply", "obviously", "trivially", "similarly", "needless to say", "it is worth noting", "in essence", "at its core", "it is easy to see", "as you can see", "of course"]
HYPE = ["imagine", "magic", "magical", "kicker", "secret sauce", "buckle up", "dive in", "deep dive", "journey", "superpower", "game-changer", "mind-blowing", "picky", "fun fact", "delve", "seamless", "seamlessly", "game changer"]
REASON = re.compile(r"\b(because|since|so|therefore|as|to|needs?|must|why|reason|otherwise|allows?|means|lets|keeps?)\b", re.I)
ACRONYM = re.compile(r"\b[A-Z][A-Z0-9]{1,}(?:/[A-Z]{2,})?\b")
EVERYDAY = {"tries", "Tries", "OK", "AM", "PM", "TV", "USA", "UK", "PC", "PDF", "US", "II", "III", "IV", "NOT", "AND", "OR", "NO", "YES", "ID"}
TEX_NAMES = {"alpha", "beta", "gamma", "delta", "epsilon", "varepsilon", "zeta", "eta", "theta", "lambda", "mu", "nu", "xi", "pi", "rho", "sigma", "tau", "phi", "varphi",
             "chi", "psi", "omega", "Delta", "Theta", "Sigma", "Omega", "Phi", "sum", "prod", "int", "partial", "nabla", "hat", "bar", "vec", "infty", "in", "forall", "exists",
             "cup", "cap", "subset", "log", "ln", "exp", "lim", "max", "min", "argmin", "argmax", "sqrt", "oplus", "cdots", "ldots", "to", "approx", "propto", "ll", "gg", "lVert", "top", "odot"}
TEX_KNOWN = {"approx", "ldots", "cdots"}
COMMON_BUILTINS = set(dir(__builtins__)) if not isinstance(__builtins__, dict) else set(__builtins__)


def lexicon():
    with open(os.path.join(HERE, "lexicon.txt"), encoding="utf-8") as f:
        return {w.replace("-", " ") for line in f if not line.startswith("#") for w in line.split()}


def symbols(code, lang):
    """Every piece of notation in a program that a newcomer has to be told about."""
    found = set()
    if lang == "python":
        code = re.sub(r"([=(<>,\[:] ?)-(?=[\d.])", r"\1", code)
        previous = ""
        try:
            for t in tokenize.generate_tokens(io.StringIO(code).readline):
                s = t.string
                if t.type == tokenize.NAME:
                    if previous == ".":
                        found.add("." + s)
                    elif keyword.iskeyword(s) or s in COMMON_BUILTINS:
                        found.add(s)
                    elif previous in ("import", "from", "as"):
                        found.add(s)
                elif t.type == tokenize.OP and s not in "(),":
                    found.add(s)
                elif t.type == tokenize.INDENT:
                    found.add("INDENT")
                elif t.type == getattr(tokenize, "FSTRING_START", -1):
                    found.add("f-string")
                elif t.type == tokenize.COMMENT:
                    found.add("#")
                previous = s
        except (tokenize.TokenError, SyntaxError, IndentationError):
            pass
        return found - {"."}
    if lang == "bash":
        for line in code.splitlines():
            line = re.sub(r"(^|\s)#.*", "", line).strip()
            for part in re.split(r"\|\||&&|[|;]", re.sub(r"'[^']*'|\"[^\"]*\"", "S", line)):
                words = part.split()
                while words and (re.match(r"^\w+=", words[0]) or words[0] in ("sudo", "then", "do", "else")):
                    if words[0] == "sudo":
                        found.add("sudo")
                    words = words[1:]
                if words:
                    found.add(words[0])
                    found |= {w.split("=")[0] for w in words[1:] if re.match(r"^--?[A-Za-z]", w)}
        return found
    if lang in ("powershell", "cmd"):
        for line in code.splitlines():
            line = re.sub(r"^(PS )?[A-Z]:[^>]*>\s*", "", line.strip())
            if line and not re.match(r"(#|rem\b|::)", line, re.I):
                found |= {m[0] for part in re.split(r"\|\|?|&&|;", line) if (m := re.match(r"[A-Za-z][\w.-]*", part.strip()))}
    if lang == "ios":
        for line in code.splitlines():
            line = re.sub(r"^[\w().-]+[#>]\s*", "", line.strip())
            if line and not line.startswith("!"):
                found.add(" ".join(w for w in line.split()[:2] if re.match(r"^[a-z][a-z-]+$", w)) or line.split()[0])
    return found


def tex_symbols(s):
    s = re.sub(r"\\(text|mathrm|operatorname|htmlClass|begin|end|mathbf|textbf)\{[^}]*\}", " ", s.replace("[[", "").replace("]]", ""))
    names = set(re.findall(r"\\([A-Za-z]+)", s))
    return (names & TEX_NAMES - TEX_KNOWN) | set(re.findall(r"(?<![A-Za-z\\])[A-Za-z](?![A-Za-z])", re.sub(r"\\[A-Za-z]+", " ", s)))


class Finder:
    """Matches a term's words in prose. Names with capitals match exactly; other words ignore case and may be plural."""

    def __init__(self, tid, t):
        self.id, self.t = tid, t
        parts = []
        for w in {t.get("name", ""), *t.get("words", [])}:
            w = re.sub(r"[`*$]", "", str(w)).strip()
            if w and re.search(r"[A-Za-z]{2}", w):
                body = re.escape(w).replace(r"\ ", r"[\s-]+") + r"(?:s|es)?"
                parts.append(body if re.search(r"[A-Z]{2}", w) else f"(?i:{body})")
        self.re = re.compile(r"(?<![\w-])(?:" + "|".join(parts) + r")(?![\w-])") if parts else None
        self.code = {str(c) for c in t.get("code") or []}
        self.tex = {str(c).lstrip("\\") for c in t.get("tex") or []}


CHANGES = {"value": ({"play", "try"}, "a play (or try) the reader can operate"), "movement": ({"scene", "steps", "trace"}, "a scene, steps or trace"), "nothing": (set(), "")}


def planned_changes(chapter):
    """section name -> what tree.md says changes in it: 'changes: value, movement'"""
    try:
        with open(chapter.path("tree.md"), encoding="utf-8") as f:
            text = f.read()
    except OSError:
        return {}
    out = {}
    for name, body in re.findall(r"^## (\d\d-[\w-]+)(.*?)(?=^## |\Z)", text, re.M | re.S):
        m = re.search(r"^changes:\s*([a-z, ]+)", body, re.M)
        out[name] = [w for w in re.split(r"[,\s]+", m[1].strip()) if w in CHANGES] if m else None
    return out


def standard(doc, chapter, here, add):
    """The parts that skills/understudy/standard.md asks of every section, whatever the subject."""
    keeps = [b for b in doc.blocks if b.kind == "keep"]
    if not 1 <= len(keeps) <= 2:
        add(keeps[2].line if keeps else 1, "MISSING", "a section has one or two '::: keep' blocks: the line to remember, true without the rest of the page." if not keeps else "more than two '::: keep' blocks. Keep only what matters most.")
    for b in keeps:
        n = len(build.MATH.sub("x", b.text).split())
        if n > 35:
            add(b.line, "RUSHED", f"a keep of {n} words is not remembered. At most 35.")
    recall = [b for b in doc.blocks if b.kind == "recall"]
    first = next((b.line for b in doc.blocks if b.kind == "define"), 10**9)
    if here and (not recall or recall[0].line > first):
        add(1, "MISSING", "open with a '::: recall' before the first definition: one question on an earlier section, then 'answer: ...'.")
    for b in recall:
        if "\nanswer:" not in b.text:
            add(b.line, "FORMAT", "a recall is a question, then a line 'answer: ...'.")
    plan = planned_changes(chapter)
    if plan:
        name = doc.name[:-3]
        what = plan.get(name)
        if what is None:
            add(1, "FORMAT", f"tree.md does not say what changes in {name}. Under its heading write 'changes: value', 'changes: movement', both, or 'changes: nothing'.")
        used = {f.lang for f in doc.fences}
        for w in what or []:
            if CHANGES[w][0] and not used & CHANGES[w][0]:
                add(1, "MISSING", f"tree.md says '{w}' changes here, so the reader needs {CHANGES[w][1]}.")


BEFORE = re.compile(r"\b(before|until|earlier|instead of|replac\w+|without|in place of|used to|older|first (?:published|released|appeared))\b", re.I)
LIMIT = re.compile(r"\b(not|never|avoid|leave|unless|only (?:when|if|for)|wrong|worse|too|except|but)\b", re.I)


def purpose(doc, opening, add):
    """Readers want to know what a thing is for, and the forms that books leave out. A 'why' and a 'craft' that say nothing are worse than none."""
    whys, n = [b for b in doc.blocks if b.kind == "why"], 0
    for b in whys:
        words = len(build.MATH.sub("x", b.text).split())
        n = max(n, words)
        if words < 60:
            add(b.line, "SHALLOW", f"a 'why' of {words} words cannot say what came before, what this replaced, who uses it and where it is the wrong choice. Use 60 to 200.")
        elif not BEFORE.search(b.text):
            add(b.line, "SHALLOW", "this 'why' does not say what people did before, or do without it. That is what makes the purpose clear.")
        elif not LIMIT.search(b.text):
            add(b.line, "SHALLOW", "this 'why' does not say where it is the wrong choice.")
    if opening and whys and n < 180:
        add(whys[0].line, "SHALLOW", f"the first section of a book introduces the subject itself: its history, what it replaced, what is special about it, what it is used for in industry and where another tool is better. {n} words are too few; use at least 180, with sources.")
    fences = {f.block.line for f in doc.fences if f.block}
    for b in doc.blocks:
        if b.kind == "craft":
            if b.line not in fences and "`" not in b.text:
                add(b.line, "SHALLOW", "a 'craft' shows the form itself: its syntax, or the exact command.")
            elif len(b.text.split()) < 50 or not LIMIT.search(b.text):
                add(b.line, "SHALLOW", "a 'craft' says what the form is for, shows two uses, and says when to leave it.")


def practice_standard(doc, add):
    """What every exercises.md has: a question that asks for a judgement, hints, and a way to check without the author."""
    qs = {b.args[1]: b for b in doc.blocks if b.kind == "q" and len(b.args) > 1}
    answers = {b.args[0]: b for b in doc.blocks if b.kind == "a" and b.args}
    if not any(b.args[0] == "judge" for b in qs.values()):
        add(1, "SHALLOW", "no '::: q judge' exercise. Ask which method, design or setting fits a case, and why.")
    for i, b in qs.items():
        if b.args[0] in ("build", "judge") and not re.search(r"^hint:", b.text, re.M):
            add(b.line, "LOST", f"'{i}' has no 'hint: ...' for a reader who is stuck.")
        if b.args[0] in ("build", "fix") and i in answers and not any(f.block is b and "check" in f.args for f in doc.fences) and not re.search(r"\bcheck", answers[i].text, re.I):
            add(b.line, "IMPRACTICAL", f"the reader cannot tell whether their '{i}' is right. Add a starter and a check file, or say in the answer how to check it.")
    if sum(f.lang == "python" for f in doc.fences) >= 5 and not any("check" in f.args for f in doc.fences):
        add(1, "IMPRACTICAL", "no exercise checks itself. Give at least one '```python starter file=NAME.py' and '```python check file=check_NAME.py'.")


def lines_of(doc):
    """(line, kind, text, block) for everything a reader meets. kind: prose, tex, code:LANG, words."""
    at = doc.fence_at()
    owner = {n: b for b in doc.blocks for n in range(b.line, b.end + 1)}
    for n, line in enumerate(doc.lines, 1):
        f, b = at.get(n), owner.get(n)
        if f:
            if n in (f.line, f.end):
                continue
            if f.lang == "derive" and not line.startswith(("title:", "alt:")):
                p = line.split("||")
                yield n, "tex", p[0], b
                yield n, "prose", " ".join(p[1:]), b
            elif f.lang in ("diagram", "plot", "steps", "try"):
                m = re.match(r"^\s*-?\s*(?:caption|say|title|note)\s*:\s*(.+)$", line)
                if m:
                    yield n, "prose", m[1], b
            elif f.lang in ("play", "scene"):
                for m in re.finditer(r"\b(?:say|title|do|then|name)\s*:\s*(\"(?:[^\"\\]|\\.)*\"|'[^']*'|[^,}\"'][^}]*)", line):
                    yield n, "prose", build.MATH.sub(" ", m[1].strip("\"'")), b
            elif f.lang == "output":
                continue
            elif n > f.line + f.body.count("\n") and f.notes:
                yield n, "prose", re.sub(r"^\s*[\d-]+\s*:", "", line), b
            elif "check" in f.args:
                continue
            elif f.lang == "trace" or f.lang in ("python", *COMMANDS):
                yield n, "code:" + ("python" if f.lang == "trace" else f.lang), line, b
        elif not line.startswith((":::", "#")):
            for m in build.MATH.finditer(line):
                yield n, "tex", m[1] or m[2], b
            yield n, "prose", build.MATH.sub(" ", line), b


def definitions(doc, terms):
    """term id -> line on which this file defines it."""
    out = {}
    for b in doc.blocks:
        if b.kind == "define" and b.args:
            out.setdefault(b.args[0], b.line)
        elif b.kind == "words":
            for i, row in enumerate(b.text.splitlines(), b.line + 1):
                if "|" in row:
                    heads = {re.sub(r"[`*$]", "", x).strip().lower() for x in [row.split("|")[0], *re.split(r",|/", row.split("|")[0])]}
                    raw = row.split("|")[0]
                    for tid, t in terms.items():
                        names = {re.sub(r"[`*$]", "", str(w)).strip().lower() for w in [t.get("name", ""), *t.get("words", [])]}
                        if tid not in out and (heads & names - {""} or t.get("name", "").strip() == raw.strip()):
                            out[tid] = i
    fences = doc.fence_at()
    for i, line in enumerate(doc.lines, 1):  # '**Term** is ...' in a sentence defines a small term where it stands
        if "**" in line and i not in fences and not line.startswith((":::", "#", "**Step")):
            for bold in re.findall(r"\*\*(.+?)\*\*", line):
                plain = re.sub(r"[`*$]", "", bold).strip(" .,:").lower()
                for tid, t in terms.items():
                    if t.get("kind") != "key" and tid not in out and plain in {re.sub(r"[`*$]", "", str(w)).strip().lower() for w in [t.get("name", ""), *t.get("words", [])]}:
                        out[tid] = i
    return out


COMMANDS = ("bash", "ios", "powershell", "cmd")
SOURCE = re.compile(r"^(https?://\S+?), (.*\w.*), ((?:19|20)\d\d(?:-\d\d){0,2})$")


def samples(book, doc, add):
    """An output that no run has produced says where it comes from. Otherwise it may be invented, and a reader would trust it."""
    ran = {id(j["out"]) for j in runner.jobs(doc)[0] if j["out"]}
    path, flat = os.path.join(book.dir, "research.md"), lambda s: " ".join(s.split())
    notes = open(path, encoding="utf-8").read() if os.path.exists(path) else ""
    lines = {flat(l) for l in notes.splitlines()}
    for a, b in zip(doc.fences, doc.fences[1:]):
        if b.lang == "text" and "file" not in b.opts and a.block is b.block and (a.lang in COMMANDS[1:] or "norun" in a.opts) and not "".join(doc.lines[a.end:b.line - 1]).strip():
            add(b.line, "SAMPLE", "what a command shows stands in ```output, with its source.")
    for f in doc.fences:
        if f.lang != "output" or id(f) in ran:
            continue
        kind = f.block.kind if f.block else ""
        if f.opts.get("made"):
            if kind not in ("q", "a", "example"):
                add(f.line, "SAMPLE", "a made-up output may stand only in a question or an example. In the text show a real one with its source.")
            continue
        if "source" not in f.opts:
            add(f.line, "SAMPLE", "this output did not come from a run on this machine. Say where it is from: ```output source=\"https://ADDRESS, Windows 11, 2026-12\" (the page of research.md that shows it), or made=\"for this exercise\" in a question. If you have no real one, leave it out and say in words what to look for.")
            continue
        m = SOURCE.match(f.opts["source"])
        if not m:
            add(f.line, "SAMPLE", "write the source as address, version, date: source=\"https://ADDRESS, Windows 11, 2026-12\".")
            continue
        if not re.search(re.escape(m[1]) + r"(?![\w/#?=&%-]|\.\w)", notes):
            add(f.line, "SAMPLE", f"research.md does not name {m[1]}. Use a page that the research has read.")
        for l in f.body.splitlines():
            if flat(l) not in lines and flat(l) not in ("", "..."):
                add(f.line, "SAMPLE", f"research.md does not show '{flat(l)[:60]}'. Copy the sample from the research as it stands there; leave lines out with '...'.")
                break


def check_section(book, chapter, path, write=False, run=True):
    """-> list of (line, code, message)."""
    err = []
    add = lambda n, code, msg: err.append((n, code, msg))
    if write:
        runner.run_doc(path, write=True, preset=presets(chapter, path), library=earlier_files(chapter, path), going=going(chapter, path))
    doc = parse(path)
    for n, msg in doc.problems:
        add(n, "FORMAT", msg)
    numbered = bool(re.match(r"^\d\d-", doc.name))
    files = chapter.section_files()
    order = {os.path.basename(p): i for i, p in enumerate(files)}
    here = order.get(doc.name, len(files))

    # ---- terms: known, defined here, defined too late, never defined
    earlier = {}
    for c in book.chapters:
        if c.id == chapter.id:
            break
        for tid, t in c.terms.items():
            earlier[tid] = t
    terms = chapter.terms
    before = set()
    for p in files[:here]:
        before |= set(definitions(parse(p), terms))
    mine = definitions(doc, terms)
    for b in doc.blocks:
        if b.kind in ("define", "remind") and (not b.args or b.args[0] not in {**terms, **earlier}):
            add(b.line, "UNDECLARED", f"'::: {b.kind} {' '.join(b.args)}' names no term in terms.yaml.")
    finders = [Finder(k, t) for k, t in terms.items()]
    known = [Finder(k, t) for k, t in earlier.items()]
    cover_code = lambda s, n: any(s in f.code for f in known) or any(s in f.code and (f.id in before or mine.get(f.id, 10**9) <= n) for f in finders)
    reported, seen_lex = set(), set()
    lex = lexicon()
    all_words = [f for f in finders + known if f.re]
    lex_re = re.compile(r"(?<![\w-])(" + "|".join(sorted((re.escape(w).replace(r"\ ", r"[\s-]+") for w in lex), key=len, reverse=True)) + r")(s|es)?(?![\w-])", re.I)
    code_seen_line = {}
    for f in doc.fences:
        lang = "python" if f.lang == "trace" else f.lang
        if f.lang in ("python", "trace", *COMMANDS) and f.opts.get("expect") != "ignore" and "check" not in f.args:
            for s in symbols(f.body.split("\n---\n")[0], lang):
                code_seen_line.setdefault(s, f.line)
    library = earlier_files(chapter, path)
    ours = {os.path.splitext(f)[0] for f in library}
    for f in doc.fences:
        for mod, names in re.findall(r"^\s*(?:from (\w+) )?import (.+)$", f.body, re.M) if f.lang == "python" else []:
            for m in [mod] if mod else [x.split()[0] for x in names.split(",")]:
                if m in ours:
                    ours |= {x.strip().split(" as ")[-1] for x in names.split(",")}
                    if re.search(r"^(?:print\(|for |while )", library[m + ".py"], re.M):
                        add(f.line, "RUSHED", f"importing {m}.py runs its test lines again and buries the new output. Put the functions to be reused in a file that shows nothing, such as tools.py, and import from that.")
    for s, n in sorted(code_seen_line.items(), key=lambda x: x[1]):
        if s in ours:
            continue
        if not cover_code(s, n):
            late = next((f.id for f in finders if s in f.code), None)
            add(n, "UNDECLARED", f"code uses '{s}' " + (f"before '{late}' explains it (line {mine[late]})." if late in mine else f"but '{late}' is not defined yet." if late else "and no term covers it. Add it to a term's 'code:' list and explain it in a words table."))
    for n, kind, text, block in lines_of(doc):
        if kind == "tex":
            for s in sorted(tex_symbols(text)):
                ok = any(s in f.tex for f in known) or any(s in f.tex and (f.id in before or mine.get(f.id, 10**9) <= n or (block and block.kind == "define" and block.args[:1] == [f.id])) for f in finders)
                if not ok and ("tex", s) not in reported:
                    reported.add(("tex", s))
                    add(n, "UNDECLARED", f"the symbol '{s}' appears in maths before anything says what it stands for. Put it in a term's 'tex:' list and explain it first.")
            continue
        if kind != "prose":
            continue
        clean = re.sub(r"`[^`]*`|\]\([^)]*\)|https?://\S+", " ", text)
        for f in finders:
            if f.id in before or f.id in reported or not f.re:
                continue
            m = f.re.search(clean)
            if m and n < mine.get(f.id, 10**9) and not (block and block.kind == "define" and block.args[:1] == [f.id]):
                reported.add(f.id)
                where = f"defined on line {mine[f.id]}" if f.id in mine else "not defined yet"
                add(n, "UNDECLARED", f"'{m[0]}' is used, but '{f.id}' is {where}. Define it first, or use everyday words here.")
        rest = clean
        for f in all_words:
            rest = f.re.sub(" ", rest)
        for m in list(lex_re.finditer(rest)) + ([] if block and block.kind == "why" else list(ACRONYM.finditer(rest))):  # a 'why' may name NASA or CWI
            w = m[0].lower()
            if w not in seen_lex and m[0] not in EVERYDAY:
                seen_lex.add(w)
                add(n, "UNDECLARED", f"'{m[0]}' is a technical word that terms.yaml does not cover. Add it and explain it first, or say it in everyday words.")
    if numbered:
        for tid, t in terms.items():
            if t.get("at") == here + 1 and tid not in mine:
                add(1, "UNDECLARED", f"terms.yaml says this section defines '{tid}', but it does not.")
            if tid in mine:
                for need in t.get("needs") or []:
                    if need in terms and need not in before and mine.get(need, 10**9) > mine[tid]:
                        add(mine[tid], "UNDECLARED", f"'{tid}' is explained with '{need}', which comes later. Swap them.")
            if t.get("kind") == "key" and tid in mine and not any(b.kind == "define" and b.args[:1] == [tid] for b in doc.blocks):
                add(mine[tid], "WEAK", f"'{tid}' is a key term, so it needs its own '::: define {tid}' block.")
            if t.get("figure") and tid in mine and not any(tid in f.opts.get("for", "").split(",") for f in doc.fences):
                add(mine[tid], "WEAK", f"'{tid}' needs a figure. Add for={tid} to the diagram, plot or player that shows it.")
        used_earlier = set()
        reminded = {b.args[0] for p in files[:here + 1] for b in parse(p).blocks if b.kind == "remind" and b.args}
        prose = " ".join(t for _, k, t, _ in lines_of(doc) if k == "prose")
        rests_on = {n for tid in mine for n in terms[tid].get("needs") or []}  # 'variable' in chapter 4 needs no box; the page explains every underlined word
        for f in known:
            if f.id in rests_on and f.t.get("kind") == "key" and f.id not in terms and f.id not in reminded and f.re and f.re.search(prose):
                used_earlier.add(f.id)
        boxes = [b for b in doc.blocks if b.kind == "remind"]
        if len(boxes) > 2:
            add(boxes[2].line, "RUSHED", "more than two '::: remind' boxes. Keep those for the ideas this section builds on; the page explains every other known word where it is underlined.")
        for tid in sorted(used_earlier)[: max(0, 2 - len(boxes))]:
            add(1, "UNDECLARED", f"this section builds on '{tid}' from an earlier chapter. Add '::: remind {tid}' with one line on what it means.")

    # ---- required parts
    kinds = Counter(b.kind for b in doc.blocks)
    second = format2.on(book)
    if numbered and second:
        format2.section(book, chapter, doc, here, add)
        format2.folds(book, doc, terms, add)
    if numbered and not second:
        for k, why in (("problem", "Open on the problem this section solves."), ("define", "Give the main idea a Definition block."), ("example", "Work one problem in full."),
                       ("inside", "Show how it works underneath and why it was designed so."), ("why", "Say why this idea or tool exists: what people did before it, what it replaced, who uses it today, and where it is the wrong choice."), ("real", "Give the reader something to do for real.")):
            if not kinds[k]:
                add(1, "SHALLOW" if k == "inside" else "MISSING", f"no '::: {k}' block. {why}")
        asked = {b.args[0] for b in doc.blocks if b.kind == "q" and b.args}
        for k in QUESTIONS:
            if k not in asked:
                add(1, "MISSING", f"no '{k}' question.")
    if numbered:
        for b in doc.blocks:
            if b.kind in ("inside", "real", "mistake", "why", "craft") and not b.args:
                add(b.line, "FORMAT", f"give '::: {b.kind}' a title that says what it is about, such as '::: {b.kind} {dict(inside='Why the mask starts from the left', real='Read your own address', mistake='Adding before squaring', why='Before there were masks', craft='Let ipcalc do it')[b.kind]}'.")
        standard(doc, chapter, here, add)
        purpose(doc, book.chapters[0].id == chapter.id and not here, add)
    if doc.name == "exercises.md":
        practice_standard(doc, add)
        if second:
            format2.exercises(book, chapter, doc, add)
    questions(doc, chapter, add)
    repeats(doc, chapter, path, {k: v for k, v in library.items() if from_before(chapter).get(k) != v}, add)

    # ---- too fast
    pace(doc, add, set().union(*(forms_in(parse(p)) for p in files[:here])), {l.strip() for body in library.values() for l in body.splitlines()})
    # ---- not practical
    for b in doc.blocks:
        if b.kind == "real":
            inner = [f for f in doc.fences if f.block is b]
            if not any(f.lang in ("bash", "ios", "python", "c", "sql", "java", "js", "text", "cpp") for f in inner) and len(re.findall(r"^\d+\. ", b.text, re.M)) < 3:
                add(b.line, "IMPRACTICAL", "gives nothing to do. Add the exact commands, code or numbered actions.")
            if not any(f.lang == "output" for f in inner) and not re.search(r"\b(should see|(?<!if )you see|shows|appears|prints|reports|answers)\b", b.text, re.I):
                add(b.line, "IMPRACTICAL", "does not say what the reader should see when it works.")
            if not re.search(r"\b(if you see|if it|if the|if nothing|if you get|instead)\b", b.text, re.I):
                add(b.line, "IMPRACTICAL", "does not say what to check when the result is different.")
    # ---- voice
    for n, kind, text, _ in lines_of(doc):
        if kind == "prose":
            for w in FILLER + HYPE:
                if re.search(rf"\b{w}\b", text, re.I):
                    add(n, "LOST" if w in FILLER else "VOICE", f"'{w}': " + ("write the step or the reason it hides." if w in FILLER else "say the fact plainly."))
            if re.search(r"\bfile=\w", text):
                add(n, "LOST", "'file=' is a mark for the scripts; the reader sees only the file's name. Say which file the block goes into.")
            if re.search(r"\bbooks/[\w-]+/|\blabs/[\w-]+/|computer where this book was", text):
                add(n, "IMPRACTICAL", "sends the reader to a folder on your machine. The page itself offers every lab file for download: say 'the files at the end of this lab'.")
    if book.meta.get("jobs"):
        samples(book, doc, add)
    # ---- figures draw, programs run
    runner.before_trace(doc, library, going(chapter, path))
    for f in doc.fences:
        if f.lang in build.widgets_and_figures:
            try:
                build.fence_html(f)
            except draw.DrawError as e:
                add(e.line, "FIGURE", str(e))
    if run:
        for n, msg in runner.run_doc(path, preset=presets(chapter, path), library=earlier_files(chapter, path), going=going(chapter, path))[0]:
            add(n, "CODE", msg)
    return sorted(set(err))


def earlier_files(chapter, path):
    name = os.path.basename(path)
    return {**from_before(chapter), **runner.saved_files(p for p in chapter.section_files() if not re.match(r"^\d\d-", name) or os.path.basename(p) < name)}


def going(chapter, path):
    """Programs that earlier sections of this chapter have begun. Exercises and lab start their own."""
    name = os.path.basename(path)
    return runner.saved_files(p for p in chapter.section_files() if os.path.basename(p) < name) if re.match(r"^\d\d-", name) else {}


def from_before(chapter):
    """What the reader has from the chapters this one needs: the programs and data of their sections, then the files of their labs."""
    out = {}
    for cid in chapter.book.required(chapter.id):
        c = chapter.book.chapter(cid)
        out.update(runner.saved_files(c.section_files()))
        out.update({k: v for k, v in presets(c, "lab.md").items() if "broken" not in k})
    return out


def borrowed(doc, chapter):
    """The files of earlier chapters that this page's programs import or open, with what those import in turn."""
    old, code = from_before(chapter), "\n".join(f.body for f in doc.fences if f.lang in runner.RUNNABLE or f.lang == "trace")
    own = {f.opts["file"] for f in doc.fences if f.opts.get("file")} | set(runner.saved_files(chapter.section_files()))
    out, todo = {}, [code]
    while todo:
        text = todo.pop()
        for name, body in old.items():
            if name not in out and name not in own and re.search(rf"^\s*(?:from|import)\s+{re.escape(name[:-3])}\b" if name.endswith(".py") else rf"[\"' ]{re.escape(name)}\b", text, re.M):
                out[name] = body
                todo.append(body)
    return out


def presets(chapter, path):
    """Files the lab ships with, so its commands can run."""
    if os.path.basename(path) != "lab.md":
        return {}
    d, out = os.path.join(chapter.book.dir, "labs", chapter.id), {}
    for folder, _, names in os.walk(d):
        for name in names:
            p = os.path.join(folder, name)
            if os.path.getsize(p) < 1 << 20:
                try:
                    out[os.path.relpath(p, d)] = open(p, encoding="utf-8").read()
                except UnicodeDecodeError:
                    pass
    return out


def lab_files(folder):
    """Run every program the lab ships. One with 'broken' in its name must fail or is allowed to be wrong; the rest must run."""
    names = {}
    for f in sorted(os.listdir(folder)):
        p = os.path.join(folder, f)
        if os.path.isfile(p) and os.path.getsize(p) < 1 << 20:
            try:
                names[f] = open(p, encoding="utf-8").read()
            except UnicodeDecodeError:
                pass
    out = []
    for f, code in names.items():
        net = f.endswith(".sh")
        lang = {".py": "python", ".sh": "bash", ".js": "js", ".c": "c", ".cpp": "cpp"}.get(os.path.splitext(f)[1])
        if not lang or "broken" in f or re.search(r"us: not run", code):
            continue
        why = runner.refused(code, net)
        if why:
            out.append(f"lab file {f} was not run: {why}. Change it, or write '# us: not run, REASON' in it.")
            continue
        got, status = runner.execute_net("", code) if net and runner.net_ready() else runner.execute(lang, names, f)
        if status and not (lang == "python" and "EOFError" in got and re.search(r"\binput\(", code)):  # it got as far as its question; lab.md runs it with answers
            out.append(f"lab file {f} fails: {got.splitlines()[-1] if got else 'no message'}")
    return out


def functions(code):
    """name -> its text without comments and blank lines"""
    out = {}
    for m in re.finditer(r"^def (\w+)\(.*?(?=^\S|\Z)", code, re.M | re.S):
        out[m[1]] = "\n".join(l.split("#")[0].rstrip() for l in m[0].splitlines() if l.split("#")[0].strip())
    return out


def repeats(doc, chapter, path, library, add):
    """Work done twice: a function written again, a question asked again, a program nobody named."""
    earlier = {}
    for name, body in library.items():
        for fn, text in functions(body).items():
            earlier.setdefault(fn, (name, text))
    mine = {f.opts["file"] for f in doc.fences if f.opts.get("file")}
    lab = os.path.join(chapter.book.dir, "labs", chapter.id)
    there = mine | set(library) | (set(os.listdir(lab)) if os.path.isdir(lab) else set())
    told = set()
    for f in doc.fences:
        if f.lang == "python" and not (f.block and f.block.kind in ("q", "a")):
            for fn, text in functions(f.body).items():
                if fn in earlier and earlier[fn][1] != text and fn not in told and not {"full"} & set(f.args) and "again" not in f.opts and os.path.basename(path) != "lab.md":
                    told.add(fn)
                    add(f.line, "RUSHED", f"'{fn}' was written differently in {earlier[fn][0]}. Give a function its final form the first time and import it, or choose another name. If the change is the lesson, say so to the reader and add again=\"reason\".")
        if f.lang == "bash" and f.block and f.block.kind not in ("q", "a"):
            for name in re.findall(r"\bpython3? ([\w-]+\.py)\b", f.body):
                if name not in there and name not in told and not re.search(rf"\b(as|called|named|file)\b[^.\n]*`{re.escape(name)}`", "\n".join(doc.lines[: f.line])):
                    told.add(name)
                    add(f.line, "LOST", f"runs {name}, but nothing told the reader which program to save under that name. Put file={name} on its code block.")
    if os.path.basename(path) == "exercises.md":
        ask = lambda d: [(b, " ".join(re.findall(r"\w+", b.text.lower()))) for b in d.blocks if b.kind == "q"]
        old = [(b, t, os.path.basename(p)) for p in chapter.section_files() for b, t in ask(parse(p))]
        for b, t in ask(doc):
            for o, u, where in old:
                if len(t) > 30 and difflib.SequenceMatcher(None, t, u).ratio() > .72:
                    add(b.line, "UNSEEN", f"asks again what question '{o.args[1] if len(o.args) > 1 else ''}' in {where} asked. Change the task, not the wording.")
                    break


def questions(doc, chapter, add):
    before = chapter.book.chapters[: [c.id for c in chapter.book.chapters].index(chapter.id)]  # a mixed problem may need a method of an earlier chapter
    examples = {b.args[0] for c in [*before, chapter] for p in c.section_files() for b in parse(p).blocks if b.kind == "example" and b.args}
    answers, seen = {b.args[0]: b for b in doc.blocks if b.kind == "a" and b.args}, set()
    for b in doc.blocks:
        if b.kind == "example" and len(b.args) < 2:
            add(b.line, "FORMAT", "write '::: example ID Title'.")
        if b.kind != "q":
            continue
        if len(b.args) < 2:
            add(b.line, "FORMAT", "write '::: q KIND ID like=EXAMPLE-ID'.")
            continue
        kind, qid = b.args[:2]
        if qid in seen:
            add(b.line, "FORMAT", f"question id '{qid}' is used twice.")
        seen.add(qid)
        if qid not in answers:
            add(b.line, "MISSING", f"question '{qid}' has no '::: a {qid}'.")
        elif len(re.findall(r"\w+", answers[qid].text)) < 25:
            add(answers[qid].line, "LOST", f"the answer to '{qid}' is too short to teach. Give the result and the reasoning.")
        for ex in filter(None, b.opts.get("like", "").split(",")):
            if ex not in examples:
                add(b.line, "UNSEEN", f"'{qid}' practises '{ex}', but no section has '::: example {ex}'.")
        if kind != "lab" and not b.opts.get("like"):
            add(b.line, "UNSEEN", f"'{qid}' does not say which worked example taught its method. Add like=EXAMPLE-ID.")


NAMED = {"netns", "dev", "name", "master", "exec", "-n", "-I", "add", "set", "del", "interface", "vlan", "hostname"}  # the word after these is a name
VERBS = {"add", "del", "set", "show", "get", "exec", "replace", "type", "name", "netns", "dev", "link", "addr", "route", "neigh", "default", "via", "master", "peer", "up", "down", "bridge", "veth"}


def command_form(line):
    """A command without its names, numbers and addresses: 'ip link set p1 up' and 'ip link set p2 up' are one form."""
    out = []
    for w in line.split():
        if out and out[-1] in NAMED and w not in VERBS or re.search(r"\d", w):
            w = "X"
        out.append(w)
    return " ".join(out)


def forms_in(doc):
    return {command_form(l.strip()) for f in doc.fences if f.lang in COMMANDS for l in f.body.splitlines() if l.strip()}


def pace(doc, add, forms=(), met=()):
    """What can be measured about going too fast."""
    seen, forms, before = set(), set(forms), None
    for f in doc.fences:
        if f.lang not in ("python", "c", "cpp", "java", "js", "sql", "asm", *COMMANDS):
            if f.lang not in ("output", "text"):
                before = None
            continue
        kind = f.block.kind if f.block else ""
        lines = {l.strip() for l in f.body.splitlines() if l.strip() and not l.strip().startswith("#")}
        new = lines - seen
        seen |= lines
        if "full" in f.args:
            new -= set(met)  # an earlier section or chapter has shown them
            if new:
                add(f.line, "RUSHED", f"the full program has {len(new)} lines the reader has not seen, such as '{sorted(new)[0]}'. Build them up first.")
        elif kind not in ("q", "a") and len(new) > 10:
            add(f.line, "RUSHED", f"{len(new)} new lines of code at once (limit 10). Split the block and run each part.")
        if f.lang in COMMANDS:
            fresh = {command_form(l) for l in lines} - forms
            forms |= fresh
            if kind not in ("q", "a") and len(fresh) > 4:
                add(f.line, "RUSHED", f"{len(fresh)} new forms of command at once (limit 4). Split the block, and say what each part of a new command does.")
        elif kind == "a" and len(new) > 25:
            add(f.line, "RUSHED", f"the answer shows {len(new)} new lines at once (limit 25). Build it in two parts.")
        if before and kind not in ("q", "a"):
            between = re.findall(r"\w+", " ".join(l for i, l in enumerate(doc.lines[before.end:f.line - 1], before.end + 1) if not any(x.line <= i <= x.end for x in doc.fences) and not l.startswith(":::")))
            if len(between) < 12:
                add(f.line, "RUSHED", "two code blocks in a row with almost no words between them. Say what the first did and what this one is for.")
        before = f
    fences = doc.fence_at()
    for b in doc.blocks:
        if b.kind != "example":
            continue
        steps = [(n, l) for n, l in enumerate(doc.lines[b.line:b.end - 1], b.line + 1) if re.match(r"^\*\*Step \d+", l)]
        derived = any(f.block is b and f.lang in ("derive", "steps", "trace") for f in doc.fences)
        if len(steps) < 2 and not derived:
            add(b.line, "RUSHED", "a worked example needs '**Step 1. ...**' lines (or a derive, steps or trace player), one move in each.")
        for (n, l), nxt in zip(steps, [s[0] for s in steps[1:]] + [b.end]):
            body = " ".join(doc.lines[i - 1] for i in range(n, nxt) if i not in fences)
            words = len(re.findall(r"\w+", re.sub(r"\$[^$]*\$", "", body)))
            if nxt != b.end and words > 120:
                add(n, "RUSHED", f"this step takes {words} words, so it makes more than one move. Split it.")
            if not REASON.search(re.sub(r"^\*\*.*?\*\*", "", body)):
                add(n, "LOST", "this step does not say why it is needed or allowed.")
            if len(re.findall(r"\$\$", body)) > 4:
                add(n, "RUSHED", "more than two displayed formulas in one step. Use a derive player.")
        if not re.search(r"\bcheck\b", b.text, re.I):
            add(b.line, "LOST", "the example never checks its answer.")
    worked = [b for b in doc.blocks if b.kind == "example"]
    if worked and re.match(r"^\d\d-", doc.name) and not any(re.search(r"\bmistake\b", b.text, re.I) or b.kind == "mistake" for b in doc.blocks):
        add(worked[0].line, "LOST", "nothing in this section names the usual mistake. Say it once, where it belongs.")
    for f in doc.fences:
        if f.lang == "derive":
            for i, l in enumerate(f.body.splitlines(), f.line + 1):
                t = re.sub(r"\\(le|ge|ne)q?\b", "", l.split("||")[0])
                bare = re.sub(r"\\(?:text|mathrm|operatorname)\{[^}]*\}|_\{[^}]*\}|\\[A-Za-z]+", " ", t)
                if "||" in l and ("*" in bare or re.search(r"[A-Za-z]{4,}", bare)):
                    add(i, "FORMAT", "write the formula in TeX, so that it is set as maths: \\times for *, \\frac{a}{b}, \\text{slope} for words.")
                if "||" in l and len(re.findall(r"(?<![<>!:])=(?!=)", re.sub(r"_\{[^}]*\}", "", t))) > 1:
                    add(i, "RUSHED", "two equals signs in one line of a derivation. Give each its own line.")
    para, start = [], 0
    rows = {n for b in doc.blocks if b.kind == "words" for n in range(b.line, b.end + 1)}  # a table of words is not one long sentence
    for n, l in enumerate(doc.lines + [""], 1):
        if n in rows or n in fences or l.startswith("options:") or l.startswith((":::", "#", "|", "-", "*   ")) or re.match(r"^\d+\. ", l) or not l.strip():
            text = " ".join(para)
            para = []
            if len(text.split()) > 110:
                add(start, "RUSHED", f"a paragraph of {len(text.split())} words. Split it at the change of idea.")
            for s in re.split(r"(?<=[.!?])\s+", re.sub(r"\$[^$]*\$|`[^`]*`", "x", text)):
                if len(s.split()) > 36:
                    add(start, "RUSHED", f"a sentence of {len(s.split())} words: '{' '.join(s.split()[:7])} ...'. Split it.")
        else:
            start = start if para else n
            para.append(l)


def _check_job(job):
    folder, cid, path, write = job
    book = Book(folder)
    return check_section(book, book.chapter(cid), path, write)


def mends(chapter):
    """[(number of the flaw, file, the words that mended it)] from flaws.md. Trimming and later edits must keep them."""
    p = chapter.path("flaws.md")
    if not os.path.exists(p):
        return []
    with open(p, encoding="utf-8") as f:
        flaws = [l for l in f if l.startswith("- [")]
    return [(n, m[1], " ".join(m[2].split())) for n, l in enumerate(flaws, 1) if (m := re.search(r"-> fixed in (\S+) \"([^\"]+)\"", l))]


def check_chapter(book, chapter, write=False):
    """Everything a finished chapter needs. -> {file: errors}"""
    out = {}
    files = chapter.section_files()
    extras = [p for f in ("exercises.md", "lab.md", "capstone.md") if os.path.exists(p := chapter.path(f))]
    with cf.ProcessPoolExecutor(min(6, max(len(files + extras), 1), os.cpu_count() or 2), mp_context=mp.get_context("spawn")) as pool:  # sections do not depend on each other here
        results = list(pool.map(_check_job, [(book.dir, chapter.id, p, write) for p in files + extras]))
    for p, errors in zip(files + extras, results):
        out[os.path.basename(p)] = errors
        if not errors:
            passed(chapter, p, True)
    err = []
    add = lambda code, msg: err.append((0, code, msg))
    defined = set()
    for p in files:
        defined |= set(definitions(parse(p), chapter.terms))
    for tid in chapter.terms:
        if tid not in defined:
            add("UNDECLARED", f"terms.yaml lists '{tid}', but no section defines it.")
    crafts = sum(b.kind == "craft" for p in files for b in parse(p).blocks)
    small = format2.on(book) and format2.size(book) == "small"
    if format2.on(book):
        format2.chapter(book, chapter, [parse(p) for p in files], add)
    import flow
    import hard
    hard.faults(book, chapter, [parse(p) for p in files], [parse(p) for p in extras if p.endswith(("exercises.md", "lab.md"))] if any(p.endswith("exercises.md") for p in extras) else [], add)
    for n, name, words in mends(chapter):
        if not os.path.exists(chapter.path(name)) or words not in " ".join(open(chapter.path(name), encoding="utf-8").read().split()):
            add("LOST", f"flaw {n} of flaws.md was mended in {name} with the words '{words}', and they are gone. Put back what they explained, in a fold if there is no room. If it is still explained in other words, correct the quotation in flaws.md.")
    have, mine = flow.jobs(book), [str(j) for j in chapter.entry.get("job") or []]
    marked = {j for p in files + extras for b in parse(p).blocks for j in flow.marks(b)}
    if have and any(p.endswith("exercises.md") for p in extras):
        for j in mine:
            if j in have and j not in marked:
                add("MISSING", f"nothing here practises {j} ({have[j]['task']}). Give it an exercise, a '::: real' part or a step of the lab, and mark that: '::: q build e4 like=EXAMPLE job={j}' or '::: real job={j} Title'.")
        for j in sorted(marked - set(mine)):
            add("FORMAT", f"job={j}: this chapter's 'job:' list in book.yaml does not have {j}.")
    if files and not small and crafts < (len(files) + 1) // 2:
        add("SHALLOW", f"{crafts} '::: craft' blocks in {len(files)} sections. At least every second section teaches a form or habit that professionals use and textbooks leave out.")
    m = chapter.meta
    for k in ("can", "why", "summary", "thread", "archetypes"):
        if not m.get(k):
            add("MISSING", f"chapter.yaml has no '{k}'.")
    n = len(str(m.get("summary", "")).split())
    if m.get("summary") and not 120 <= n <= 230:
        add("FORMAT", f"the summary has {n} words. Aim for 150 to 200.")
    ids = {b.args[0] for p in files for b in parse(p).blocks if b.kind == "example" and b.args}
    ex = parse(chapter.path("exercises.md")) if os.path.exists(chapter.path("exercises.md")) else None
    asked = {b.args[1]: b for b in ex.blocks if b.kind == "q" and len(b.args) > 1} if ex else {}
    if not ex:
        add("MISSING", "no exercises.md.")
    for a in m.get("archetypes") or []:
        if a.get("example") not in ids:
            add("UNSEEN", f"archetype '{a.get('name')}' has no worked example '{a.get('example')}'.")
        if not a.get("exercises"):
            add("MISSING", f"archetype '{a.get('name')}' has no exercises.")
        for e in a.get("exercises") or []:
            if ex and e not in asked:
                add("MISSING", f"archetype '{a.get('name')}' names exercise '{e}', which is not in exercises.md.")
    if small and not os.path.exists(chapter.path("lab.md")):
        pass  # what a lab does stands in its '::: real' part
    elif not os.path.exists(chapter.path("lab.md")):
        add("MISSING", "no lab.md.")
    else:
        text = open(chapter.path("lab.md"), encoding="utf-8").read()
        for w in ("Run", "Change", "Break", "Extend", "Your own"):
            if not re.search(rf"^## .*\b{w}\b", text, re.M):
                add("MISSING", f"the lab has no '## {w}' step.")
        lab = os.path.join(book.dir, "labs", chapter.id)
        if not os.path.isdir(lab) or len(os.listdir(lab)) < 2:
            add("MISSING", f"labs/{chapter.id}/ needs the starter and the finished state after the steps, so that a stuck reader can go on.")
        else:
            err += [(0, "CODE", m) for m in lab_files(lab)]
    out["chapter"] = err
    return out


def stamp(chapter, path):
    """Only the file itself counts. A change to terms.yaml does not send the writer back to finished sections; the chapter gate looks at them all again at the end."""
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:16]


def passed(chapter, path, record=None):
    """Has this file passed the gate since it last changed? record=True stores a pass."""
    store = chapter.path(".passed.json")
    try:
        data = json.load(open(store))
    except (OSError, ValueError):
        data = {}
    name = os.path.basename(path)
    if record is not None:
        if record:
            data[name] = stamp(chapter, path)
        else:
            data.pop(name, None)
        json.dump(data, open(store, "w"), indent=1, sort_keys=True)
        return record
    return os.path.exists(path) and data.get(name) == stamp(chapter, path)


def gate_file(path, write=False):
    book, chapter, _ = locate(path)
    if not chapter:
        raise BookError(f"{path} is not a chapter file.")
    with open(path, encoding="utf-8") as f:
        before, when = f.read(), os.stat(path)
    if write:
        tidy(path, before)
    errors = check_section(book, chapter, path, write)
    if errors and write:  # leave the file as its writer knows it, so that nobody has to read it again; the outputs are in the reply
        with open(path, "w", encoding="utf-8") as f:
            f.write(before)
        os.utime(path, ns=(when.st_atime_ns, when.st_mtime_ns))
    passed(chapter, path, not errors)
    return errors


def tidy(path, text):
    """What a script can mend, nobody should be asked to mend: a question that names an example that does not exist, where there is only one."""
    ids = [b.args[0] for b in parse(path).blocks if b.kind == "example" and b.args]
    if len(ids) != 1 or not re.match(r"^\d\d-", os.path.basename(path)):
        return
    here = os.path.dirname(path)
    known = {b.args[0] for f in os.listdir(here) if re.match(r"^\d\d-.+\.md$", f) for b in parse(os.path.join(here, f)).blocks if b.kind == "example" and b.args}
    new = re.sub(r"^(::: q \w+ \S+)(?: like=(\S+))?[ \t]*$", lambda m: m[0] if m[2] and set(m[2].split(",")) <= known else f"{m[1]} like={ids[0]}", text, flags=re.M)
    if new != text:
        with open(path, "w", encoding="utf-8") as f:
            f.write(new)


def printed(passed_):
    """What the programs showed in the last run with --write."""
    out = [f"  line {n}{' ' + name if name else ''}:\n" + "\n".join("    | " + l for l in got.splitlines()[:30]) for n, name, got in runner.WROTE]
    runner.WROTE.clear()
    if not out:
        return ""
    return ("New output, now in the file. Read it here, not in the file:\n" if passed_ else "Output of the programs; it is pasted when the file passes:\n") + "\n".join(out)


def report(path, errors, limit=40):
    if not errors:
        return f"PASS {path}"
    out = [f"FAIL {path}: {len(errors)} to fix"]
    out += [f"  {n}: {code}: {msg}" for n, code, msg in errors[:limit]]
    if len(errors) > limit:
        out.append(f"  ... and {len(errors) - limit} more")
    return "\n".join(out)
