"""Text to SVG plots.

  ```plot
  alt: what the plot shows (required)
  caption: optional
  x: hours studied, 0..10          axis label and range (the range may be left out)
  y: marks, 0..100
  line "best line": 5*x + 20       any formula in x: + - * / ** sin cos exp log sqrt abs
  line "steps" dashed: (0,1) (1,3)     or straight pieces through given points
  points "students": (1,24) (2,31)     also  points "class B" square: ...    A letter in front names a point: A (1,24) B (2,31)
  residuals: 5*x + 20              a drop line from every point to this formula
  boundary: x + y - 5              shade where this is above and below zero
  vline: 3 cut-off                 hline: 0
  note: (3,9) lowest point
  bars "count": Mon 4, Tue 7       (only bars, no other marks)
"""
import ast
import math
import re

from draw import DrawError, Svg, tw

FUNCS = {k: getattr(math, k) for k in ("sin", "cos", "tan", "exp", "log", "log2", "sqrt", "tanh", "pi", "e", "floor", "ceil")}
FUNCS |= {"abs": abs, "max": max, "min": min}
OK = (ast.Expression, ast.BinOp, ast.UnaryOp, ast.Call, ast.Name, ast.Load, ast.Constant, ast.Add, ast.Sub, ast.Mult,
      ast.Div, ast.Pow, ast.USub, ast.UAdd, ast.Mod, ast.Compare, ast.Lt, ast.Gt, ast.LtE, ast.GtE, ast.IfExp)


def formula(text, line, names=("x",)):
    try:
        tree = ast.parse(text.strip(), mode="eval")
    except SyntaxError:
        raise DrawError(line, f"cannot read the formula '{text}'. Write it as in Python, such as 2*x**2 - 1.")
    for node in ast.walk(tree):
        if not isinstance(node, OK):
            raise DrawError(line, f"'{ast.unparse(node)}' is not allowed in a formula.")
        if isinstance(node, ast.Name) and node.id not in FUNCS and node.id not in names:
            raise DrawError(line, f"unknown name '{node.id}' in a formula. Use {', '.join(names)} and {', '.join(FUNCS)}.")
    code = compile(tree, "formula", "eval")

    def f(*values):
        try:
            v = eval(code, {"__builtins__": {}}, {**FUNCS, **dict(zip(names, values))})
            return v if isinstance(v, (int, float)) and math.isfinite(v) else None
        except (ValueError, ZeroDivisionError, OverflowError):
            return None
    return f


OPS = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.Div: "/", ast.Lt: "<", ast.Gt: ">", ast.LtE: "<=", ast.GtE: ">="}


def to_js(text):
    """A checked formula as JavaScript, built from its syntax tree: Python and JavaScript differ on -x**2, on % and on a < b < c."""
    def go(n):
        if isinstance(n, ast.Constant):
            return repr(float(n.value)) if isinstance(n.value, (int, float)) else "NaN"
        if isinstance(n, ast.Name):
            return f"F.{n.id}" if n.id in FUNCS else n.id
        if isinstance(n, ast.UnaryOp):
            return f"({'-' if isinstance(n.op, ast.USub) else '+'}{go(n.operand)})"
        if isinstance(n, ast.BinOp):
            a, b = go(n.left), go(n.right)
            return f"F.pow({a},{b})" if isinstance(n.op, ast.Pow) else f"F.mod({a},{b})" if isinstance(n.op, ast.Mod) else f"({a}{OPS[type(n.op)]}{b})"
        if isinstance(n, ast.Compare):
            row = [go(n.left)] + [go(c) for c in n.comparators]
            return "(" + "&&".join(f"{a}{OPS[type(o)]}{b}" for a, o, b in zip(row, n.ops, row[1:])) + ")"
        if isinstance(n, ast.IfExp):
            return f"({go(n.test)}?{go(n.body)}:{go(n.orelse)})"
        if n.func.id in ("mean", "sum"):
            return f"F.{n.func.id}(D,(px,py)=>{go(n.args[0])})"
        return f"F.{n.func.id}({','.join(map(go, n.args))})"
    return go(ast.parse(str(text).strip(), mode="eval").body)


