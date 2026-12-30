"""Things the reader steps through or changes. In the PDF every one becomes a still version.

  ```derive                 a derivation or numerical, one line at a time
  title: ...
  E = (y - wx)^2 || what was done || why it is allowed
  = [[y^2 - 2ywx]] + w^2x^2 || ...            [[...]] marks the part that changed

  ```steps                  an algorithm's states (YAML)
  alt: ...     title: ...
  kind: flow | network | tree | array | table | text
  base: |                   the drawing, as in 'us help diagram' (not for table and text)
    a: A
    a -- b : 4
  cols: [node, distance]    (table)      rows: [[A, 0], [B, "?"]]
  frames:
    - say: what changes and why             (required in every frame)
      mark: [a]             boxes; for array "data 1"; for table "row,col" counted from 0
      path: [a-b]           arrows to highlight
      state: {a: 0}         text under a box
      base: |               a new drawing for this frame (array, or to replace the first)
      set: {"1,1": 4}       table cells that change
      text: ...             (text) shown as code
      vars: {i: 0}

  ```trace                  runs Python for real and shows each line, variable and output
  code
  ---
  3: say this when line 3 is about to run

  ```try                    the reader changes the inputs and sees each step (YAML)
  title: ...
  inputs: {w: 2, x: 3, r: {value: 0.1, min: 0, max: 1, step: 0.01, label: learning rate}}
  steps:
    - {name: p, is: w*x, say: The prediction.}
  or   kind: subnet   inputs: {address: 192.168.10.70, prefix: 26}
"""
import html
import ipaddress
import json
import re

import yaml

import draw
import plot
import memory
from draw import DrawError
from runner import execute


def _head(body, line):
    title, alt, rest = "", "", []
    for i, raw in enumerate(body.splitlines(), 1):
        if raw.startswith("title:"):
            title = raw[6:].strip()
        elif raw.startswith("alt:"):
            alt = raw[4:].strip()
        elif raw.strip():
            rest.append((line + i, raw.strip()))
    return title, alt, rest


def _yaml(body, line):
    try:
        d = yaml.safe_load(body)
    except yaml.YAMLError as e:
        mark = getattr(e, "problem_mark", None)
        raise DrawError(line + (mark.line + 1 if mark else 0), f"not valid YAML: {getattr(e, 'problem', e)}. Put text with ':' or '#' in quotes.")
    if not isinstance(d, dict):
        raise DrawError(line, "write 'key: value' lines.")
    return d


def player(kind, title, frames, cls=""):
    """frames: list of (picture html, words html). Buttons are added by the page's script."""
    out = [f'<figure class="player {kind} {cls}" data-player><figcaption class="pl-title">{title}</figcaption><ol class="frames">']
    for i, (pic, say) in enumerate(frames):
        out.append(f'<li class="frame" data-n="{i + 1}"><div class="pic">{pic}</div><div class="say">{say}</div></li>')
    return "".join(out) + "</ol></figure>"


def mark_changes(tex):
    out, depth, i = "", 0, 0
    while i < len(tex):
        if tex.startswith("[[", i):
            out, depth, i = out + r"\htmlClass{chg}{", depth + 1, i + 2
        elif tex.startswith("]]", i) and depth:
            out, depth, i = out + "}", depth - 1, i + 2
        else:
            out, i = out + tex[i], i + 1
    return out


def tex(s, display=False):
    return f'<span class="tex{" big" if display else ""}">{html.escape(s)}</span>'


