"""Read an Understudy book from disk. Every engine uses this one parser.

A library is a folder with books/. A book is books/SLUG/:
  book.yaml                 title, subtitle, colour, thread, chapters (id, title, needs, can, ...)
  research.md  syllabus.md
  chapters/ID/chapter.yaml  summary, why, can, archetypes, lab
  chapters/ID/terms.yaml    every term, symbol and abbreviation
  chapters/ID/tree.md
  chapters/ID/01-name.md    one file per section
  chapters/ID/exercises.md  lab.md  cheatsheet.md  cards.yaml  flaws.md

Section files are Markdown with ':::' blocks (never nested) and engine fences.
"""
import os
import re
import shlex
from dataclasses import dataclass, field

import yaml

BLOCKS = {
    "problem": "the problem a section opens on",
    "words": "'Words you need' table: one 'term | meaning' per line",
    "define": "a key Definition: '::: define TERM-ID'",
    "remind": "one-line reminder of an earlier term: '::: remind TERM-ID'",
    "example": "a worked example with **Step 1. ...** steps: '::: example ID Title'",
    "inside": "how it works underneath, and why it was designed so",
    "why": "why an idea or tool exists: the work before it, what it replaced, who uses it today, and where it is the wrong choice",
    "craft": "a professional's short form or habit: its purpose, its syntax, two uses, and when to leave it",
    "real": "do it for real: what to get, what to do, what you should see, what to check",
    "mistake": "a common mistake and its cause",
    "note": "a short aside",
    "recall": "opens a section: a question on an earlier one, then a line 'answer: ...'",
    "predict": "the reader chooses an answer before the output, film or player below it opens: a question, 'options: A | B | C', 'answer: B, because ...'",
    "keep": "the one line to remember, at most 35 words",
    "q": "a question: '::: q KIND ID like=EXAMPLE-ID' (predict, fix, change, build, complete, solve, judge, lab); a line 'hint: ...' folds away",
    "a": "its full answer: '::: a ID'",
    "panel": "a cheat sheet panel: '::: panel Title'",
}
ENGINE_FENCES = {"diagram", "plot", "steps", "derive", "trace", "try", "play", "scene"}
CODE_LANGS = {"python", "bash", "c", "cpp", "java", "js", "sql", "text", "ios", "powershell", "cmd", "html", "css", "json", "yaml", "asm", "rust", "go"}


class BookError(Exception):
    pass


@dataclass
class Fence:
    lang: str
    opts: dict
    args: list
    line: int
    body: str = ""
    block: object = None
    end: int = 0
    notes: list = field(default_factory=list)  # 'beside': (first line, last line, plain words)


@dataclass
class Block:
    kind: str
    args: list
    opts: dict
    line: int
    end: int = 0
    text: str = ""


@dataclass
class Doc:
    path: str
    lines: list
    blocks: list = field(default_factory=list)
    fences: list = field(default_factory=list)
    problems: list = field(default_factory=list)

    @property
    def name(self):
        return os.path.basename(self.path)

    def title(self):
        for line in self.lines:
            if line.startswith("# "):
                return line[2:].strip()
        return self.name

    def fence_at(self):
        """line number -> Fence, for body lines and the fence markers."""
        return {n: f for f in self.fences for n in range(f.line, f.end + 1)}


def split_args(text):
    """'q fix q2 like=ex1 title="A b"' -> (['q','fix','q2'], {'like': 'ex1', 'title': 'A b'})"""
    try:
        words = shlex.split(text)
    except ValueError:
        words = text.split()
    args, opts = [], {}
    for w in words:
        m = re.match(r"^([a-z]+)=(.*)$", w, re.S)
        if m:
            opts[m[1]] = m[2]
        else:
            args.append(w)
    return args, opts


def parse(path, text=None):
    if text is None:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    doc = Doc(path, text.splitlines())
    block = fence = None
    for n, line in enumerate(doc.lines, 1):
        if fence:
            if line.strip() == "```":
                fence.end = n
                if "beside" in fence.args:
                    fence.body, _, said = fence.body.partition("\n---\n")
                    fence.body += "\n"
                    for s in filter(str.strip, said.splitlines()):
                        m = re.match(r"^\s*(\d+)(?:-(\d+))?\s*:\s*(.+)$", s)
                        if m:
                            fence.notes.append((int(m[1]), int(m[2] or m[1]), m[3]))
                        else:
                            doc.problems.append((n, "after '---' in a 'beside' block write '2-3: what these lines do'."))
                doc.fences.append(fence)
                fence = None
            else:
                fence.body += line + "\n"
        elif line.startswith("```"):
            args, opts = split_args(line[3:])
            fence = Fence(args[0] if args else "text", opts, args[1:], n, block=block)
        elif line.startswith(":::"):
            args, opts = split_args(line[3:])
            if args:
                if block:
                    doc.problems.append((n, f"':::' block '{block.kind}' from line {block.line} is still open. Close it with ':::' first; blocks do not nest."))
                    block.end = n - 1
                    doc.blocks.append(block)
                if args[0] not in BLOCKS:
                    doc.problems.append((n, f"unknown block '{args[0]}'. Use one of: {', '.join(BLOCKS)}."))
                block = Block(args[0], args[1:], opts, n)
            elif block:
                block.end = n
                doc.blocks.append(block)
                block = None
            else:
                doc.problems.append((n, "':::' closes nothing. Remove it, or name the block it opens."))
    if fence:
        doc.problems.append((fence.line, "code fence is never closed. Add ``` on its own line."))
        fence.end = len(doc.lines)
        doc.fences.append(fence)
    if block:
        doc.problems.append((block.line, f"block '{block.kind}' is never closed. Add ':::' on its own line."))
        block.end = len(doc.lines)
        doc.blocks.append(block)
    for b in doc.blocks:
        b.text = "\n".join(doc.lines[b.line : b.end - 1])
    return doc


