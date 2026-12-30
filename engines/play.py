"""Graphs the reader operates. Say what the inputs are and what each graph shows; the page draws, and draws again at every change.

  ```play
  title: Move the line
  alt: Rent against floor area, with a line set by two numbers.       (what a blind reader is told)
  data: [[30, 9], [50, 12], [80, 19]]                                  optional points; px and py in formulas
  inputs: {w: {value: 0.1, min: 0, max: 0.5, step: 0.01, label: weight}, b: {value: 2, min: -5, max: 10}}     'hide: true' leaves one without a slider, for moves to change
  let: {gw: "mean(2*(w*px + b - py)*px)"}                              helpers, not shown
  show:
    - {name: loss, is: "mean((w*px + b - py)**2)", say: "The mean of the squared errors."}
  formula: "rent = @w \\\\times area + @b"                               TeX; @name is filled in live
  graphs:                                                              one or two
    - x: floor area, 0..100
      y: rent, 0..30
      marks: [points, {line: w*x + b, name: the line}, {residuals: w*x + b}, {squares: w*x + b}]
      drag: points | {x: w, y: b} | {line: [w, b]}                     what a finger can move here; {line} gives the line two handles
    - x: weight, 0..0.5
      y: loss, 0..300
      marks: [{line: "mean((x*px + b - py)**2)"}, {dot: [w, loss]}, {trail: [w, loss]}, {vline: w}]
  moves: [{name: Take one step, set: {w: w - 0.0001*gw}, times: 1}]    buttons that change inputs, all at once
  cases:                                                               two to four settings worth comparing: buttons on the page, still pictures side by side in the PDF
    - {name: Too flat, set: {w: 0.05}, say: "Every large flat lies above the line."}
    - {name: After 50 steps, set: {w: 0, b: 0}, run: Take one step, times: 50, say: "..."}
  goals: [{do: "Bring the loss under 5.", when: "loss < 5", then: "The line now runs through the points."}]

Marks: points, line, residuals, squares, dot, trail, vline, hline, heights (a formula in x and y, shaded: a map seen from above).
Options of a mark: name (the legend), dashed: true. In formulas: + - * / ** % sin cos exp log sqrt abs max min, 'a if b else c', mean(...) and sum(...) over the data, n.

  ```play
  kind: subnet                       32 bits to touch: the address, the prefix, and what the mask leaves
  inputs: {address: 192.168.10.70, prefix: 26}
"""
import ast
import html
import itertools
import json
import math
import re

import plot
import widgets
from draw import DrawError

ONE = {"line": ("x",), "residuals": ("x",), "squares": ("x",), "vline": (), "hline": (), "heights": ("x", "y")}
TWO = {"dot", "trail"}
KEYS = {"title", "alt", "kind", "data", "inputs", "let", "show", "formula", "graphs", "moves", "goals", "cases"}
NAME = re.compile(r"^[A-Za-z_]\w*$")


class Sheet:
    """Every formula of one widget: checked, worked out in Python, and turned into JavaScript."""

    def __init__(self, data, line):
        self.data, self.line, self.cache = data, line, {}

    def compiled(self, text, names):
        key = (str(text), tuple(names))
        if key in self.cache:
            return self.cache[key]
        try:
            tree = ast.parse(key[0].strip(), mode="eval")
        except SyntaxError:
            raise DrawError(self.line, f"cannot read the formula '{text}'. Write it as in Python, such as 2*x**2 - 1.")
        extra = {"px", "py"} if self.data else set()

        def check(node, inside=False):
            if not isinstance(node, plot.OK):
                raise DrawError(self.line, f"'{ast.unparse(node)}' is not allowed in a formula.")
            if isinstance(node, ast.Call):
                if not isinstance(node.func, ast.Name):
                    raise DrawError(self.line, f"'{ast.unparse(node)}' is not allowed in a formula.")
                if node.func.id in ("mean", "sum"):
                    if not self.data:
                        raise DrawError(self.line, f"'{node.func.id}(...)' needs 'data:'.")
                    if len(node.args) != 1 or inside:
                        raise DrawError(self.line, f"'{ast.unparse(node)}': mean and sum take one formula in px and py, and do not nest.")
                    return check(node.args[0], True)
            if isinstance(node, ast.Name) and node.id not in plot.FUNCS and node.id not in names and not (inside and node.id in extra):
                raise DrawError(self.line, f"unknown name '{node.id}' in '{text}'. Known here: {', '.join(names)}" + ("; px and py only inside mean(...) or sum(...)." if node.id in ("px", "py") else "."))
            for child in ast.iter_child_nodes(node):
                check(child, inside)
        check(tree.body)

        class Over(ast.NodeTransformer):
            def visit_Call(self, node):
                self.generic_visit(node)
                if node.func.id in ("mean", "sum"):
                    node.args = [ast.Lambda(ast.arguments([], [ast.arg("px"), ast.arg("py")], None, [], [], None, []), node.args[0])]
                return node
        code = compile(ast.fix_missing_locations(Over().visit(tree)), "formula", "eval")
        total = lambda f: sum(f(a, b) for a, b in self.data)
        tools = {"__builtins__": {}, **plot.FUNCS, "sum": total, "mean": lambda f: total(f) / len(self.data)}

        def run(env):
            try:
                v = eval(code, {**tools, **env})
                return v if isinstance(v, (int, float)) and math.isfinite(v) else None
            except (ValueError, ZeroDivisionError, OverflowError):
                return None
        self.cache[key] = run
        return run

    def js(self, text, names):
        self.compiled(text, names)
        return plot.to_js(text)