def derive(body, line, md):
    title, _, rows = _head(body, line)
    lines = []
    for n, raw in rows:
        p = [x.strip() for x in raw.split("||")]
        if len(p) < 2 or not p[1]:
            raise DrawError(n, "write 'formula || what was done || why it is allowed'.")
        if p[0].count("[[") != p[0].count("]]"):
            raise DrawError(n, "'[[' and ']]' do not match.")
        lines.append((mark_changes(p[0]), p[1], p[2] if len(p) > 2 else ""))
    if len(lines) < 2:
        raise DrawError(line, "a derivation needs at least two lines.")
    for (n, _), l in list(zip(rows, lines))[1:]:
        if not l[2]:
            raise DrawError(n, "say why this step is allowed: 'formula || what || why'.")
    out = [f'<figure class="player derive" data-player="stack"><figcaption class="pl-title">{md(title or "Step by step")}</figcaption><ol class="frames">']
    for i, (t, what, why) in enumerate(lines, 1):
        out.append(f'<li class="frame" data-n="{i}"><div class="pic">{tex(t, True)}</div><div class="say"><b>{md(what)}</b>' + (f'<span class="why">{md(why)}</span>' if why else "") + "</div></li>")
    return "".join(out) + "</ol></figure>"


def _chips(d):
    return '<div class="vars">' + "".join(f"<span><i>{html.escape(str(k))}</i>{html.escape(str(v))}</span>" for k, v in d.items()) + "</div>" if d else ""


def steps(body, line, md):
    d = _yaml(body, line)
    kind, frames = d.get("kind", "text"), d.get("frames") or []
    if not d.get("alt"):
        raise DrawError(line, "needs 'alt:', one sentence on what the player shows.")
    if len(frames) < 2:
        raise DrawError(line, "needs at least two frames.")
    if kind not in ("flow", "network", "tree", "array", "table", "text"):
        raise DrawError(line, f"no steps kind '{kind}'. Use flow, network, tree, array, table or text.")
    room = {}
    for f in frames:
        for k, v in (f.get("state") or {}).items():
            room[k] = max(room.get(k, 0), len(str(v)))
    cells = [list(map(str, r)) for r in d.get("rows", [])]
    base, state, out = d.get("base", ""), {}, []
    for i, f in enumerate(frames, 1):
        if not f.get("say"):
            raise DrawError(line, f"frame {i} has no 'say'. Tell the reader what changed and why.")
        marks = [str(m) for m in f.get("mark") or []]
        if kind == "table":
            changed = set()
            for k, v in (f.get("set") or {}).items():
                r, c = map(int, str(k).split(","))
                while len(cells) <= r:
                    cells.append([""] * len(d["cols"]))
                cells[r][c] = str(v)
                changed.add((r, c))
            hot = {tuple(map(int, m.split(","))) for m in marks} | changed
            pic = "<table><thead><tr>" + "".join(f"<th>{md(str(c))}</th>" for c in d["cols"]) + "</tr></thead><tbody>"
            for r, row in enumerate(cells):
                pic += "<tr>" + "".join(f'<td{" class=hot" if (r, c) in hot else ""}>{md(v)}</td>' for c, v in enumerate(row)) + "</tr>"
            pic += "</tbody></table>"
        elif kind == "text":
            pic = f"<pre>{html.escape(str(f.get('text', '')))}</pre>"
        else:
            base = f.get("base", base)
            state.update(f.get("state") or {})
            src = [(line, s.strip()) for s in base.splitlines() if s.strip()]
            svg = draw.Svg()
            if kind == "array":
                src += [(line, f"mark {m}") for m in marks]
                draw.array(svg, src)
            else:
                hot = {tuple(p.split("-", 1)) for p in f.get("path") or []}
                draw.graph(svg, src, kind, dict(state), room, marks, hot)
            words = f"{d['alt']} Step {i} of {len(frames)}."
            pic = svg.done(words)
            if svg.size[0] > draw.MAX_WIDTH:
                raise DrawError(line, f"too wide to read ({svg.size[0]:.0f} px). Use fewer boxes or 'dir: down' in base.")
            if svg.size[0] > draw.SLIM_WIDTH + 16:
                if kind == "array":
                    narrow = draw.slim(kind, src)
                else:
                    now, hot_ = dict(state), hot
                    narrow = draw.slim(kind, src, lambda s, ls: draw.graph(s, ls, kind, dict(now), room, marks, hot_))
                pic = draw.both(pic, narrow.done(words))
        out.append((pic + _chips(f.get("vars")), md(str(f["say"]))))
    return player("steps", md(d.get("title", "Step by step")), out)


