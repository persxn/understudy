"""What this reader knows, across all books, worked out from the progress file that a page saves.

  us reader import FILE             take in understudy-progress.json; nothing already known is lost
  us reader show                    what is solid, what is fading, what to read again
  us reader knows [--level BOOK CHAPTER]
                                    the ideas and code signs this reader can use, for whoever writes the next thing
  us reader wish "WORDS"            keep something the reader said: an interest, or what they want to learn
  us reader private                 fails if git would show the reader's folder to others

It lives in reader/, beside books/: log.jsonl, memory.json, knows.yaml, wishes.md. docs/contract.md holds the contract.
Progress files come from outside. Only their numbers and the names of known ideas are used, never their text.
"""
import html
import json
import math
import os
import re
import subprocess
import time
from collections import defaultdict

import yaml

import learn
from book import BookError, books

W = 0.1542  # the forgetting curve of FSRS-6, as in the page
F = 0.9 ** (-1 / W) - 1
WEAK = 0.8
DAY = 86400
STATES = ["used", "remembered", "fading", "read", "not met"]
day = lambda t: time.strftime("%Y-%m-%d", time.localtime(t))
plain = lambda h: html.unescape(re.sub(r"<[^>]+>", "", str(h)))
number = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def recall(stability, days):
    """How likely the reader still knows it, by FSRS-6."""
    return (1 + F * max(0, days) / stability) ** -W


def folder(root):
    d = os.path.join(root, "reader")
    os.makedirs(d, exist_ok=True)
    if not os.path.exists(os.path.join(d, ".gitignore")):  # the books may live in any repository, so the folder hides itself
        save(os.path.join(d, ".gitignore"), "*\n")
    return d