def axis(text, line):
    m = re.match(r"^(.*?),?\s*(-?[\d.]+)\s*\.\.\s*(-?[\d.]+)\s*$", str(text or ""))
    if not m or float(m[2]) >= float(m[3]):
        raise DrawError(line, f"write an axis as 'label, 0..10', not '{text}'.")
    return {"label": m[1].strip(), "lo": float(m[2]), "hi": float(m[3])}


def read_inputs(raw, line, reserved=()):
    out = {}
    for k, v in (raw or {}).items():
        v = dict(v) if isinstance(v, dict) else {"value": v}
        if not NAME.match(str(k)) or k in plot.FUNCS or k in ("x", "y", "px", "py", "n", "mean", "sum", "D", "F", *reserved):
            raise DrawError(line, f"an input cannot be called '{k}'.")
        try:
            value = float(v["value"])
            lo, hi = float(v.get("min", min(0, value * 2))), float(v.get("max", max(value * 2, 1)))
        except (KeyError, TypeError, ValueError):
            raise DrawError(line, f"input '{k}' needs a number: {{value: 2, min: 0, max: 10, step: 0.1}}.")
        if not lo <= value <= hi:
            raise DrawError(line, f"input '{k}' starts at {value:g}, outside {lo:g}..{hi:g}.")
        out[str(k)] = {"value": value, "min": lo, "max": hi, "step": float(v.get("step") or 10 ** math.floor(math.log10((hi - lo) / 50))), "label": str(v.get("label", k)), **({"hide": True} if v.get("hide") else {})}
    if not out:
        raise DrawError(line, "needs 'inputs:', the numbers the reader may change.")
    return out