long = lambda s: " class=long" if len(s.strip()) > 24 else ""  # may break on a phone
TRACER = '''
import sys, json, io
SRC = open("code.py").read()
frames, out, LIMIT = [], io.StringIO(), %d
def show(v):
    try: s = repr(v)
    except Exception: s = "?"
    return s if len(s) <= 60 else s[:57] + "..."
def named(k, v):
    return not k.startswith("__") and type(v).__name__ not in ("module", "function", "type", "builtin_function_or_method")
def keep(d):
    return {k: show(v) for k, v in d.items() if named(k, v)}
SNAP_HERE
def stack(f):
    out = []
    while f:
        if f.f_code.co_filename == "code.py": out.insert(0, ["" if f.f_code.co_name == "<module>" else f.f_code.co_name, dict(f.f_locals)])
        f = f.f_back
    return out
def tr(frame, event, arg):
    if frame.f_code.co_filename != "code.py": return None
    if event == "line":
        if len(frames) >= LIMIT: raise SystemExit("too many")
        frames.append([frame.f_lineno, frame.f_code.co_name, keep(frame.f_locals), out.getvalue(), look(stack(frame))])
    return tr
real, sys.stdout = sys.stdout, out
err, g = "", {"__name__": "__main__"}
try:
    code = compile(SRC, "code.py", "exec")
    sys.settrace(tr); exec(code, g)
except SystemExit as e: err = str(e) if str(e) == "too many" else ""
except Exception as e: err = type(e).__name__ + ": " + str(e)
finally: sys.settrace(None)
sys.stdout = real
print(json.dumps({"frames": frames, "end": keep(g), "last": look([["", g]]), "out": out.getvalue(), "err": err}))
'''


def typed_html(text, typed):
    """Output as HTML, with the reader's own typing marked. Each typed answer ends the next line that ends with it."""
    left, out = list(typed or []), []
    for l in text.split("\n"):
        if left and left[0] and l.endswith(left[0]):
            t = left.pop(0)
            out.append(f"{html.escape(l[: len(l) - len(t)])}<kbd>{html.escape(t)}</kbd>")
        else:
            out.append(html.escape(l))
    return "\n".join(out)


def trace(body, line, md, highlight, limit=60, library=None, typed=None):
    code, _, notes = body.partition("\n---\n")
    code, says = code.rstrip() + "\n", {}
    title, mem = "Watch it run", ""
    for i, raw in enumerate(notes.splitlines(), code.count("\n") + 2):
        m = re.match(r"^\s*(\d+|title|end|memory)\s*:\s*(.+)$", raw)
        if m:
            if m[1] == "memory":
                mem = m[2].strip()
            elif m[1] == "title":
                title = m[2]
            else:
                says[m[1]] = m[2]
        elif raw.strip():
            raise DrawError(line + i, "after '---', write '3: what to say when line 3 runs'.")
    got, status = execute("python", {**(library or {}), "main.py": (TRACER % limit).replace("SNAP_HERE", memory.SNAP), "code.py": code}, "main.py", typed)
    if status:
        raise DrawError(line, f"the trace could not run: {got[-200:]}")
    data = json.loads(got.splitlines()[-1])
    if data["err"] == "too many":
        raise DrawError(line, f"more than {limit} steps. Use a smaller input.")
    if data["err"] and "end" not in says:
        raise DrawError(line, f"the traced program stops with '{data['err']}'. Mend it, or, if that is the lesson, explain it: 'end: ...'.")
    rows, out, before = highlight(code), [], {}
    src = code.splitlines()

    pics = [f[4] for f in data["frames"]] + [data["last"]]
    drawn = mem == "on" or mem != "off" and any(memory.shared(p) for p in pics)  # two ways to one object: chips would show it as two
    past = [None]

    def frame(at, env, printed, say, pic):
        body_ = "".join(f'<span class="ln{" on" if k == at else ""}"><i>{k}</i>{r}</span>' for k, r in enumerate(rows, 1))
        chips = memory.picture(pic, past[0]) if drawn else '<div class="vars">' + "".join(f'<span class="{"new" if before.get(k) != v else ""}"><i>{html.escape(k)}</i>{html.escape(v)}</span>' for k, v in env.items()) + "</div>"
        past[0] = pic
        shown = f'<div class="screen"><b>Output</b><pre>{typed_html(printed, typed) or " "}</pre></div>'
        return f'<pre class="code">{body_}</pre>{chips}{shown}', say

    for at, name, env, printed, pic in data["frames"]:
        where = "" if name == "<module>" else f" Inside <code>{html.escape(name)}</code>."
        out.append(frame(at, env, printed, md(says.get(str(at), "")) or f"Line {at} runs next: <code{long(src[at - 1])}>{html.escape(src[at - 1].strip())}</code>.{where}", pic))
        before = env
    out.append(frame(0, data["end"], data["out"], md(says.get("end", "")) or (f"It stops with <code class=long>{html.escape(data['err'])}</code>." if data["err"] else "The program has ended."), data["last"]))
    return player("trace", md(title), out)


