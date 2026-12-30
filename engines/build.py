"""Books to pages: books/SLUG/index.html, the library's index.html, book.pdf and answers.pdf.

  us build SLUG           the book's page and the library page
  us build SLUG --pdf     also the PDFs (needs Chromium through Playwright)
"""
import base64
import difflib
import hashlib
import html
import json
import os
import re

import markdown
from pygments import highlight as pyg
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name
from pygments.util import ClassNotFound

import draw
import format2
import learn
import play
import plot
import runner
import scene
import widgets
from book import Book, BookError, books, parse

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(os.path.dirname(HERE), "site")
VENDOR = os.path.join(HERE, "vendor")
LABEL = {"problem": "The problem", "words": "Words you need", "define": "Definition", "remind": "Reminder", "example": "Worked example",
         "inside": "How it works inside", "real": "Do it for real", "mistake": "Common mistake", "note": "Note", "why": "Why it exists", "craft": "Professional habit", "recall": "From memory", "keep": "Keep this"}
KIND = {"predict": "Predict", "fix": "Fix", "change": "Change", "build": "Build", "solve": "Solve", "judge": "Judge", "lab": "Lab", "complete": "Finish the steps"}
LEXER = {"ios": "text", "cmd": "text", "text": "text", "output": "text"}
RUN_LANGS = {"python", "bash", "c", "cpp", "java", "js"}
widgets_and_figures = {"diagram", "plot", "derive", "steps", "trace", "try", "play", "scene"}
MATH = re.compile(r"\$\$(.+?)\$\$|(?<![\\\w$])\$(?=\S)([^$\n]+?)(?<=[^\s\\])\$(?!\d)", re.S)


def inline(text):
    """One line of Markdown with $maths$, without a paragraph round it."""
    out = prose(str(text)).strip()
    return out[3:-4] if out.startswith("<p>") and out.count("<p>") == 1 else out


def prose(text):
    keep = []
    text = re.sub(r"(?m)^((?![ \t]*(?:[-*+]|\d+\.) )[^\n]*\S[^\n]*)\n(?=(?:[-*+]|1\.) )", r"\1\n\n", text)  # a list may follow a sentence directly

    def hold(h):
        keep.append(h)
        return f"\ue000{len(keep) - 1}\ue001"
    text = re.sub(r"(`+)(.+?)\1", lambda m: hold(f'<code{" class=long" if len(m[2].strip()) > 24 else ""}>{html.escape(m[2].strip())}</code>'), text, flags=re.S)
    text = MATH.sub(lambda m: hold(widgets.tex(m[1].strip() if m[1] else m[2], bool(m[1]))), text)
    out = markdown.markdown(text.replace("\\$", "&#36;"), extensions=["tables", "sane_lists", "attr_list"])
    return re.sub("\ue000(\\d+)\ue001", lambda m: keep[int(m[1])], out)


def code_html(code, lang):
    try:
        lexer = get_lexer_by_name(LEXER.get(lang, lang), stripnl=False)
    except ClassNotFound:
        lexer = get_lexer_by_name("text")
    return pyg(code, lexer, HtmlFormatter(nowrap=True))


def code_lines(code):
    return code_html(code, "python").rstrip("\n").split("\n")


def figure(kind, f):
    r = plot.render(f.body, f.line) if kind == "plot" else draw.render(f.args[0] if f.args else "?", f.body, f.line)
    cap = f"<figcaption>{inline(r['caption'])}</figcaption>" if r["caption"] else ""
    return f'<figure class="draw" id="{f.opts.get("id", "")}">{draw.both(r["svg"], r["slim"])}{cap}</figure>'