def read(d, line):
    """Check everything and return what the page's script needs."""
    odd = set(d) - KEYS
    if odd:
        raise DrawError(line, f"unknown key '{sorted(odd)[0]}'. Use {', '.join(sorted(KEYS))}.")
    if not d.get("alt"):
        raise DrawError(line, "needs 'alt:', one sentence on what the graphs show.")
    try:
        data = [(float(a), float(b)) for a, b in d.get("data") or []]
    except (TypeError, ValueError):
        raise DrawError(line, "write 'data: [[1, 2], [3, 5]]'.")
    s = Sheet(data, line)
    inputs = read_inputs(d.get("inputs"), line)
    names, steps = [*inputs, "n"], []

    def named(k, text, shown):
        if not NAME.match(str(k)) or k in names or k in plot.FUNCS or k in ("x", "y", "px", "py"):
            raise DrawError(line, f"the name '{k}' cannot be used, or is used twice.")
        steps.append({"name": k, "is": s.js(text, names), **shown})
        steps[-1]["py"] = s.compiled(text, tuple(names))
        names.append(k)
    for k, v in (d.get("let") or {}).items():
        named(k, v, {"hide": True})
    for r in d.get("show") or []:
        if not isinstance(r, dict) or not {"name", "is", "say"} <= set(r):
            raise DrawError(line, "every line of 'show' needs name, is and say.")
        named(r["name"], r["is"], {"say": widgets_inline(r["say"]), "digits": int(r.get("digits", 4))})

    def env(values):
        e = {**values, "n": len(data)}
        for st in steps:
            e[st["name"]] = st["py"](e)
            if e[st["name"]] is None:
                return e, st["name"]
        return e, None
    start, fault = env({k: v["value"] for k, v in inputs.items()})
    if fault:
        raise DrawError(line, f"'{fault}' has no value at the start.")

    graphs = []
    for g in d.get("graphs") or []:
        X, Y = axis(g.get("x"), line), axis(g.get("y"), line)
        on = lambda x, y: X["lo"] <= x <= X["hi"] and Y["lo"] <= y <= Y["hi"]
        marks = []
        for m in g.get("marks") or []:
            m = {m: True} if isinstance(m, str) else dict(m)
            name, dashed = str(m.pop("name", "")), bool(m.pop("dashed", False))
            if len(m) != 1:
                raise DrawError(line, f"a mark has one kind, with 'name' and 'dashed' beside it: {m}")
            (what, f), = m.items()
            if what == "points":
                if not data:
                    raise DrawError(line, "the mark 'points' needs 'data:'.")
                if not all(on(*p) for p in data):
                    raise DrawError(line, "some data points lie outside the axes. Widen x or y.")
                f = None
            elif what in TWO:
                if not isinstance(f, list) or len(f) != 2:
                    raise DrawError(line, f"write '{{{what}: [x formula, y formula]}}'.")
                at = [s.compiled(t, tuple(names))(start) for t in f]
                if None in at or not on(*at):
                    raise DrawError(line, f"the {what} starts at {at}, outside the axes of its graph.")
                f = [s.js(t, tuple(names)) for t in f]
            elif what in ONE:
                if what in ("residuals", "squares") and not data:
                    raise DrawError(line, f"the mark '{what}' needs 'data:'.")
                run = s.compiled(f, (*names, *ONE[what]))
                if what == "line" and not any(v is not None and Y["lo"] <= v <= Y["hi"] for k in range(121) for v in [run({**start, "x": X["lo"] + (X["hi"] - X["lo"]) * k / 120})]):
                    raise DrawError(line, f"the line '{f}' cannot be seen at the start: it lies outside the axes.")
                f = s.js(f, (*names, *ONE[what]))
            else:
                raise DrawError(line, f"no mark '{what}'. Use points, line, residuals, squares, dot, trail, vline, hline or heights.")
            marks.append({"what": what, "f": f, "name": name, "dashed": dashed})
        if not marks:
            raise DrawError(line, "a graph needs 'marks:'.")
        drag = g.get("drag")
        if isinstance(drag, dict):
            used = drag.get("line") or list(drag.values())
            if not all(k in inputs for k in used) or set(drag) - {"x", "y", "line"} or ("line" in drag and len(used) != 2):
                raise DrawError(line, "write 'drag: points', 'drag: {x: INPUT, y: INPUT}' or 'drag: {line: [SLOPE, START]}'.")
        elif drag not in (None, "points"):
            raise DrawError(line, "write 'drag: points', 'drag: {x: INPUT}' or 'drag: {line: [SLOPE, START]}'.")
        graphs.append({"x": X, "y": Y, "marks": marks, "drag": drag})
    if not 1 <= len(graphs) <= 2:
        raise DrawError(line, "needs one or two 'graphs:'. For numbers alone use a try fence.")

    moves = []
    for m in d.get("moves") or []:
        if not m.get("name") or not m.get("set") or set(m["set"]) - set(inputs):
            raise DrawError(line, "a move needs a name and 'set: {INPUT: formula}'.")
        moves.append({"name": str(m["name"]), "times": int(m.get("times", 1)), "set": {k: s.js(v, tuple(names)) for k, v in m["set"].items()},
                      "py": {k: s.compiled(v, tuple(names)) for k, v in m["set"].items()}})
    goals = []
    for g in d.get("goals") or []:
        if not {"do", "when", "then"} <= set(g):
            raise DrawError(line, "a goal needs do, when and then.")
        goals.append({"do": widgets_inline(g["do"]), "then": widgets_inline(g["then"]), "when": s.js(g["when"], tuple(names)), "py": s.compiled(g["when"], tuple(names)), "raw": g["do"]})

    # every value on a grid of inputs, and every goal within reach
    per = {1: 41, 2: 41, 3: 13, 4: 7}.get(len(inputs), 4)
    met = [False] * len(goals)

    def look(e):
        for i, g in enumerate(goals):
            met[i] = met[i] or bool(g["py"](e))
    if goals and goals[0]["py"](start):
        raise DrawError(line, f"the first goal, '{goals[0]['raw']}', is already met at the start.")
    for combo in itertools.product(*[[v["min"] + (v["max"] - v["min"]) * k / (per - 1) for k in range(per)] for v in inputs.values()]):
        values = dict(zip(inputs, combo))
        e, fault = env(values)
        if fault:
            raise DrawError(line, f"'{fault}' has no value when " + ", ".join(f"{k} = {v:g}" for k, v in values.items()) + ". Narrow the inputs or change the formula.")
        look(e)
    begin = {k: v["value"] for k, v in inputs.items()}
    for k, v in inputs.items() if goals else ():  # one input alone, at every position of its slider
        n = min(int((v["max"] - v["min"]) / v["step"] + 1.5), 2000)
        for i in range(n):
            e, fault = env({**begin, k: round(min(v["min"] + i * v["step"], v["max"]), 10)})
            if not fault:
                look(e)
    for first in ({k: v["value"] for k, v in inputs.items()}, {k: v["max"] for k, v in inputs.items()}):
        for m in moves:
            values = dict(first)
            for _ in range(300):
                e, fault = env(values)
                if fault:
                    break
                look(e)
                new = {k: f(e) for k, f in m["py"].items()}
                if None in new.values() or any(abs(v) > 1e12 for v in new.values()):
                    break
                values.update(new)
    counts = [int((v["max"] - v["min"]) / v["step"] + 1.5) for v in inputs.values()]
    if not all(met) and len(inputs) > 1 and math.prod(counts) <= 60000:  # every position of every slider together
        for at in itertools.product(*map(range, counts)):
            e, fault = env({k: round(min(v["min"] + i * v["step"], v["max"]), 10) for i, (k, v) in zip(at, inputs.items())})
            if not fault:
                look(e)
            if all(met):
                break
    if not any(g["drag"] == "points" for g in graphs):
        for ok, g in zip(met, goals):
            if not ok:
                raise DrawError(line, f"the goal '{g['raw']}' was not reached for any of the inputs tried. Loosen it, or widen the inputs.")

    cases = read_cases(d, line, {k: (v["min"], v["max"]) for k, v in inputs.items()})
    for c in cases:
        run = c.pop("run", None)
        c["move"] = next((i for i, m in enumerate(moves) if m["name"] == run), None)
        if run is not None and c["move"] is None:
            raise DrawError(line, f"case '{c['name']}' runs '{run}', which is no move. There is: {', '.join(m['name'] for m in moves) or 'none'}.")
        fault = env({**begin, **c["set"]})[1]
        if fault:
            raise DrawError(line, f"case '{c['name']}': '{fault}' has no value.")

    tex = str(d.get("formula") or "")
    for k in re.findall(r"@(\w+)", tex):
        if k not in names:
            raise DrawError(line, f"the formula shows @{k}, which is not an input or a result.")
    clean = lambda rows: [{k: v for k, v in r.items() if k not in ("py", "raw")} for r in rows]
    return {"alt": str(d["alt"]), "data": data, "inputs": inputs, "steps": clean(steps), "graphs": graphs, "moves": clean(moves), "goals": clean(goals), "cases": cases, "tex": tex}