def subnet_rows(address, prefix):
    i = ipaddress.ip_interface(f"{address}/{prefix}")
    n = i.network
    b = lambda ip: ".".join(f"{int(o):08b}" for o in str(ip).split("."))
    usable = max(n.num_addresses - 2, 0) if prefix < 31 else n.num_addresses
    return [("Address in bits", b(i.ip)), ("Mask", f"{n.netmask}"), ("Mask in bits", b(n.netmask)), ("Network address", str(n.network_address)),
            ("Broadcast address", str(n.broadcast_address)), ("First host", str(n[1] if prefix < 31 else n[0])),
            ("Last host", str(n[-2] if prefix < 31 else n[-1])), ("Addresses for hosts", str(usable))]


def try_(body, line, md):
    d = _yaml(body, line)
    inputs, title = d.get("inputs") or {}, md(d.get("title", "Try your own values"))
    if not inputs:
        raise DrawError(line, "needs 'inputs:'.")
    spec, values = [], {}
    for k, v in inputs.items():
        v = v if isinstance(v, dict) else {"value": v}
        values[k] = v["value"]
        spec.append((k, v))
    if d.get("kind") == "subnet":
        try:
            rows = [(a, b, "") for a, b in subnet_rows(values["address"], int(values["prefix"]))]
        except (KeyError, ValueError) as e:
            raise DrawError(line, f"kind subnet needs inputs address and prefix: {e}")
        data = {"kind": "subnet"}
    else:
        env, rows, js = dict(values), [], []
        for s in d.get("steps") or []:
            if not {"name", "is", "say"} <= set(s):
                raise DrawError(line, "every step needs name, is and say.")
            v = plot.formula(str(s["is"]), line, tuple(env))(*env.values())
            if v is None:
                raise DrawError(line, f"'{s['is']}' has no value for the starting inputs.")
            env[s["name"]] = v
            rows.append((f'{s["name"]} = {s["is"]}', plot.num(v), md(s["say"])))
            js.append({"name": s["name"], "is": plot.to_js(s["is"])})
        if not rows:
            raise DrawError(line, "needs 'steps:'.")
        data = {"kind": "formula", "steps": js}
    ins = "".join(
        f'<label><span>{md(str(v.get("label", k)))}</span><input name="{html.escape(k)}" value="{html.escape(str(v["value"]))}" '
        + ('type="text" inputmode="decimal"' if isinstance(v["value"], str) else 'type="number" ' + " ".join(f'{a}="{v[a]}"' for a in ("min", "max") if a in v) + f' step="{v.get("step", "any")}"')
        + "></label>" for k, v in spec)
    body_ = "".join(f'<tr><th><code>{html.escape(a)}</code></th><td class="val">{html.escape(b)}</td>' + (f"<td>{c}</td>" if c else "") + "</tr>" for a, b, c in rows)
    return (f'<figure class="try" data-try="{html.escape(json.dumps(data), quote=True)}"><figcaption class="pl-title">{title}</figcaption>'
            f'<div class="ins">{ins}</div><table><tbody>{body_}</tbody></table><p class="bad" role="status"></p></figure>')