def fence_html(f):
    if f.lang in ("diagram", "plot"):
        return figure(f.lang, f)
    if f.lang == "derive":
        return widgets.derive(f.body, f.line, inline)
    if f.lang == "steps":
        return widgets.steps(f.body, f.line, inline)
    if f.lang == "trace":
        return widgets.trace(f.body, f.line, inline, code_lines, library=getattr(f, "library", None), typed=runner.typed(f))
    if f.lang == "try":
        return widgets.try_(f.body, f.line, inline)
    if f.lang == "play":
        return play.render(f.body, f.line, inline)
    if f.lang == "scene":
        return scene.render(f.args[0] if f.args else "", f.body, f.line, inline)
    if f.lang == "output":
        lines, old = f.body.rstrip("\n").split("\n"), getattr(f, "old", 0)
        typed = getattr(f, "typed", None)
        before = html.escape("\n".join(lines[:old])) if old <= 3 else f"({old} lines as before)"
        body = (f'<span class="old">{before}</span>\n' if old else "") + widgets.typed_html("\n".join(lines[old:]), typed)
        import gate
        src = gate.SOURCE.match(f.opts.get("source", ""))
        said = f'Sample from <a href="{html.escape(src[1])}">the maker\'s documentation</a>, {html.escape(src[2])}, {src[3]}. Not run here.' if src else "Made up for this exercise. Not run here." if f.opts.get("made") else ""
        return f'<div class="screen"><b>{html.escape(f.opts.get("title", "Output. What you type is underlined" if typed else "Output"))}</b><pre>{body}</pre></div>' + (f'<p class="norun">{said}</p>' if said else "")
    if {"starter", "check"} & set(f.args):
        name, test = f.opts.get("file", ""), "check" in f.args
        link = f'<a class="btn" download="{html.escape(name)}" href="data:application/octet-stream;base64,{base64.b64encode(f.body.encode()).decode()}">Download</a>'
        stem = name.rsplit(".", 1)[0]
        start = {"c": f"gcc {name} -o {stem} && ./{stem}", "cpp": f"g++ {name} -o {stem} && ./{stem}", "bash": f"bash {name}", "java": f"java {name}", "js": f"node {name}"}.get(f.lang, f"python3 {name}")
        lead = f"<p>Save it beside your file and run <code>{html.escape(start)}</code>. It says what is still wrong, or that all is well.</p>" if test else ""
        code = f'<pre class="code"><code>{code_html(f.body, f.lang)}</code></pre>'
        return f'<details class="file{" test" if test else ""}"{"" if test else " open"}><summary><code>{html.escape(name)}</code> {"checks your answer" if test else "to start from"}</summary><div class="acts noprint">{link}</div>{lead}{code}</details>'
    if f.notes:
        rows, at = code_html(f.body, f.lang).rstrip("\n").split("\n"), 1
        out = ""
        for a, b, said in [*f.notes, (len(rows) + 1, len(rows), "")]:
            for x, y, words in ((at, a - 1, ""), (a, b, said)):
                if y >= x:
                    out += f'<div class="row"><pre class="code"><code>{chr(10).join(rows[x - 1:y])}</code></pre><p>{inline(words)}</p></div>'
            at = b + 1
        return f'<div class="codebox beside"><b>{html.escape(f.opts.get("file", f.lang))}<i>in plain words</i></b>{out}</div>'
    name = f.opts.get("file")
    tag = (f"{name} · next part" if "part" in f.args or f.opts.get("next") else name) if name else {"ios": "Router / switch", "powershell": "PowerShell (Windows)", "cmd": "Command Prompt (Windows)", "bash": "Network lab" if "net" in f.args else "Terminal", "text": ""}.get(f.lang, f.lang)
    tail = f'<p class="norun">Not run on the author\'s machine: {html.escape(f.opts["norun"])}</p>' if "norun" in f.opts else '<p class="norun">Not run on the author\'s machine: it needs Windows</p>' if f.lang in ("powershell", "cmd") else ""
    return f'<div class="codebox"><b>{html.escape(tag)}</b><pre class="code"><code>{code_html(f.body, f.lang)}</code></pre></div>{tail}'


def fold_repeats(doc):
    """A program that grows prints its earlier lines again. Count them, so the page can fade them and show what is new."""
    shown = {}
    for code, out in zip(doc.fences, doc.fences[1:]):
        name = code.opts.get("file")
        if out.lang == "output" and "typed" in code.opts:
            out.typed = runner.typed(code)
            continue
        if out.lang != "output" or not name or code.lang == "output":
            continue
        new, old = out.body.rstrip("\n").split("\n"), shown.get(name, [])
        if old and len(new) > len(old) and new[: len(old)] == old:
            out.old = len(old)
        shown[name] = new


def words_html(block):
    rows = [r.split("|", 1) for r in block.text.splitlines() if "|" in r]
    return "<dl>" + "".join(f"<div><dt>{inline(a.strip())}</dt><dd>{inline(b.strip())}</dd></div>" for a, b in rows) + "</dl>"


def predict_html(b):
    ask, options, answer = format2.split_predict(b.text)
    opts = "".join(f'<li><button type="button" class="btn">{inline(o)}</button></li>' for o in options)
    return (f'<section class="blk predict" data-right="{format2.right(options, answer)}"{' data-hard="1"' if b.opts.get("hard") else ""}><h4><span>Your guess first</span></h4>{prose(ask)}<ol class="opts">{opts}</ol>'
            f'<div class="said" aria-live="polite" hidden>{prose(answer)}</div><button type="button" class="peek noprint">Show it without a guess</button></section>')


def folded(kind, title, inner, label="Go deeper"):
    return f'<details class="blk {kind} fold"><summary><span>{label}</span><b>{inline(title)}</b></summary><div>{inner}</div></details>'


