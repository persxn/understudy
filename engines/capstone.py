"""A project of the reader's own at the end of a level.

  us capstone BOOK [--level CHAPTER]    what the mentor needs to invent one: the reader, their strong and fading ideas, and what is worn out
  us capstone BOOK --check FOLDER       refuse a project that needs something not taught, repeats an earlier one, is on every beginner's list, or whose checks prove nothing

FOLDER is the chapter folder with capstone.md (the page) and capstone.yaml (what it is about). stages/capstone.md shows both.
"""
import os
import re

import gate
import reader
import runner
from book import BookError, load_yaml, parse

STAGE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "skills", "understudy", "stages", "capstone.md")
SHAPES = {"culprit": "find which one is to blame", "black box": "work out the rules of something from outside", "replay": "play a log again and find where it went wrong", "audit": "check whether a claim holds",
          "match": "say who or what belongs together", "forecast": "say what comes next, then compare", "compress": "say the same with less", "choice": "decide between two for a stated reason"}
# Everybody's first projects, and the ones a language model offers when it has no idea. Matched as whole words in title, question and pitch.
WORN = """to-do list, to-do app, todo, task manager, task tracker, calculator, hangman, guess the number, number guessing, guessing game, rock paper scissors, tic-tac-toe, password generator,
password manager, password checker, quiz, flashcard, weather app, weather dashboard, weather station, contact book, address book, phone book, notes app, note-taking, blog, chat app, chatbot, chat room, url shortener,
web scraper, currency converter, unit converter, temperature converter, countdown timer, pomodoro, stopwatch, alarm clock, digital clock, dice, coin flip, snake game, pong, tetris, minesweeper, sudoku,
memory game, typing test, typing speed, mad libs, magic 8 ball, word counter, palindrome, fizzbuzz, caesar cipher, email slicer, qr code, expense tracker, spending tracker, budget tracker, budget planner, habit tracker,
mood tracker, workout tracker, fitness tracker, calorie counter, water tracker, recipe app, recipe finder, meal planner, reading list, book collection, library management, inventory, student grades, grade book,
student management, bank account, atm, tip calculator, bmi, movie recommendation, music player, image gallery, portfolio site, shopping cart, e-commerce, twitter clone, netflix clone, iris, titanic, house prices, mnist, spam filter"""
WORN = sorted({" ".join(w.split()) for w in WORN.split(",")})
NEEDED = ("title", "wish", "pitch", "question", "material", "shape", "methods")
PARTS = (("brief", r"(?:the )?brief"), ("plan and first test", r"your plan and (?:your )?first test"), ("milestones", r"milestones"), ("own data", r"your own"), ("show it", r"show it"))


def flat(s):
    return " ".join(re.findall(r"[a-z0-9]+", str(s).lower()))


def worn(about, book):
    """The worn-out idea this one is, or None. The project of the book counts too."""
    text = f" {flat(' '.join(str(about.get(k, '')) for k in ('title', 'pitch', 'question')))} "
    own = re.sub(r"^(a|an|the) ", "", flat(str(book.meta.get("thread", "")).split(":")[0]))
    return next((w for w in [*WORN, *([own] if 0 < len(own.split()) < 5 else [])] if re.search(rf" {flat(w)}(s|es)? ", text)), None)


def earlier(books, but=None):
    """[(book, chapter id, capstone.yaml)] of every project written so far"""
    return [(b, c.id, about) for b in books for c in b.chapters if c.dir != but and (about := load_yaml(c.path("capstone.yaml")))]


def methods(chapters):
    return {str(a["name"]): a for c in chapters for a in c.meta.get("archetypes") or [] if a.get("name")}


def strongest(seen, names):
    """The reader's best kinds of problem, as (name, solved without the hint, tried), best first."""
    score = {}
    for t in seen["learn"]["tasks"]:
        name, rows = reader.plain(t["method"]), seen["answers"].get(t["ref"])
        if rows and name in names:
            s = score.setdefault(name, [0, 0])
            s[0] += rows[-1]["r"] == 3
            s[1] += 1
    return sorted(((n, a, b) for n, (a, b) in score.items() if a), key=lambda x: (-x[1] / x[2], -x[2]))[:3]