def load_yaml(path, default=None):
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8") as f:
        try:
            data = yaml.safe_load(f)
        except yaml.YAMLError as e:
            mark = getattr(e, "problem_mark", None)
            raise BookError(f"{path}:{mark.line + 1 if mark else '?'}: not valid YAML: {getattr(e, 'problem', e)}. Quote values that contain ':' or '#'.")
    return default if data is None else data


def library_root(start="."):
    """The nearest folder upwards that holds books/."""
    d = os.path.abspath(start)
    while True:
        if os.path.isdir(os.path.join(d, "books")):
            return d
        up = os.path.dirname(d)
        if up == d:
            raise BookError("no 'books' folder here or above. Run 'us new SLUG \"Title\"' in the folder that should hold your books.")
        d = up


class Chapter:
    def __init__(self, book, entry):
        self.book, self.entry = book, entry
        self.id = entry["id"]
        self.dir = os.path.join(book.dir, "chapters", self.id)
        self.meta = load_yaml(os.path.join(self.dir, "chapter.yaml"), {})
        self.terms = load_yaml(os.path.join(self.dir, "terms.yaml"), {}) or {}

    @property
    def title(self):
        return self.entry.get("title", self.id)

    def path(self, name):
        return os.path.join(self.dir, name)

    def section_files(self):
        if not os.path.isdir(self.dir):
            return []
        return [self.path(f) for f in sorted(os.listdir(self.dir)) if re.match(r"^\d\d-.+\.md$", f)]

    def docs(self, extras=True):
        paths = self.section_files()
        if extras:
            paths += [self.path(f) for f in ("exercises.md", "lab.md") if os.path.exists(self.path(f))]
        return [parse(p) for p in paths]

    @property
    def written(self):
        return bool(self.section_files())


class Book:
    def __init__(self, directory):
        self.dir = os.path.abspath(directory)
        self.slug = os.path.basename(self.dir)
        self.meta = load_yaml(os.path.join(self.dir, "book.yaml"))
        if not self.meta:
            raise BookError(f"{self.dir}/book.yaml is missing or empty. Create the book with 'us new'.")
        ids = [c.get("id") for c in self.meta.get("chapters", [])]
        for c in self.meta.get("chapters", []):
            if not c.get("id"):
                raise BookError(f"{self.slug}/book.yaml: a chapter has no 'id'.")
            for need in c.get("needs", []) or []:
                if need not in ids:
                    raise BookError(f"{self.slug}/book.yaml: chapter '{c['id']}' needs '{need}', which is not a chapter id.")
                if ids.index(need) >= ids.index(c["id"]):
                    raise BookError(f"{self.slug}/book.yaml: chapter '{c['id']}' needs '{need}', which comes later. Reorder the chapters.")
        self.chapters = [Chapter(self, c) for c in self.meta.get("chapters", [])]

    @property
    def title(self):
        return self.meta.get("title", self.slug)

    def chapter(self, cid):
        for c in self.chapters:
            if c.id == cid:
                return c
        raise BookError(f"no chapter '{cid}' in {self.slug}. It has: {', '.join(c.id for c in self.chapters)}")

    def required(self, cid):
        """Every chapter that must be read before cid, in reading order."""
        seen, todo = set(), list(self.chapter(cid).entry.get("needs") or [])
        while todo:
            c = todo.pop()
            if c not in seen:
                seen.add(c)
                todo += self.chapter(c).entry.get("needs") or []
        return [c.id for c in self.chapters if c.id in seen]


def books(root):
    base = os.path.join(root, "books")
    return [Book(os.path.join(base, d)) for d in sorted(os.listdir(base)) if os.path.exists(os.path.join(base, d, "book.yaml"))]


def locate(path):
    """A file inside a book -> (Book, Chapter or None, file name inside the chapter)."""
    p = os.path.abspath(path)
    m = re.match(r"^(.*/books/[^/]+)(?:/chapters/([^/]+)/([^/]+))?", p)
    if not m or not os.path.exists(os.path.join(m[1], "book.yaml")):
        raise BookError(f"{path} is not inside a book (books/SLUG/ with a book.yaml).")
    book = Book(m[1])
    return book, book.chapter(m[2]) if m[2] else None, m[3]