def short_why(inner):
    """The purpose stays open; where a thing comes from is folded."""
    paras, words = re.split(r"(?<=</p>)\s*(?=<)", inner.strip()), 0
    for i, p in enumerate(paras, 1):
        words += len(re.sub(r"<[^>]+>", " ", p).split())
        if words >= 45:
            rest = "".join(paras[i:])
            return "".join(paras[:i]) + (folded("more", "Where it comes from, and where it is the wrong choice", rest) if len(re.sub(r"<[^>]+>", " ", rest).split()) >= 40 else rest)
    return inner


def recall_html(b):
    ask, _, answer = b.text.partition("\nanswer:")
    return f'<section class="blk recall"><h4><span>{LABEL["recall"]}</span></h4>{prose(ask)}<details class="ans"><summary>Answer from memory</summary><div>{prose(answer.strip())}</div></details></section>'


def doc_html(doc, chapter=None):
    """One section as HTML. Errors carry the file and line."""
    fold_repeats(doc)
    if chapter and any(f.lang == "trace" for f in doc.fences):
        import gate
        runner.before_trace(doc, gate.earlier_files(chapter, doc.path), gate.going(chapter, doc.path))
    out, chunk, stack = [], [], []
    fences = {f.line: f for f in doc.fences}
    blocks = {b.line: b for b in doc.blocks}
    n, qn = 0, {}
    second = bool(chapter) and format2.on(chapter.book)
    opening = second and chapter.book.chapters[0].id == chapter.id and chapter.section_files()[:1] == [doc.path]
    terms = chapter.terms if chapter else {}

    def flush():
        if chunk and "".join(chunk).strip():
            out.append(prose("\n".join(chunk)))
        chunk.clear()
    i = 1
    while i <= len(doc.lines):
        line = doc.lines[i - 1]
        if i in fences:
            flush()
            try:
                out.append(fence_html(fences[i]))
            except draw.DrawError as e:
                raise BookError(f"{doc.path}:{e.line}: {e}")
            i = fences[i].end + 1
            continue
        if i in blocks:
            flush()
            b = blocks[i]
            stack.append((b, len(out)))
            if b.kind == "words":
                out.append(words_html(b))
                i = b.end
                continue
            if b.kind == "predict":
                stack.pop()
                out.append(predict_html(b))
                i = b.end + 1
                continue
            if b.kind == "recall":
                stack.pop()
                out.append(recall_html(b))
                i = b.end + 1
                continue
        elif line.startswith("hint:") and stack and stack[-1][0].kind == "q":
            flush()
            out.append(f'<details class="hint"><summary>Hint</summary><p>{inline(line[5:].strip())}</p></details>')
        elif line.startswith(":::") and stack:
            flush()
            b, at = stack.pop()
            inner = "".join(out[at:])
            del out[at:]
            k, rest = b.kind, " ".join(b.args)
            if k == "q":
                n += 1
                qid = b.args[1] if len(b.args) > 1 else str(n)
                qn[qid] = n
                inner = f'<header><b>{n}</b><span>{KIND.get(b.args[0], b.args[0])}</span></header>{inner}'
                box = f'<section class="q" id="q-{qid}"' + (f' data-ref="{chapter.book.slug}/{chapter.id}/{qid}"' if chapter else "") + f'>{inner}</section>'
            elif k == "a":
                num = qn.get(b.args[0] if b.args else "", "")
                box = f'<details class="ans"><summary>Answer {num}</summary><div>{inner}</div></details>'
            elif k == "define":
                name = terms.get(b.args[0], {}).get("name", b.args[0]) if b.args else ""
                box = f'<section class="blk define" id="t-{rest}"><h4><span>Definition</span><b>{inline(name)}</b></h4>{inner}</section>'
            elif k == "keep":
                box = f'<aside class="blk keep"><h4><span>{LABEL[k]}</span></h4>{inner}</aside>'
            elif k == "remind":
                box = f'<aside class="blk remind"><h4><span>Reminder</span></h4>{inner}</aside>'
            elif k == "panel":
                box = f'<section class="panel"><h3>{inline(rest)}</h3>{inner}</section>'
            else:
                title = " ".join(b.args[1:] if k == "example" or format2.rare(b) else b.args)
                first = re.match(r"\s*<p><strong>(.*?)</strong>\s*", inner)
                if first and difflib.SequenceMatcher(None, re.sub(r"\W+", " ", re.sub("<.*?>", "", first[1]).lower()).strip(), re.sub(r"\W+", " ", title.lower()).strip()).ratio() > .85:
                    inner = "<p>" + inner[first.end():]  # the title has just said it
                if second and k == "why" and not opening:
                    inner = short_why(inner)
                box = folded(k, title, inner) if second and (k in format2.FOLDED or format2.rare(b)) else f'<section class="blk {k}"><h4><span>{LABEL.get(k, k)}</span><b>{inline(title)}</b></h4>{inner}</section>'
            out.append(box)
        else:
            chunk.append(line)
        i += 1
    flush()
    return "".join(out)