def pick(book, seen, cid=None):
    """(level title, last chapter, its chapters). Without cid: the last level that is written, and read if we know that."""
    found = [(str(l.get("title", l.get("id"))), ch[-1], ch) for l, ch in reader.levels(book) if ch]
    if cid:
        last = book.chapter(cid)
        return next((f for f in found if f[1].id == cid), (last.title, last, book.chapters[: book.chapters.index(last) + 1]))
    ready = [f for f in found if all(c.written for c in f[2]) and (not seen["any"] or set(reader.refs(book, f[2])) <= seen["read"])]
    if ready:
        return ready[-1]
    if found:
        raise BookError("no level of this book is finished yet. 'us reader show' says what is left. To start early: us capstone " + f"{book.slug} --level {found[0][1].id}")
    done = [c for c in book.chapters if c.written]
    if not done:
        raise BookError(f"{book.slug} has no written chapter yet.")
    return done[-1].title, done[-1], done


def packet(root, book, cid=None):
    seen = reader.look(root)
    title, last, chapters = pick(book, seen, cid)
    names = methods(book.chapters[: book.chapters.index(last) + 1])
    best, old = strongest(seen, names), earlier(seen["books"])
    fading = sorted((i for i in seen["ideas"] if i["state"] == "fading"), key=lambda i: 1 if i["recall"] is None else i["recall"])
    wishes, rel = reader.wishes(root), os.path.relpath(last.dir)
    out = [f"CAPSTONE for the level '{title}' of {book.title} ({', '.join(c.id for c in chapters)})\nWRITE {rel}/capstone.md and {rel}/capstone.yaml\nCHECK us gate {rel}/capstone.md --write, then us capstone {book.slug} --check {rel}"]
    if os.path.exists(last.path("capstone.md")):  # shortcut: one project a level; number the files when a reader asks for a second
        out.append("STOP: this level already has a project. Do not overwrite it. Offer to go on with it, or choose another level.")
    out += [open(STAGE, encoding="utf-8").read().strip(),
            "## The reader's own words\n" + (wishes or "Nothing is known. Ask one question and wait: What do you collect, argue about, or do every week?\nKeep the answer with: us reader wish \"THEIR WORDS\""),
            "## Strongest methods\n" + ("\n".join(f"- {n}: {a} of {b} solved without the hint" for n, a, b in best) if best else "Not known. Choose from the methods below, and say that you chose."),
            "## Fading ideas (let the project need one or two, if they fit)\n" + ("\n".join(f"- {reader.plain(i['name'])} ({i['ref'].split('/')[0]})" for i in fading[:8]) or "None known."),
            "## Methods taught up to here\n" + ("\n".join(f"- {n}: {a.get('method', '')}" for n, a in names.items()) or "none listed"),
            "## Projects already made (at most 60% of the methods may return, and never the same shape on the same material)\n"
            + ("\n".join(f"- {a.get('title')}: {a.get('question')} [{a.get('shape')}; {a.get('material')}; {', '.join(map(str, a.get('methods') or []))}]" + (" finished" if f"{b.slug}/{c}/capstone" in seen["answers"] else "") for b, c, a in old) or "none"),
            f"## Worn out: refused under any name\n{', '.join(WORN)}; and the book's own project: {book.meta.get('thread', '')}",
            "## Files the reader has\n" + (", ".join(gate.earlier_files(last, "capstone.md")) or "none"),
            "## What the reader can use, and nothing else\n" + reader.knows(seen, (book.slug, last.id))]
    return "\n\n".join(out)


def untaught(doc, chapter, seen):
    """Signs in the project's programs that no section the reader has read explains."""
    can = {str(s) for *_, t in reader.usable(seen, (chapter.book.slug, chapter.id)) for s in t.get("code") or []}
    where = {str(s): f"{b.slug}, '{c.title}'" for b in reversed(seen["books"]) for c in reversed(b.chapters) for t in c.terms.values() for s in t.get("code") or []}
    ours = {os.path.splitext(f)[0] for f in [*gate.earlier_files(chapter, "capstone.md"), *(f.opts["file"] for f in doc.fences if f.opts.get("file"))]}
    code = [f for f in doc.fences if f.lang in ("python", "bash", "ios", "trace") and "check" not in f.args]
    for f in code:
        for mod, names in re.findall(r"^\s*from (\w+) import (.+)$", f.body, re.M):
            ours |= {w for x in names.split(",") for w in x.split() if w != "as"} if mod in ours else set()
        ours |= {"." + n for n in re.findall(r"\bself\.(\w+)", f.body)}
    out, told = [], set()
    for f in code:
        for s in sorted(gate.symbols(f.body.split("\n---\n")[0], "python" if f.lang == "trace" else f.lang) - can - ours - told):
            told.add(s)
            out.append((f.line, f"needs '{s}', which the reader has not been taught here" + (f"; it is in {where[s]}. Do without it" if s in where else ". Do without it") + "."))
    return out