def ticks(lo, hi, want=6):
    raw = (hi - lo) / want
    mag = 10 ** math.floor(math.log10(raw))
    step = next(m * mag for m in (1, 2, 5, 10) if m * mag >= raw)
    first = math.ceil(lo / step - 1e-9) * step
    out = []
    while first <= hi + step * 1e-6:
        out.append(0.0 if abs(first) < step * 1e-6 else first)
        first += step
    return out


def num(v):
    s = f"{v:.6g}"
    return s.replace("-", "\u2212")


def points(text, line):
    ps = [(float(a), float(b)) for a, b in re.findall(r"\(\s*(-?[\d.eE+-]+)\s*,\s*(-?[\d.eE+-]+)\s*\)", text)]
    if not ps:
        raise DrawError(line, "needs points such as (1,2) (3,4).")
    return ps


def render(body, first_line=0, W=600, H=340):
    """W, H: the size of the frame. With the usual size the result also holds 'slim', the same plot for a phone."""
    small = W < 500
    alt = caption = ""
    ax = {"x": ["x", None], "y": ["y", None]}
    items, named = [], []
    for i, raw in enumerate(body.splitlines(), 1):
        s, n = raw.strip(), first_line + i
        if not s or s.startswith("#"):
            continue
        m = re.match(r'^(\w+)\s*(?:"([^"]*)")?\s*(\w+)?\s*:\s*(.*)$', s)
        if not m:
            raise DrawError(n, f"cannot read '{s}'. See 'us help plot'.")
        key, label, style, rest = m.groups()
        if key == "alt":
            alt = rest
        elif key == "caption":
            caption = rest
        elif key in ax:
            r = re.search(r",?\s*(-?[\d.]+)\s*\.\.\s*(-?[\d.]+)\s*$", rest)
            ax[key] = [rest[: r.start()] if r else rest, (float(r[1]), float(r[2])) if r else None]
        elif key == "line":
            pts = points(rest, n) if re.match(r"^\(\s*-?[\d.]+\s*,", rest) and "x" not in rest else None
            items.append(("line", label, style, pts or formula(rest, n), n))
        elif key == "points":
            items.append(("points", label, style, points(rest, n), n))
            named += [(name, float(a), float(b)) for name, a, b in re.findall(r"([A-Za-z]\w{0,5})\s*\(\s*(-?[\d.eE+-]+)\s*,\s*(-?[\d.eE+-]+)\s*\)", rest)]
        elif key == "residuals":
            items.append(("residuals", label, style, formula(rest, n), n))
        elif key == "boundary":
            items.append(("boundary", label, style, formula(rest, n, ("x", "y")), n))
        elif key in ("vline", "hline"):
            v = rest.split(None, 1)
            items.append((key, v[1] if len(v) > 1 else "", style, float(v[0]), n))
        elif key == "note":
            m2 = re.match(r"^(\([^)]*\))\s*(.+)$", rest)
            if not m2:
                raise DrawError(n, "write 'note: (x,y) text'.")
            items.append(("note", m2[2], style, points(m2[1], n)[0], n))
        elif key == "bars":
            bars = [b.strip().rsplit(None, 1) for b in rest.split(",")]
            items.append(("bars", label, style, [(b[0], float(b[1])) for b in bars], n))
        else:
            raise DrawError(n, f"unknown line '{key}'. Use line, points, residuals, boundary, vline, hline, note, bars, x, y, alt, caption.")
    alt = alt or caption
    if not alt:
        raise DrawError(first_line, "needs 'caption: ...' (or 'alt: ...'): what the plot shows.")
    if not items:
        raise DrawError(first_line, "the plot is empty.")

    bars = next((it for it in items if it[0] == "bars"), None)
    xs = [p[0] for it in items if isinstance(it[3], list) and it[0] != "bars" for p in it[3]] + [it[3][0] for it in items if it[0] == "note"]
    ys = [p[1] for it in items if isinstance(it[3], list) for p in it[3]] + [it[3][1] for it in items if it[0] == "note"]
    X = (0, len(bars[3])) if bars else ax["x"][1] or ((min(xs), max(xs)) if xs else (-5, 5))
    if not ax["x"][1] and not bars and xs:
        pad = (X[1] - X[0] or 1) * 0.08
        X = (X[0] - pad, X[1] + pad)
    N = 240
    for it in items:
        if it[0] == "line" and callable(it[3]):
            ys += [v for k in range(N + 1) if (v := it[3](X[0] + (X[1] - X[0]) * k / N)) is not None]
    Y = ax["y"][1]
    if not Y:
        lo, hi = (min(ys), max(ys)) if ys else (-5, 5)
        lo = min(lo, 0) if bars else lo
        pad = (hi - lo or 1) * 0.08
        Y = (0 if bars and lo == 0 else lo - pad, hi + pad)
    px = lambda v: (v - X[0]) / (X[1] - X[0]) * W
    py = lambda v: H - (v - Y[0]) / (Y[1] - Y[0]) * H
    svg = Svg()
    svg.rect(6, 6, W, H, "sh")
    svg.rect(0, 0, W, H, "box")
    for it in items:
        if it[0] == "boundary":
            n = 60
            cw, ch = W / n, H / 36
            for a in range(n):
                run = None
                for b in range(37):
                    v = it[3](X[0] + (a + .5) / n * (X[1] - X[0]), Y[1] - (b + .5) / 36 * (Y[1] - Y[0])) if b < 36 else None
                    on = v is not None and v > 0
                    if on and run is None:
                        run = b
                    if not on and run is not None:
                        svg.raw(f'<rect class="zone" x="{a * cw:.1f}" y="{run * ch:.1f}" width="{cw + .3:.1f}" height="{(b - run) * ch:.1f}"/>')
                        run = None
    ty = ticks(*Y, 5 if small else 6)
    for v in ty:
        svg.raw(f'<path class="grid" d="M0 {py(v):.1f}H{W}"/>')
        svg.text(-9, py(v) + 4, num(v), "t t2", "end", 12)
    if bars:
        for k, (name, _) in enumerate(bars[3]):
            svg.text(px(k + .5), H + 20, name, "t t2", fs=12)
    else:
        for v in ticks(*X, 4 if small else 6):
            svg.raw(f'<path class="grid" d="M{px(v):.1f} 0V{H}"/>')
            svg.text(px(v), H + 20, num(v), "t t2", fs=12)
        for v, d in ((0, f"M0 {py(0):.1f}H{W}") if Y[0] < 0 < Y[1] else (0, ""), (0, f"M{px(0):.1f} 0V{H}") if X[0] < 0 < X[1] else (0, "")):
            if d:
                svg.raw(f'<path class="axis" d="{d}"/>')
    svg.text(W / 2, H + 42, ax["x"][0], "t")
    left = max(tw(num(v), 12) for v in ty) + 28
    if small:  # above the axis: a turned label is hard to read on a phone
        svg.text(-left + 26, -14, ax["y"][0], "t", "start")
    else:
        svg.raw(f'<text class="t" font-size="14" transform="translate({-left:.1f} {H / 2}) rotate(-90)" text-anchor="middle">{ax["y"][0].replace("&", "&amp;").replace("<", "&lt;")}</text>')
        svg.grow((-left - 14, 0))
    legend, color, data = [], 0, [p for it in items if it[0] == "points" for p in it[3]]
    svg.raw(f'<svg x="0" y="0" width="{W}" height="{H}" viewBox="0 0 {W} {H}">')
    order = {"boundary": 0, "residuals": 1, "line": 2, "vline": 2, "hline": 2, "bars": 2, "points": 3}
    for what, label, style, v, n in sorted(items, key=lambda it: order.get(it[0], 2)):  # what a reader must find lies on top
        if what == "line":
            color += 1
            c = f"s{(color - 1) % 4 + 1}" + (" dash" if style == "dashed" else "")
            runs, cur = [], []
            for k in range(N + 1) if callable(v) else ():
                x = X[0] + (X[1] - X[0]) * k / N
                y = v(x)
                if y is None or not (Y[0] - 5 * (Y[1] - Y[0]) < y < Y[1] + 5 * (Y[1] - Y[0])):
                    runs.append(cur)
                    cur = []
                else:
                    cur.append((px(x), py(y)))
            runs.append(cur if callable(v) else [(px(a), py(b)) for a, b in v])
            for r in runs:
                if len(r) > 1:
                    svg.raw(f'<path class="curve {c}" d="M{" L".join(f"{a:.1f} {b:.1f}" for a, b in r)}"/>')
            if label:
                legend.append(("line", c, label))
        elif what == "residuals":
            for a, b in data:
                y = v(a)
                if y is not None:
                    svg.raw(f'<path class="resid" d="M{px(a):.1f} {py(b):.1f}V{py(y):.1f}"/>')
            legend.append(("resid", "", label or "error"))
        elif what == "points":
            sq = style == "square"
            for a, b in v:
                svg.raw(f'<rect class="dot d2" x="{px(a) - 6:.1f}" y="{py(b) - 6:.1f}" width="12" height="12"/>' if sq else f'<circle class="dot" cx="{px(a):.1f}" cy="{py(b):.1f}" r="6"/>')
            if label:
                legend.append(("sq" if sq else "dot", "", label))
        elif what == "bars":
            for k, (_, b) in enumerate(v):
                y0, y1 = sorted((py(0), py(b)))
                svg.raw(f'<rect class="box hot" x="{px(k + .18):.1f}" y="{y0:.1f}" width="{px(.64) - px(0):.1f}" height="{y1 - y0:.1f}"/>')
        elif what in ("vline", "hline"):
            d = f"M{px(v):.1f} 0V{H}" if what == "vline" else f"M0 {py(v):.1f}H{W}"
            svg.raw(f'<path class="rule" d="{d}"/>')
    svg.raw("</svg>")
    svg.raw(f'<path class="axis" d="M0 0H{W}V{H}H0Z"/>')
    for name, a, b in named:
        x, y = px(a), py(b)
        line = next((it[3](a) for it in items if it[0] == "line" and callable(it[3])), None)
        under = y < 22 or line is not None and b < line  # on the side of the point that is away from the line
        svg.text(x + 14 if under or x < 24 else x - 13, y + 19 if under else y - 9, name, "t", fs=13)
    for what, label, style, v, n in items:
        if what in ("vline", "hline") and label:
            x, y = (px(v), 18) if what == "vline" else (W - tw(label, 12.5) / 2 - 10, py(v) - 6)
            x = min(max(x + (tw(label, 12.5) / 2 + 8 if what == "vline" else 0), tw(label, 12.5) / 2 + 4), W - tw(label, 12.5) / 2 - 4)
            svg.rect(x - tw(label, 12.5) / 2 - 3, y - 12, tw(label, 12.5) + 6, 17, "paper")
            svg.text(x, y, label, "t tl", fs=12.5)
        if what == "note":
            x, y = px(v[0]), py(v[1])
            w = tw(label, 12.5)
            tx = min(max(x + w / 2 + 12, w / 2 + 6), W - w / 2 - 6)
            yy = y - 16 if y > 40 else y + 26
            if small:  # not on top of a point
                free = lambda c: not any(abs(px(a) - c) < w / 2 + 8 and abs(py(b) - yy + 4) < 15 for a, b in data)
                tx = next((c for c in (tx, x - w / 2 - 12, x) if w / 2 + 6 <= c <= W - w / 2 - 6 and free(c)), tx)
            svg.raw(f'<circle class="dot hotdot" cx="{x:.1f}" cy="{y:.1f}" r="6"/>')
            svg.rect(tx - w / 2 - 4, yy - 12, w + 8, 17, "paper")
            svg.text(tx, yy, label, "t tl", fs=12.5)
    x = 4
    y = H + 68
    for mark, c, label in legend:
        w = tw(label, 13) + 46
        if x + w > W and x > 4:
            x, y = 4, y + 24
        cy = y - 4
        svg.raw({"line": f'<path class="curve {c}" d="M{x} {cy}h24"/>', "resid": f'<path class="resid" d="M{x + 12} {cy - 9}v18"/>',
                 "sq": f'<rect class="dot d2" x="{x + 6}" y="{cy - 6}" width="12" height="12"/>',
                 "dot": f'<circle class="dot" cx="{x + 12}" cy="{cy}" r="6"/>'}[mark])
        svg.text(x + 32, y, label, "t t2", "start", 13)
        x += w + 10
    crowded = bars and max(tw(n, 12) for n, _ in bars[3]) > 330 / len(bars[3]) - 4
    return {"svg": svg.done(alt), "alt": alt, "caption": caption, "canvas": svg, "slim": "" if small or crowded else render(body, first_line, 330, 236)["svg"]}