def whole_files(doc, going=None):
    """Programs that grew in this section, each as one piece, with what earlier sections put into them."""
    parts, body = {}, {}
    for f in doc.fences:
        name = f.opts.get("file")
        if name and f.lang in RUN_LANGS and f.opts.get("expect") != "error" and not (f.block and f.block.kind in ("q", "a")):
            if name in (going or {}) and name not in body and not {"replace", "full"} & set(f.args):
                parts[name], body[name] = 1, going[name]
            if {"replace", "full"} & set(f.args) or name not in body:
                parts[name], body[name] = 1, f.body
            else:
                parts[name], body[name] = parts[name] + 1, body[name].rstrip("\n") + "\n\n" + f.body
    return {n: b for n, b in body.items() if parts[n] > 1}


def lab_files(chapter):
    """The files a lab ships with. The page carries them, so a reader needs nothing but the page."""
    d, out = os.path.join(chapter.book.dir, "labs", chapter.id), {}
    for name in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        p = os.path.join(d, name)
        if os.path.isfile(p) and not name.startswith(".") and os.path.getsize(p) < 200_000:
            with open(p, "rb") as f:
                out[name] = f.read()
    return out


def files_html(files, title, lead, spoil=False):
    if not files:
        return ""
    rows = ""
    for name, body in files.items():
        raw = body if isinstance(body, bytes) else body.encode()
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            text = None
        lang = {".py": "python", ".sh": "bash", ".c": "c", ".js": "js", ".java": "java", ".cpp": "cpp"}.get(os.path.splitext(name)[1], "text")
        link = f'<a class="btn" download="{html.escape(name)}" href="data:application/octet-stream;base64,{base64.b64encode(raw).decode()}">Download</a>'
        shown = f'<pre class="code"><code>{code_html(text, lang)}</code></pre>' if text is not None else ""
        rows += f'<details class="file"><summary><code>{html.escape(name)}</code></summary><p class="acts noprint">{link}</p>{shown}</details>'
    return f'<section class="files"><h2>{title}</h2><p>{lead}</p>{rows}</section>'


def plain(doc):
    """Text for search."""
    skip = set()
    for f in doc.fences:
        skip |= set(range(f.line, f.end + 1))
    s = " ".join(l for i, l in enumerate(doc.lines, 1) if i not in skip and not l.startswith(":::"))
    return re.sub(r"\s+", " ", re.sub(r"[#*`$|\\{}]", " ", s)).strip()


def glossary(chapter):
    """term id -> name, the words that mean it, and its definition, taken from the pages themselves."""
    from gate import definitions
    found = {}
    for doc in chapter.docs():
        for tid, n in definitions(doc, chapter.terms).items():
            if tid not in found:
                b = next((b for b in doc.blocks if b.line <= n <= b.end), None)
                text = re.split(r"\n\s*\n", b.text.strip())[0] if b and b.kind == "define" else doc.lines[n - 1].split("|", 1)[1].strip() if b and b.kind == "words" else doc.lines[n - 1].strip()
                found[tid] = (text, doc.name)
    return {tid: {"name": chapter.terms.get(tid, {}).get("name", tid), "words": chapter.terms.get(tid, {}).get("words", []),
                  "html": inline(d.replace("\n", " ")), "at": at} for tid, (d, at) in found.items()}


def book_graph(book):
    """The chapters and what each needs, as one drawing. Arrows already implied by a longer path are left out."""
    lines = ["dir: down"]
    n = {c.id: f"c{i}" for i, c in enumerate(book.chapters)}
    for i, c in enumerate(book.chapters, 1):
        lines.append(f"{n[c.id]}: {i}. {c.title.replace('|', '/').replace(':', ' ')}")
    for c in book.chapters:
        needs = c.entry.get("needs") or []
        for x in needs:
            if not any(x in book.required(y) for y in needs if y != x):
                lines.append(f"{n[x]} -> {n[c.id]}")
    svg = draw.Svg()
    draw.graph(svg, list(enumerate(lines, 1)))
    return svg.done("Which chapters need which. The same facts are listed beside each chapter."), {v: k for k, v in n.items()}


THEME = {"blu": "#9cc9ff", "pnk": "#ffb3cf", "org": "#ffb25e", "vio": "#cdb8ff", "tea": "#8fe0d6"}  # as in style.css; colours the phone's status bar
OWN = {"blue": "blu", "pink": "pnk", "orange": "org", "violet": "vio", "teal": "tea"}


def own(book):
    """The colour of a book's frame: 'colour:' in book.yaml, or one that its name always gives."""
    c = book.meta.get("colour")
    if c and c not in OWN:
        raise BookError(f"{book.slug}/book.yaml: colour is one of {', '.join(OWN)}. Yellow, green and red have meanings in the figures.")
    return f"--own:var(--{OWN[c] if c else list(OWN.values())[sum(map(ord, book.slug)) % len(OWN)]})"