def read_cases(d, line, allowed):
    """allowed: setting -> (lowest, highest) or a list of choices"""
    out = []
    for c in d.get("cases") or []:
        if not isinstance(c, dict) or not {"name", "say"} <= set(c) or set(c) - {"name", "say", "set", "run", "times", "at"}:
            raise DrawError(line, "a case needs name and say, and may have set, run, times and at.")
        for k, v in (c.get("set") or {}).items():
            if k not in allowed:
                raise DrawError(line, f"case '{c['name']}' sets '{k}'. It can set {', '.join(allowed)}.")
            a = allowed[k]
            if not (v in a or str(v) in a if isinstance(a, list) else isinstance(v, (int, float)) and a[0] <= v <= a[1]):
                raise DrawError(line, f"case '{c['name']}': {k} cannot be {v}.")
        out.append({**c, "name": str(c["name"]), "say": widgets_inline(c["say"]), "set": dict(c.get("set") or {})})
    if not 2 <= len(out) <= 4:
        raise DrawError(line, "needs two to four 'cases:', the settings a reader should compare. They are buttons on the page and still pictures in the PDF: {name: Too fast, set: {r: 0.04}, say: what to notice}.")
    return out


def widgets_inline(text):
    import build
    return build.inline(str(text))


def subnet(d, line):
    v = {k: (x["value"] if isinstance(x, dict) else x) for k, x in (d.get("inputs") or {}).items()}
    try:
        widgets.subnet_rows(v["address"], int(v["prefix"]))
    except (KeyError, ValueError) as e:
        raise DrawError(line, f"kind subnet needs inputs address and prefix: {e}")
    return {"kind": "subnet", "alt": d.get("alt") or "The 32 bits of an address, and the bits the prefix keeps.", "address": str(v["address"]), "prefix": int(v["prefix"])}


def render(body, line, md):
    d = widgets._yaml(body, line)
    if d.get("kind") not in (None, "subnet"):
        raise DrawError(line, f"no play kind '{d['kind']}'. Leave it out, or use subnet.")
    data = subnet(d, line) if d.get("kind") == "subnet" else read(d, line)
    title = md(str(d.get("title", "Change the numbers")))
    return f'<figure class="play" data-play="{html.escape(json.dumps(data, ensure_ascii=False), quote=True)}" aria-label="{html.escape(data["alt"], quote=True)}"><figcaption class="pl-title">{title}</figcaption></figure>'