def save(path, text):
    with open(path + ".new", "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(path + ".new", path)


def stored(root):
    """-> (entries of the log, {"saved": seconds, "memory": {ref: state}})"""
    d = os.path.join(root, "reader")
    log, memory = os.path.join(d, "log.jsonl"), os.path.join(d, "memory.json")
    try:
        entries = [json.loads(l) for l in open(log, encoding="utf-8") if l.strip()] if os.path.exists(log) else []
        kept = json.load(open(memory, encoding="utf-8")) if os.path.exists(memory) else {}
    except ValueError as e:
        raise BookError(f"{d} holds a damaged file ({e}). Mend or remove it; nothing was changed.")
    return entries, {"saved": 0, "memory": {}, **kept}


def good_entry(x):
    return (isinstance(x, dict) and all(isinstance(x.get(k), str) and 0 < len(x[k]) < 300 for k in ("i", "ref")) and number(x.get("t")) and 0 <= x["t"] < 1e11
            and (x.get("k") in ("read", "undo") or x.get("k") in ("card", "task") and x.get("r") in (1, 2, 3, 4)))


def good_state(m):
    return isinstance(m, dict) and number(m.get("s")) and m["s"] > 0 and number(m.get("last")) and 0 <= m["last"] < 1e11


def take(root, path):
    """Merge a progress file. -> one line that says what happened"""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        raise BookError(f"cannot read {path}: {e}")
    if not isinstance(data, dict) or data.get("understudy") != 1 or not isinstance(data.get("log"), list) or not isinstance(data.get("memory", {}), dict):
        raise BookError(f"{path} is not a progress file of Understudy. On the page, choose 'Save progress' and give me the file it makes.")
    entries, kept = stored(root)
    theirs = {x["i"]: {k: x[k] for k in ("i", "t", "k", "ref", "r", "s", "ms") if k in x} for x in data["log"] if good_entry(x)}
    memory = {str(r): {k: m[k] for k in ("s", "d", "due", "last") if number(m.get(k))} for r, m in data.get("memory", {}).items() if good_state(m)}
    ours = {x["i"]: x for x in entries}
    if ours.keys() <= theirs.keys():
        kept["memory"] = memory
    elif not theirs.keys() <= ours.keys():  # shortcut: two devices went separate ways, so the later state of each card wins; loading both files in the page and saving again works it out exactly
        for r, m in memory.items():
            if r not in kept["memory"] or m["last"] > kept["memory"][r]["last"]:
                kept["memory"][r] = m
    new = [x for i, x in theirs.items() if i not in ours]
    kept["saved"] = max(kept["saved"], data["saved"] if number(data.get("saved")) and data["saved"] < 1e11 else 0)
    d = folder(root)
    save(os.path.join(d, "log.jsonl"), "".join(json.dumps(x) + "\n" for x in sorted([*entries, *new], key=lambda x: x["t"])))
    save(os.path.join(d, "memory.json"), json.dumps(kept))
    bad = len(data["log"]) - len(theirs)
    return f"{len(new)} new entries, {len(entries) + len(new)} in all." + (f" {bad} left out: damaged or twice in the file." if bad else "")


def look(root, now=None):
    """Everything the other functions need: the ideas with their states, and what was read and answered."""
    now = now or time.time()
    entries, kept = stored(root)
    off = {x["ref"] for x in entries if x["k"] == "undo"}
    entries = [x for x in entries if x["k"] != "undo" and x["i"] not in off]
    all_books = books(root)
    data = learn.of_books(all_books, inside=False)
    read = {x["ref"] for x in entries if x["k"] == "read"}
    answers = defaultdict(list)  # ref -> its answers, oldest first
    for x in entries:
        if x["k"] in ("card", "task"):
            answers[x["ref"]].append(x)
    by_idea = {"cards": defaultdict(list), "tasks": defaultdict(list)}
    for kind, of in by_idea.items():
        for row in data[kind]:
            for t in row["terms"]:
                of[t] += [row["ref"]] if row["ref"] in answers else []
    for i in data["ideas"]:
        cards, tasks = by_idea["cards"][i["ref"]], sorted((x for r in by_idea["tasks"][i["ref"]] for x in answers[r]), key=lambda x: x["t"])
        known = [recall(m["s"], (now - m["last"]) / DAY) for c in cards if (m := kept["memory"].get(c))]
        i["recall"] = min(known, default=None)
        i["last"] = max((x["t"] for r in [*cards, *by_idea["tasks"][i["ref"]]] for x in answers[r]), default=None)
        i["state"] = ("not met" if i["sec"] not in read else "read" if not cards and not tasks else "fading" if known and i["recall"] < WEAK or any(answers[c][-1]["r"] == 1 for c in cards) or tasks and tasks[-1]["r"] == 1
                      else "used" if any(x["r"] >= 3 for x in tasks) else "remembered")
    return {"books": all_books, "learn": data, "ideas": data["ideas"], "read": read, "answers": answers, "saved": kept["saved"], "now": now, "any": bool(entries)}


def levels(book):
    """[(level, its chapters)] from 'levels: [{id, title, after: CHAPTER-ID}]' in book.yaml"""
    out, start = [], 0
    for l in book.meta.get("levels") or []:
        end = [c.id for c in book.chapters].index(book.chapter(l.get("after")).id) + 1
        out.append((l, book.chapters[start:end]))
        start = end
    return out


def refs(book, chapters):
    return [f"{book.slug}/{c.id}/{os.path.basename(p)[:-3]}" for c in chapters for p in c.section_files()]


def usable(seen, level=None):
    """[(book, chapter, term id, term)] of every section read. With no progress file: of every section written, or for a level, of its book as far as that level.
    level: (book slug, chapter id)"""
    out = []
    for b in seen["books"]:
        mine = level and b.slug == level[0]
        if level and not mine and not seen["any"]:
            continue
        for c in b.chapters:
            files = refs(b, [c])
            for tid, t in c.terms.items() if files else []:
                if not seen["any"] or files[min(max(int(t.get("at", 1)), 1), len(files)) - 1] in seen["read"]:
                    out.append((b, c, tid, t))
            if mine and c.id == level[1]:
                break
    return out


def knows(seen, level=None):
    """What a writer may build on, in words."""
    out = []
    if not seen["any"]:
        out.append("ASSUMPTION: there is no progress file, so nobody knows what this reader has read. This is the most they can know: everything taught in the chapters written"
                   + (f", as far as {level[1]} of {level[0]}" if level else "") + ". Ask them, or ask for the file ('Save progress' on the page).")
    can, state = usable(seen, level), {i["ref"]: i["state"] for i in seen["ideas"]}
    for b in seen["books"]:
        mine = [(tid, t, state.get(f"{b.slug}/{tid}")) for x, _, tid, t in can if x is b]
        if not mine:
            continue
        name = lambda rows: ", ".join(dict.fromkeys(plain(t.get("name", k)) for k, t, _ in rows)) or "none"
        out.append(f"## {b.title}")
        if seen["any"]:
            out += [f"{word}: " + name([x for x in mine if x[2] in which]) for word, which in (("Solid", ("used", "remembered")), ("Fading", ("fading",)), ("Only read, never tested", ("read",)))]
        else:
            out.append("Ideas: " + name([x for x in mine if x[2]]))
        out.append("Small words met: " + name([x for x in mine if not x[2]]))
        out.append("Code signs: " + (" ".join(sorted({str(s) for _, t, _ in mine for s in t.get("code") or []})) or "none"))
    return "\n".join(out) if out else "The reader has read nothing yet."


def write_knows(root, seen):
    rows = {i["ref"]: {"name": plain(i["name"]), "state": i["state"], **({"recall": round(i["recall"], 2)} if i["recall"] is not None else {}), **({"last": day(i["last"])} if i["last"] else {})} for i in seen["ideas"]}
    save(os.path.join(folder(root), "knows.yaml"), "# Made by 'us reader'; do not edit. Recall is an estimate for the day in as_of.\n"
         + yaml.safe_dump({"as_of": day(seen["now"]), "saved": day(seen["saved"]) if seen["saved"] else None, "ideas": rows}, allow_unicode=True, sort_keys=False, width=160))


def show(seen):
    if not seen["any"]:
        return "No progress yet, so I cannot say what you know. On any page choose 'Save progress', then: us reader import understudy-progress.json"
    out, title = [], {s["ref"]: s for s in seen["learn"]["sections"]}
    age = int((seen["now"] - seen["saved"]) / DAY)
    out.append(f"Progress saved on {day(seen['saved'])}" + ("." if age <= 1 else f", {age} days ago. What you did since is not in here.") if seen["saved"] else "The file does not say when it was saved.")
    for b in seen["books"]:
        done = [r for r in refs(b, b.chapters) if r in seen["read"]]
        if not done:
            continue
        out.append(f"\n{b.title}: {len(done)} of {len(refs(b, b.chapters))} sections read")
        for c in b.chapters:
            mine = [i for i in seen["ideas"] if i["ref"].startswith(b.slug + "/") and i["ch"] == c.id]
            if mine and any(r in seen["read"] for r in refs(b, [c])):
                out.append(f"  {c.title}: " + ", ".join(f"{n} {s}" for s in STATES if (n := sum(i["state"] == s for i in mine))))
        for l, chapters in levels(b):
            left = [r for r in refs(b, chapters) if r not in seen["read"]]
            unwritten = [c for c in chapters if not c.written]
            out.append(f"  Level '{l.get('title', l.get('id'))}': " + ("reached" if not left and not unwritten else f"{len(left)} sections to read" + (f", {len(unwritten)} chapters not written" if unwritten else "")))
    weak = sorted((i for i in seen["ideas"] if i["state"] == "fading"), key=lambda i: 1 if i["recall"] is None else i["recall"])
    again = defaultdict(list)
    for i in weak:
        again[i["sec"]].append(plain(i["name"]) + (f" ({i['recall']:.0%})" if i["recall"] is not None and i["recall"] < WEAK else " (not known the last time)"))
    if again:
        out.append("\nRead again, weakest first:")
        out += [f"  {plain(title[s]['title'])} [{s}]: {', '.join(names)}" for s, names in list(again.items())[:8]]
        out += [f"  and {len(again) - 8} more sections"] if len(again) > 8 else []
    n = sum(i["state"] == "read" for i in seen["ideas"])
    if n:
        out.append(f"\n{n} ideas were read but never tested. That says nothing about whether you know them.")
    out.append("The percentages are estimates from your card answers, not measurements.")
    return "\n".join(out)


def fading_note(root, book, chapter):
    """For a briefing: what the reader is losing from other books and earlier chapters. '' when nothing is known."""
    seen = look(root)
    before = {c.id for c in book.chapters[: book.chapters.index(chapter)]}
    rows = [i for i in seen["ideas"] if i["state"] == "fading" and (not i["ref"].startswith(book.slug + "/") or i["ch"] in before)]
    rows.sort(key=lambda i: 1 if i["recall"] is None else i["recall"])
    return ("The reader once knew these and is losing them: " + "; ".join(f"{plain(i['name'])} ({i['ref'].split('/')[0]})" for i in rows[:8])
            + ". Where this chapter really uses one, let a '::: recall' ask for it. Define or remind it as usual, and never mention the reader's progress: others read this book too.") if rows else ""


def wishes(root):
    p = os.path.join(root, "reader", "wishes.md")
    return open(p, encoding="utf-8").read().strip() if os.path.exists(p) else ""


def exposed(root):
    """Files of the reader that git tracks or would add."""
    p = subprocess.run(["git", "-C", root, "ls-files", "--cached", "--others", "--exclude-standard", "--", "reader", ":(glob)**/understudy-progress*.json"], capture_output=True, text=True)
    return p.stdout.split("\n")[:-1] if p.returncode == 0 else []  # no repository: nothing to show to anyone


def run(argv, root):
    """-> (text, exit code)"""
    cmd, args = argv[0] if argv else "show", [a for a in argv[1:] if a != "--level"]
    if cmd == "private":
        bad = exposed(root)
        return ("STOP. These say what the reader knows, and would become public: " + ", ".join(bad) + ". Take them out of git ('git rm --cached FILE') and keep reader/ in .gitignore.", 1) if bad else ("Nothing about the reader would become public.", 0)
    if cmd == "wish" and args:
        p = os.path.join(folder(root), "wishes.md")
        save(p, (wishes(root) + f"\n- {day(time.time())}: {' '.join(' '.join(args).split())}\n").lstrip())
        return "Noted in reader/wishes.md.", 0
    if cmd not in ("import", "show", "knows") or cmd == "import" and len(args) != 1 or cmd == "knows" and len(args) not in (0, 2):
        return __doc__, 2
    said = take(root, args[0]) + "\n\n" if cmd == "import" else ""
    seen = look(root)
    if cmd == "knows":
        if args and args[1] not in {c.id for b in seen["books"] if b.slug == args[0] for c in b.chapters}:
            raise BookError(f"no chapter '{args[1]}' in a book '{args[0]}' here.")
        return knows(seen, tuple(args) or None), 0
    if seen["any"]:
        write_knows(root, seen)
    return said + show(seen), 0