def motif(book):
    """The drawing on a cover: the book's own map of chapters without its words. Filled squares are written."""
    svg = draw.Svg()
    lines = ["dir: down"] + [f"c{i}: ." for i in range(len(book.chapters))]
    at = {c.id: i for i, c in enumerate(book.chapters)}
    for c in book.chapters:
        needs = c.entry.get("needs") or []
        lines += [f"c{at[x]} -> c{at[c.id]}" for x in needs if not any(x in book.required(y) for y in needs if y != x)]
    draw.graph(svg, list(enumerate(lines, 1)))
    boxes = {t: (x, y, w, h) for t, x, y, w, h in svg.boxes}
    paths = "".join(f'<path d="M{" L".join(f"{x:.0f} {y:.0f}" for x, y in pts)}"/>' for _, pts in svg.lines)
    rects = "".join(f'<rect{" class=on" if book.chapters[int(t[1:])].written else ""} x="{x:.0f}" y="{y:.0f}" width="{w:.0f}" height="{h:.0f}"/>' for t, (x, y, w, h) in boxes.items())
    x0, y0 = min(b[0] for b in boxes.values()) - 4, min(b[1] for b in boxes.values()) - 4
    x1, y1 = max(b[0] + b[2] for b in boxes.values()) + 4, max(b[1] + b[3] for b in boxes.values()) + 4
    wide, tall = max(0, 300 - (x1 - x0)) / 2, max(0, 200 - (y1 - y0)) / 2  # a book of one chapter is not one giant square
    x0, x1, y0, y1 = x0 - wide, x1 + wide, y0 - tall, y1 + tall
    return f'<span class="motif"><svg viewBox="{x0:.0f} {y0:.0f} {x1 - x0:.0f} {y1 - y0:.0f}" aria-hidden="true">{paths}{rects}</svg></span>'


def ideas(c, gloss, anchors):
    """The key terms of a chapter and which rests on which, from terms.yaml. -> (html, node -> what the page shows)"""
    keys = [k for k, t in c.terms.items() if t.get("kind") == "key" and k in gloss]
    if not 4 <= len(keys) <= 26:
        return "", {}

    def rests(k, seen=()):  # through the small terms down to the next key ones
        out = set()
        for n in c.terms[k].get("needs") or []:
            if n in keys:
                out.add(n)
            elif n in c.terms and n not in seen:
                out |= rests(n, (*seen, n))
        return out - {k}
    direct = {k: rests(k) for k in keys}

    def below(k, seen):
        for n in direct[k] - seen:
            seen.add(n)
            below(n, seen)
        return seen
    lines = ["dir: down"] + [f"i{i}: {re.sub(r'[`*$|:]', '', str(c.terms[k].get('name', k)))}" for i, k in enumerate(keys)]
    lines += [f"i{keys.index(n)} -> i{keys.index(k)}" for k in keys for n in sorted(direct[k]) if not any(n in below(m, set()) for m in direct[k] if m != n)]
    linked = {n for k in keys for n in direct[k]} | {k for k in keys if direct[k]}
    if len(linked) < 4:
        return "", {}
    lines = [l for l in lines if not (m := re.match(r"^i(\d+): ", l)) or keys[int(m[1])] in linked]
    svg = draw.Svg()
    draw.graph(svg, list(enumerate(lines, 1)))
    pic = svg.done("Which idea of this chapter rests on which. An arrow leads from the idea you need first.")
    nodes = {f"i{i}": {"name": inline(str(c.terms[k].get("name", k))), "html": gloss[k]["html"], "at": anchors.get(gloss[k]["at"], ""), "needs": [inline(str(c.terms[n].get("name", n))) for n in keys if n in direct[k]]} for i, k in enumerate(keys) if k in linked}
    return f'<section class="ideas map" data-ideas="{c.id}"><h2>How the ideas rest on each other</h2><p class="hintline">Choose an idea to see what it means, what it needs and where it is explained.</p><div class="stage">{pic}</div><div class="pick" aria-live="polite"></div></section>', nodes


def font_css(maths):
    def face(family, file, extra=""):
        data = base64.b64encode(open(os.path.join(VENDOR, "fonts", file), "rb").read()).decode()
        return f"@font-face{{font-family:'{family}';src:url(data:font/woff2;base64,{data}) format('woff2');font-display:swap;{extra}}}"
    css = face("Archivo", "archivo-latin-wght-normal.woff2", "font-weight:100 900") + face("Source Serif", "source-serif-4-latin-wght-normal.woff2", "font-weight:200 900")
    css += face("Source Serif", "source-serif-4-latin-wght-italic.woff2", "font-weight:200 900;font-style:italic") + face("Mono", "jetbrains-mono-latin-wght-normal.woff2", "font-weight:100 800")
    if maths:
        k = open(os.path.join(VENDOR, "katex.min.css"), encoding="utf-8").read()
        k = re.sub(r"src:url\(fonts/([\w-]+\.woff2)\)[^;}]*", lambda m: f"src:url(data:font/woff2;base64,{base64.b64encode(open(os.path.join(VENDOR, 'fonts', m[1]), 'rb').read()).decode()}) format('woff2')", k)
        css += k
    return css