def check(root, folder):
    """-> [(line, message)]; empty when the project may be shown to the reader"""
    page = os.path.join(os.path.abspath(folder), "capstone.md")
    seen = reader.look(root)
    book, chapter = next(((b, c) for b in seen["books"] for c in b.chapters if os.path.realpath(c.dir) == os.path.realpath(os.path.dirname(page))), (None, None))
    if not chapter:
        raise BookError(f"{folder} is not the folder of a chapter in a book here (books/SLUG/chapters/ID).")
    about = load_yaml(chapter.path("capstone.yaml"))
    if not os.path.exists(page) or not isinstance(about, dict):
        raise BookError(f"{folder} needs both capstone.md and capstone.yaml.")
    out = [(0, f"capstone.yaml lacks '{k}'.") for k in NEEDED if not about.get(k)]
    if out:
        return out
    mine = [str(m) for m in about["methods"]] if isinstance(about["methods"], list) else [str(about["methods"])]
    # ---- is it new?
    if w := worn(about, book):
        out.append((0, f"worn out: this is the '{w}' everybody builds. Start again from what the reader said about their life."))
    if about["shape"] not in SHAPES:
        out.append((0, f"shape is one of: {', '.join(SHAPES)}."))
    if not str(about["question"]).strip().endswith("?"):
        out.append((0, "'question' must be a question, one whose answer nobody knows beforehand."))
    words = lambda a: {w for w in flat(a.get("material", "")).split() if len(w) > 3}
    for b, cid, old in earlier(seen["books"], chapter.dir):
        theirs = {str(m) for m in old.get("methods") or []}
        same = words(about) & words(old)
        if flat(old.get("title")) == flat(about["title"]) or old.get("shape") == about["shape"] and same and len(same) * 2 >= len(words(about) | words(old)):
            out.append((0, f"repeats '{old.get('title')}' ({b.slug}, {cid}): the same shape on the same material."))
        elif len(theirs & set(mine)) > .6 * len(set(mine)):
            out.append((0, f"repeats '{old.get('title')}' ({b.slug}, {cid}): {len(theirs & set(mine))} of its {len(set(mine))} methods are the same. Use others."))
    # ---- can the reader do it?
    taught = methods(book.chapters[: book.chapters.index(chapter) + 1])
    out += [(0, f"the method '{m}' is in no chapter up to {chapter.id}. Copy the names from chapter.yaml.") for m in mine if m not in taught]
    doc = parse(page)
    out += doc.problems + untaught(doc, chapter, seen)
    # ---- the plan comes first, and every milestone proves itself
    heads = [(n, l[3:].strip()) for n, l in enumerate(doc.lines, 1) if l.startswith("## ")]
    at = [next((n for n, h in heads if re.match(pattern, re.sub(r"^\d+\.\s*", "", h), re.I)), None) for _, pattern in PARTS]
    out += [(1, f"no part '## ...' for: {name}.") for (name, _), n in zip(PARTS, at) if n is None]
    if None not in at and at != sorted(at):
        out.append((1, "the parts come in this order: " + ", ".join(p for p, _ in PARTS) + "."))
    steps = [b for b in doc.blocks if b.kind == "q" and len(b.args) > 1]
    if not 3 <= len(steps) <= 5:
        out.append((1, f"{len(steps)} milestones; give three to five '::: q build mN'."))
    if steps and at[1] and steps[0].line < at[1]:
        out.append((steps[0].line, "a milestone comes before the reader's own plan and test."))
    if at[0] and at[1] and len(" ".join(doc.lines[at[0] : at[1] - 1]).split()) > 450:
        out.append((at[0], "the brief is longer than a page (450 words)."))
    for b in steps:
        if not {"starter", "check"} <= {a for f in doc.fences if f.block is b for a in f.args}:
            out.append((b.line, f"milestone '{b.args[1]}' has no starter and check, so the reader cannot tell whether it is reached."))
        if not re.search(r"^hint:", b.text, re.M):
            out.append((b.line, f"milestone '{b.args[1]}' has no 'hint: ...'."))
    data = {f.opts["file"]: f.body for f in doc.fences if f.lang in runner.DATA and f.opts.get("file")}
    return out + runner.self_checks(doc, {**gate.earlier_files(chapter, page), **data})


def offers(book):
    """What 'us next' adds when all is written: levels that are complete and have no project."""
    return "".join(f"\nOFFER a project for the level '{l.get('title', l.get('id'))}': ask the user whether they want one. If yes, follow skills/capstone/SKILL.md, which starts with 'us capstone {book.slug} --level {ch[-1].id}'."
                   for l, ch in reader.levels(book) if ch and all(c.written for c in ch) and not os.path.exists(ch[-1].path("capstone.md")))