def site(name):
    with open(os.path.join(SITE, name), encoding="utf-8") as f:
        return f.read()


def safe_json(data):
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/").replace("<!--", "<\\u0021--")


def page(kind, title, body, data, maths=False, style=""):
    js = (open(os.path.join(VENDOR, "katex.min.js"), encoding="utf-8").read().replace("</script", "<\\/script") + ";\n") if maths else ""
    out = site("page.html")
    app = site("app.js").replace("</script", "<\\/script") if os.path.exists(os.path.join(SITE, "app.js")) else ""  # palette, notices, revision and map: built from app/
    look = site("app.css") if app and os.path.exists(os.path.join(SITE, "app.css")) else ""
    for key, value in (("{{TITLE}}", html.escape(title)), ("{{THEME}}", THEME.get(style[-4:-1], "#fffdf4")), ("{{KIND}}", f'{kind}" style="{style}' if style else kind), ("{{CSS}}", font_css(maths) + site("style.css") + look), ("{{BODY}}", body),
                       ("{{DATA}}", safe_json(data)), ("{{LIB}}", js), ("{{JS}}", site("play.js") + site("page.js")), ("{{APP}}", app)):
        out = out.replace(key, value)
    return out


def chapter_parts(c):
    """[(anchor, title, html, search text)] for every page of a chapter."""
    import gate
    parts = []
    needed = lambda d: files_html(gate.borrowed(d, c), "Files from earlier chapters", "The programs on this page use these. If you do not have them yet, save them in the same folder.")
    for i, p in enumerate(c.section_files(), 1):
        d = parse(p)
        whole = files_html(whole_files(d, gate.going(c, p)), "The programs of this section, whole", "Each one grew in parts above. Compare yours with it, or download it.")
        parts.append((f"{c.id}/{i}", d.title(), doc_html(d, c) + whole + needed(d), plain(d)))
    for name, label in (("exercises", "Exercises"), ("lab", "Lab"), ("capstone", "Project"), ("cheatsheet", "Cheat sheet")):
        p = c.path(name + ".md")
        if os.path.exists(p):
            d = parse(p)
            h = doc_html(d, c) + (needed(d) if name == "exercises" else "")
            if name == "capstone":
                h = f'<div class="project" data-project="{c.book.slug}/{c.id}/capstone">{h}</div>'
            if name == "lab":
                h += files_html(lab_files(c), "The files of this lab", "Save the ones you need in one folder. A file that shows a later state gives the answer away, so open it only when you are stuck.")
            if name == "cheatsheet":
                keeps = "".join(f'<li>{inline(b.text.replace(chr(10), " "))}</li>' for x in c.section_files() for b in parse(x).blocks if b.kind == "keep")
                if keeps:  # collected from the sections, so the sheet and the chapter cannot disagree
                    cut = h.find("</h1>") + 5
                    h = h[:cut] + f'<section class="panel keeps"><h3>Keep this</h3><ol>{keeps}</ol></section>' + h[cut:]
                h = f'<div class="sheet">{h}</div>'
            parts.append((f"{c.id}/{name}", d.title() if name != "cheatsheet" else label, h, plain(d)))
    from cards import load
    deck = load(c)
    if deck:
        cards = "".join(f'<li class="card"><div class="f">{inline(a)}</div><div class="b">{inline(b)}</div></li>' for a, b in deck)
        parts.append((f"{c.id}/cards", "Flashcards", f'<h1>Flashcards</h1><p class="lead">Say the answer first, then turn the card.</p><ol class="cards" data-cards>{cards}</ol>', ""))
    return parts


def opener(book, c, i, parts, map_of_ideas):
    m = c.meta
    can = "".join(f"<li>{inline(x)}</li>" for x in m.get("can") or c.entry.get("can") or [])
    links = ", ".join(f'<a href="#/{x.id}">{inline(x.title)}</a>' for x in (book.chapter(y) for y in c.entry.get("needs") or []))
    contents = "".join(f'<li><a href="#/{a}">{inline(t)}</a></li>' for a, t, _, _ in parts)
    return (f'<header class="ch-head"><p class="ch-no">Chapter {i}</p><h1>{inline(c.title)}</h1>' + (f'<div class="lead">{prose(m["why"])}</div>' if m.get("why") else "")
            + f'<p class="acts noprint"><a class="btn big go" data-start="{c.id}" href="#/{parts[0][0]}">Start reading</a><span class="needs">{"Read first: " + links if links else "You need nothing before this."}</span></p></header>'
            + '<div class="pair">' + (f'<section class="can"><h2>Afterwards you can</h2><ul>{can}</ul></section>' if can else "") + f'<section class="inlist"><h2>Sections</h2><ol class="secs">{contents}</ol></section></div>'
            + (f'<h2>In short</h2>{prose(m["summary"])}' if m.get("summary") else "") + (f'<div class="thread"><h2>What you add to the project</h2>{prose(m["thread"])}</div>' if m.get("thread") and not format2.small(book) else "") + map_of_ideas)


def build_book(book, pdfs=False):
    """pdfs: the PDFs exist or are about to, so the print window may offer them."""
    svg, names = book_graph(book)
    main, tree, search, gloss, ideas_of = [], [], [], {}, {}
    for i, c in enumerate(book.chapters, 1):
        parts = chapter_parts(c) if c.written else []
        kids = "".join(f'<li><a href="#/{a}">{inline(t)}</a></li>' for a, t, _, _ in parts)
        label = f'<span>{i}</span>{inline(c.title)}'
        tree.append(f'<li data-ch="{c.id}">' + (f'<details><summary><a href="#/{c.id}">{label}</a></summary><ol>{kids}</ol></details>' if parts else f'<div class="soon">{label}<em>planned</em></div>') + "</li>")
        if not parts:
            continue
        gloss[c.id] = glossary(c)
        drawn, ideas_of[c.id] = ideas(c, gloss[c.id], {os.path.basename(p): f"{c.id}/{k}" for k, p in enumerate(c.section_files(), 1)})
        main.append(f'<article data-page="{c.id}" data-title="{html.escape(c.title, quote=True)}" hidden>{opener(book, c, i, parts, drawn)}</article>')
        n = len(c.section_files())
        for k, (a, t, h, s) in enumerate(parts, 1):
            crumb = f'<p class="crumb noprint"><a href="#/{c.id}">{i}. {inline(c.title)}</a><i></i>{f"<span>Section {k} of {n}</span>" if k <= n else ""}</p>'
            named = f' data-ref="{book.slug}/{c.id}/{os.path.basename(c.section_files()[k - 1])[:-3]}"' if k <= n else ""
            main.append(f'<article data-page="{a}" data-title="{html.escape(t, quote=True)}"{named} hidden>{crumb}{h}</article>')
            search.append([a, t, c.title, s])
    maths = bool(re.search(r'class="tex|&quot;tex&quot;: &quot;[^&]', "".join(main)))
    chapters = [{"id": c.id, "title": c.title, "needs": book.required(c.id), "written": c.written, "can": [inline(x) for x in (c.meta.get("can") or c.entry.get("can") or [])]} for c in book.chapters]
    first = next((c.id for c in book.chapters if c.written), "")
    cover = (f'<article data-page="" data-title="{html.escape(book.title, quote=True)}"><header class="cover"><div class="say-it"><h1>{inline(book.title)}</h1><p>{inline(book.meta.get("subtitle", ""))}</p>{f'<div class="acts noprint"><a class="btn big go" data-start href="#/{first}">Start reading</a></div>' if first else ""}</div>{motif(book)}</header>'
             + (f'<section class="thread"><h2>The project you build</h2>{prose(book.meta["thread"])}</section>' if book.meta.get("thread") else "")
             + f'<section class="map" data-map><h2>What needs what</h2><p>Choose a chapter to see what you must read first and what you can skip.</p><div class="stage">{svg}</div><div class="pick" aria-live="polite"></div></section></article>')
    body = (f'<nav class="side" id="side" aria-label="Contents"><a class="home" href="#/">{inline(book.title)}</a><ol class="tree">{"".join(tree)}</ol></nav><main id="main">{cover}{"".join(main)}<nav class="turn" aria-label="Next and previous"></nav></main>')
    pdfs = pdfs or os.path.exists(os.path.join(book.dir, "print"))
    data = {"kind": "book", "compact": bool(book.meta.get("pages")), "pdfs": pdfs, "subtitle": book.meta.get("subtitle", ""), "slug": book.slug, "title": book.title, "chapters": chapters, "nodes": names, "ideas": ideas_of, "search": search, "gloss": gloss, "learn": learn.of_books([book])}
    out = os.path.join(book.dir, "index.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(page("book", book.title, body, data, maths, own(book)))
    return out


def build_library(root, title="Understudy"):
    cards, data = [], []
    for b in books(root):
        svg, names = book_graph(b)
        rows = []
        for i, c in enumerate(b.chapters, 1):
            secs = "".join(f'<li><a href="books/{b.slug}/index.html#/{c.id}/{j}">{inline(parse(p).title())}</a></li>' for j, p in enumerate(c.section_files(), 1))
            head = f'<span>{i}</span>{inline(c.title)}'
            rows.append(f'<li data-ch="{c.id}">' + (f'<details><summary><a href="books/{b.slug}/index.html#/{c.id}">{head}</a></summary><ol>{secs}</ol></details>' if c.written else f'<div class="soon">{head}<em>planned</em></div>') + "</li>")
        done = sum(c.written for c in b.chapters)
        pdfs = "".join(f'<a class="btn" href="books/{b.slug}/{f}">{t}</a>' for f, t in (("book.pdf", "PDF"), ("answers.pdf", "Answers PDF")) if os.path.exists(os.path.join(b.dir, f)))
        cards.append(f'<li data-book="{b.slug}" style="{own(b)}"><a class="bookcover" href="books/{b.slug}/index.html" aria-label="{html.escape(b.title, quote=True)}"><b>{inline(b.title)}</b><span class="sub">{inline(b.meta.get("subtitle", ""))}</span>{motif(b)}</a>'
                     f'<div class="under"><a class="blurb" href="books/{b.slug}/index.html"><b>{inline(b.title)}</b><span>{inline(b.meta.get("subtitle", ""))}</span></a>{done} of {len(b.chapters)} chapters written<span class="got"><i style="width:{100 * done // max(len(b.chapters), 1)}%"></i></span><span class="acts"><button class="btn" aria-expanded="false" aria-controls="bk-{b.slug}">Chapters</button>{pdfs}</span></div></li>'
                     f'<li class="opened" id="bk-{b.slug}" style="{own(b)}" hidden><h2>{inline(b.title)}</h2><div class="two"><ol class="tree">{"".join(rows)}</ol>'
                     f'<div class="map" data-map><p>Choose a chapter to see what you must read first and what you can skip.</p><div class="pick" aria-live="polite"></div><div class="stage">{svg}</div></div></div></li>')
        data.append({"slug": b.slug, "title": b.title, "nodes": names, "chapters": [{"id": c.id, "title": c.title, "needs": b.required(c.id), "written": c.written, "can": [inline(x) for x in (c.meta.get("can") or c.entry.get("can") or [])]} for c in b.chapters]})
    body = f'<main id="main" class="shelf"><header><h1>{html.escape(title)}</h1><p>Computer science books that start from nothing and end at the real thing.</p></header>{f'<ol class="covers">{"".join(cards)}</ol>' if cards else "<p>No books yet.</p>"}</main>'
    out = os.path.join(root, "index.html")
    known = learn.of_books(books(root), inside=False)
    with open(out, "w", encoding="utf-8") as f:
        f.write(page("library", title, body, {"kind": "library", "books": data, "learn": known}, maths='class="tex' in "".join([x["f"] + x["b"] for x in known["cards"]] + [x["name"] + x["html"] for x in known["ideas"]])))
    return out


def chromium():
    """The browser Playwright knows, or the newest one already on this machine."""
    from setup import browser
    return browser()


def build_pdf(book, chapter=None, answers=False):
    """Print the page's own print view, so the PDF and the reader's Print button give the same pages.

    Two passes: the first finds the page each section starts on, the second prints those numbers in the contents.
    """
    from playwright.sync_api import sync_playwright
    from pypdf import PdfReader
    if chapter:
        os.makedirs(os.path.join(book.dir, "print"), exist_ok=True)
    out = os.path.join(book.dir, *(("print", chapter + ".pdf") if chapter else ("answers.pdf" if answers else "book.pdf",)))
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=chromium())
        pg = b.new_page()
        pg.goto("file://" + os.path.join(book.dir, "index.html"))
        pg.wait_for_function("document.documentElement.dataset.ready==='1'")
        pg.evaluate("([c, a]) => window.understudy.paper(c, a)", [chapter or "", "only" if answers else "with" if chapter and book.meta.get("pages") else ""])
        save = lambda: pg.pdf(path=out, prefer_css_page_size=True, print_background=True, outline=True, tagged=True)
        save()
        r = PdfReader(out)
        pages = {k.lstrip("/"): r.get_destination_page_number(d) + 1 for k, d in r.named_destinations.items()}
        pg.evaluate("(n) => window.understudy.number(n)", pages)
        save()
        b.close()
    return out


def build_pdfs(slug_dir):
    """book.pdf, answers.pdf and one PDF for each written chapter."""
    import concurrent.futures as cf
    book = Book(slug_dir)
    jobs = [(None, False), (None, True)] + [(c.id, False) for c in book.chapters if c.written]
    with cf.ProcessPoolExecutor(min(4, len(jobs))) as ex:
        return list(ex.map(_pdf_job, [(slug_dir, *j) for j in jobs]))


def _pdf_job(job):
    return build_pdf(Book(job[0]), job[1], job[2])
