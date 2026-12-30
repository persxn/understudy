"""Text to SVG diagrams. Say what is in the figure; the layout, sizes and colours are worked out.

  ```diagram flow
  caption: The path of a program       (also read aloud to blind readers; add 'alt: ...' to say more)
  Read -> Parse -> Run                 names are boxes; a chain is one line

flow, network       a -> b : label    -- no arrow   ..> dashed   => thick   <-> both ways   a -> a loop
  x: Long label | second line         a short name for a box used more than once
  Is x < 3?                           a name that ends in ? is a decision
  u: User || id | name                a record: title, then fields (class, table, struct)
  r1 = router: R1 | 10.0.0.1          a device: router switch host server cloud firewall phone ap database
  dir: down | right    mark: a, b     highlight     group Office: a, b     colour teal: a, b
architecture        the same lines, and you say where the boxes stand, like a table; '.' is an empty place:
  row: user, web, db                  colours (blue pink orange violet teal) only tell things apart
  row: ., queue, worker               a group may lie inside a group, but never hold a box that is not its own
state               New -> Ready : admitted        the first arrow you write out of a state is the main way on
  start: New    end: Done, Failed     wait: Ready     Ready -> Ready : tick [n < 5]     rows, if you want them, as above
tree                indent by two spaces for each level; '(yes) text' labels the branch
layers              top first:         Transport : TCP, UDP          '*' in front highlights
sequence            actors: A, B       A -> B: SYN    A -x B: lost    A ..> B: reply    note A: text
array               row name: 5 | 2 | 9      index: 0      mark row name 1: pivot
grid                cols: a | b      row name: 1 | 0      mark: 0,1
memory              0x10 : value : name
bits                width: 32    Version:4 | Length:4 | *Flags:8
timeline            1981 : what happened
"""
import difflib
import heapq
import itertools
import re
from html import escape

FS, CH, LH = 14, 8.43, 19  # JetBrains Mono: every glyph is 0.6 em wide, so text always fits
MAX_WIDTH = 900
KINDS = {}
PLACED = ("architecture", "state")  # boxes stand in rows and columns
TURNS = ("flow", "tree", "network", *PLACED)  # can run across or down


class DrawError(Exception):
    def __init__(self, line, msg):
        super().__init__(msg)
        self.line = line


def kind(name):
    def add(fn):
        KINDS[name] = fn
        return fn
    return add


GAP = [38]  # room between two layers of boxes; films need more, for the things that travel
SLIM = [False]  # drawing for a phone: narrow cells, long rows of bits cut in two
SLIM_WIDTH = 430  # on a screen of 390 px this is still nine tenths of full size
STAIRS = [False]  # drawing a tree for a phone as stairs
SQUEEZE = [0]  # characters taken off every line when a figure came out too wide


def wrap(text, width=24):
    width = max(width - SQUEEZE[0], 8)
    out = []
    for part in str(text).split("|"):
        line = ""
        for w in part.split():
            if line and len(line) + 1 + len(w) > width:
                out.append(line)
                line = w
            else:
                line = f"{line} {w}".strip()
        out.append(line)
    return out or [""]


def tw(s, fs=FS):
    return len(s) * CH * fs / FS


class Svg:
    def __init__(self):
        self.parts, self.boxes, self.texts, self.lines = [], [], [], []
        self.x0 = self.y0 = 1e9
        self.x1 = self.y1 = -1e9

    def grow(self, *pts):
        for x, y in pts:
            self.x0, self.x1 = min(self.x0, x), max(self.x1, x)
            self.y0, self.y1 = min(self.y0, y), max(self.y1, y)

    def raw(self, s):
        self.parts.append(s)

    def rect(self, x, y, w, h, cls="box", shadow=False, tag=None):
        if shadow:
            self.raw(f'<rect class="sh" x="{x + 5:.1f}" y="{y + 5:.1f}" width="{w:.1f}" height="{h:.1f}"/>')
            self.grow((x + w + 5, y + h + 5))
        self.raw(f'<rect class="{cls}" x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}"/>')
        self.grow((x, y), (x + w, y + h))
        if tag:
            self.boxes.append((tag, x, y, w, h))

    def poly(self, pts, cls):
        self.raw(f'<polygon class="{cls}" points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}"/>')
        self.grow(*pts)

    def text(self, x, y, s, cls="t", anchor="middle", fs=FS):
        w = tw(s, fs)
        left = x - w / 2 if anchor == "middle" else x if anchor == "start" else x - w
        size = f' font-size="{fs}"'
        self.raw(f'<text class="{cls}" x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}"{size}>{escape(s)}</text>')
        self.texts.append((s, left, y - fs * 0.8, w, fs))
        self.grow((left, y - fs), (left + w, y + fs * 0.3))

    def label(self, cx, cy, lines, cls="t", fs=FS, bold=1):
        lh = LH * fs / FS
        y = cy - (len(lines) - 1) * lh / 2 + fs * 0.35
        for i, s in enumerate(lines):
            self.text(cx, y + i * lh, s, cls if i < bold or cls != "t" else "t t2", fs=fs)

    def path(self, pts, cls="edge", arrow=True, tag=None):
        self.raw(f'<path class="{cls}" d="M{" L".join(f"{x:.1f} {y:.1f}" for x, y in pts)}"/>')
        self.grow(*pts)
        self.lines.append((tag, pts))
        if arrow:
            (xa, ya), (xb, yb) = pts[-2], pts[-1]
            d = max(((xb - xa) ** 2 + (yb - ya) ** 2) ** 0.5, 0.01)
            ux, uy = (xb - xa) / d, (yb - ya) / d
            self.poly([(xb, yb), (xb - 11 * ux - 6 * uy, yb - 11 * uy + 6 * ux), (xb - 11 * ux + 6 * uy, yb - 11 * uy - 6 * ux)], "head")

    def done(self, alt, pad=8):
        x, y = self.x0 - pad, self.y0 - pad
        w, h = self.x1 - self.x0 + 2 * pad, self.y1 - self.y0 + 2 * pad
        self.size = (w, h)
        return (f'<svg class="fig" role="img" aria-label="{escape(alt, quote=True)}" viewBox="{x:.0f} {y:.0f} {w:.0f} {h:.0f}" '
                f'width="{w:.0f}" height="{h:.0f}" xmlns="http://www.w3.org/2000/svg">{"".join(self.parts)}</svg>')


# ---------------------------------------------------------------- boxes and arrows

DEVICES = {"router", "switch", "host", "server", "cloud", "firewall", "phone", "ap", "database"}
TONES = {"blue": "blu", "pink": "pnk", "orange": "org", "violet": "vio", "teal": "tea"}


def device(svg, kind_, cx, cy, cls):
    """A 56 x 40 icon centred on cx, cy."""
    r = svg.raw
    if kind_ == "router":
        svg.raw(f'<ellipse class="sh" cx="{cx + 4}" cy="{cy + 4}" rx="28" ry="20"/><ellipse class="{cls}" cx="{cx}" cy="{cy}" rx="28" ry="20"/>')
        r(f'<path class="ink" d="M{cx - 15} {cy}h30M{cx} {cy - 11}v22M{cx - 15} {cy}l5-4m-5 4l5 4M{cx + 15} {cy}l-5-4m5 4l-5 4M{cx} {cy - 11}l-4 5m4-5l4 5M{cx} {cy + 11}l-4-5m4 5l4-5"/>')
    elif kind_ == "switch":
        svg.rect(cx - 30, cy - 14, 60, 28, cls, True)
        r(f'<path class="ink" d="M{cx - 20} {cy - 5}h34l-5-4M{cx + 20} {cy + 5}h-34l5 4"/>')
    elif kind_ in ("host", "phone"):
        w, h = (44, 28) if kind_ == "host" else (22, 38)
        svg.rect(cx - w / 2, cy - 19, w, h, cls, True)
        r(f'<path class="ink" d="M{cx - 14} {cy + 18}h28M{cx} {cy + 9}v9"/>' if kind_ == "host" else f'<path class="ink" d="M{cx - 4} {cy + 13}h8"/>')
    elif kind_ == "server":
        for i in range(3):
            svg.rect(cx - 22, cy - 20 + i * 13, 44, 13, cls, i == 2)
            r(f'<path class="ink" d="M{cx - 15} {cy - 13.5 + i * 13}h12M{cx + 12} {cy - 13.5 + i * 13}h3"/>')
    elif kind_ == "cloud":
        r(f'<path class="{cls}" d="M{cx - 20} {cy + 16}a11 11 0 0 1-2-21a14 14 0 0 1 25-7a12 12 0 0 1 18 11a9 9 0 0 1-2 17z"/>')
    elif kind_ == "firewall":
        svg.rect(cx - 26, cy - 18, 52, 36, cls, True)
        r(f'<path class="ink" d="M{cx - 26} {cy - 6}h52M{cx - 26} {cy + 6}h52M{cx - 8} {cy - 18}v12M{cx + 10} {cy - 18}v12M{cx} {cy - 6}v12M{cx - 8} {cy + 6}v12M{cx + 10} {cy + 6}v12"/>')
    elif kind_ == "ap":
        svg.rect(cx - 22, cy + 2, 44, 16, cls, True)
        r(f'<path class="ink" d="M{cx - 12} {cy - 4}a16 16 0 0 1 24 0M{cx - 19} {cy - 11}a26 26 0 0 1 38 0"/>')
    elif kind_ == "database":
        r(f'<path class="{cls}" d="M{cx - 20} {cy - 12}v24a20 7 0 0 0 40 0v-24a20 7 0 0 0-40 0a20 7 0 0 0 40 0"/>')
    svg.grow((cx - 32, cy - 22), (cx + 34, cy + 24))


ARROW = re.compile(r"\s+(->|--|\.\.>|=>|<->)\s+")
BOX = re.compile(r"^(\w+)\s*(\?)?\s*(?:=\s*(\w+))?\s*:\s*(.+)$")


def read_graph(lines, which, places=()):
    """places: names that stand in a row and may have no arrow."""
    nodes, edges, marks, groups, direction = {}, [], set(), [], "right" if which in ("network", *PLACED) else "down"
    declared, tones = set(), []

    def box(name, label, ask=False, dev=None):
        title, bar, fields = label.partition("||")
        head = wrap(title.strip())
        nodes[name] = {"id": name, "lines": head + ([w for f in fields.split("|") for w in wrap(f)] if bar else []), "head": len(head) if bar else 0,
                       "bold": len(wrap(title.partition("|")[0].strip())), "ask": ask or (label.rstrip().endswith("?") and not dev and not bar), "device": dev}

    chains = []
    for n, line in lines:
        m = re.match(r"^dir\s*:\s*(\w+)$", line)
        if m:
            if m[1] not in ("down", "right"):
                raise DrawError(n, f"dir is 'down' or 'right', not '{m[1]}'.")
            direction = m[1]
            continue
        m = re.match(r"^mark\s*:\s*(.+)$", line)
        if m:
            marks |= {x.strip() for x in m[1].split(",")}
            continue
        m = re.match(r"^colou?r\s+(\w+)\s*:\s*(.+)$", line)
        if m:
            if m[1] not in TONES:
                raise DrawError(n, f"colour is one of {', '.join(TONES)}, not '{m[1]}'. Yellow is 'mark:'; green and red mean right and wrong.")
            tones.append((n, m[1], [x.strip() for x in m[2].split(",")]))
            continue
        m = re.match(r"^group\s+(.+?)\s*:\s*(.+)$", line)
        if m:
            groups.append((n, m[1], [x.strip() for x in m[2].split(",")]))
            continue
        arrow, m = ARROW.search(line), BOX.match(line)
        if m and not (arrow and arrow.start() < line.index(":")):
            if m[3] and m[3] not in DEVICES:
                raise DrawError(n, f"no device '{m[3]}'. Use one of: {', '.join(sorted(DEVICES))}.")
            box(m[1], m[4], bool(m[2]), m[3])
            declared.add(m[1])
        elif arrow:
            parts = ARROW.split(line)
            last, colon, label = parts[-1].partition(":")
            chains.append((n, [p.strip() for p in parts[:-1:2]] + [last.strip()], parts[1::2], label.strip()))
        else:
            raise DrawError(n, f"cannot read '{line}'. Write 'A -> B', 'A -> B : label' or 'id: Label'.")
    for n, names, arrows, label in [(n, [x], [], "") for n, x in places] + chains:
        for x in names:
            if x not in nodes:
                if declared and re.match(r"^\w{1,12}$", x) and x == x.lower():  # looks like a misspelt short name, not a label
                    near = difflib.get_close_matches(x, declared, 1)
                    raise DrawError(n, f"'{x}' has no box. " + (f"Did you mean '{near[0]}'?" if near else f"Add a line '{x}: Label'."))
                box(x, x)
        for j, style in enumerate(arrows):
            a, b, text = names[j], names[j + 1], label if j == len(arrows) - 1 else ""
            if a == b:
                nodes[a]["loop"] = wrap(text, 14) if text else [""]
            else:
                edges.append([n, a, b, style, text])
    for n, names, _, _ in chains:
        for x in names:  # 'at 1: 1 -> at 3: 3' reads the last colon as an arrow's label, so one box became two
            short = x.partition(":")[0].strip()
            if short != x and short in nodes:
                raise DrawError(n, f"'{x}' and '{short}' became two boxes, because what follows the last ':' of a line is the label of the arrow. Leave the colon out of the names of boxes, or give them short names: 'a: {x.replace(':', '')}'.")
    for n, _, members in groups:
        for x in members:
            if x not in nodes:
                raise DrawError(n, f"group member '{x}' has no box.")
    for n, tone, members in tones:
        for x in members:
            if x not in nodes:
                raise DrawError(n, f"colour: '{x}' has no box.")
            nodes[x]["tone"] = TONES[tone]
    for x in marks - set(nodes):
        raise DrawError(lines[0][0], f"mark: '{x}' has no box.")
    if not nodes:
        raise DrawError(lines[0][0] if lines else 0, "the diagram is empty.")
    return nodes, edges, marks, groups, direction


def indented_tree(raw):
    """'text' lines, two spaces deeper for each level -> boxes and lines."""
    out, stack = [], []
    for k, (n, line) in enumerate(raw):
        text = line.strip()
        depth = len(line) - len(line.lstrip())
        m = re.match(r"^\((.+?)\)\s*(.+)$", text)
        label, text = (m[1], m[2]) if m else ("", text)
        hot = len(text) > 1 and text[0] == "*"
        out.append((n, f"t{k}: {text[1:].strip() if hot else text}"))
        if hot:
            out.append((n, f"mark: t{k}"))
        while stack and stack[-1][0] >= depth:
            stack.pop()
        if stack:
            out.append((n, f"t{stack[-1][1]} -- t{k}" + (f" : {label}" if label else "")))
        elif k:
            raise DrawError(n, "a tree has one root. Indent this line under its parent.")
        stack.append((depth, k))
    return out


def layered(nodes, edges, across, along, group_of, face=None, gap_=None):
    """Sugiyama layout. Sizes and positions are in (across, along); 'along' runs with the arrows."""
    gap_ = gap_ or GAP[0]
    order_in = list(nodes)
    out = {n: [] for n in nodes}
    for e in edges:
        out[e["a"]].append(e)
    state, stack_order = {}, []

    def visit(n):  # find edges that close a cycle, and lay them out reversed
        state[n] = 1
        for e in out[n]:
            if state.get(e["b"]) == 1:
                e["back"] = True
            elif e["b"] not in state:
                visit(e["b"])
        state[n] = 2
        stack_order.append(n)

    for n in order_in:
        if n not in state:
            visit(n)
    links = [(e["b"], e["a"], e) if e.get("back") else (e["a"], e["b"], e) for e in edges]
    rank = {n: 0 for n in nodes}
    for _ in nodes:
        for a, b, e in links:
            gap = 2 if e["label"] else 1
            rank[b] = max(rank[b], rank[a] + gap)
    # sources sit just above their first neighbour rather than at the top
    for n in order_in:
        if not any(b == n for _, b, _ in links):
            nxt = [rank[b] - (2 if e["label"] else 1) for a, b, e in links if a == n]
            if nxt:
                rank[n] = min(nxt)
    size = {n: (across(n), along(n)) for n in nodes}
    chains = []
    for i, (a, b, e) in enumerate(links):
        chain, mid = [a], (rank[a] + rank[b]) // 2
        for r in range(rank[a] + 1, rank[b]):
            d = f"~{i}.{r}"
            is_label = e["label"] and r == max(rank[a] + 1, min(mid, rank[b] - 1))
            rank[d] = r
            size[d] = e["label_size"] if is_label else (6, 0)
            if is_label:
                e["label_node"] = d
            chain.append(d)
        chain.append(b)
        chains.append((chain, e))
    base = min(rank.values())
    layers = [[] for _ in range(max(rank.values()) - base + 1)]
    for n in rank:
        layers[rank[n] - base].append(n)
    up, down = {n: [] for n in rank}, {n: [] for n in rank}
    for chain, _ in chains:
        for a, b in zip(chain, chain[1:]):
            down[a].append(b)
            up[b].append(a)

    def crossings():
        total = 0
        for r in range(len(layers) - 1):
            pos = {n: i for i, n in enumerate(layers[r + 1])}
            es = [(i, pos[m]) for i, n in enumerate(layers[r]) for m in down[n]]
            total += sum(1 for i, x in enumerate(es) for y in es[i + 1:] if (x[0] - y[0]) * (x[1] - y[1]) < 0)
        return total

    def group_key(n):
        return group_of.get(n, "")

    best = [l[:] for l in layers]
    best_c = crossings()
    for sweep in range(12):
        seq = range(1, len(layers)) if sweep % 2 == 0 else range(len(layers) - 2, -1, -1)
        near = up if sweep % 2 == 0 else down
        for r in seq:
            pos = {n: i for i, n in enumerate(layers[r - 1 if sweep % 2 == 0 else r + 1])}
            old = {n: i for i, n in enumerate(layers[r])}
            bary = {n: (sum(pos[m] for m in near[n]) / len(near[n]) if near[n] else old[n]) for n in layers[r]}
            g = {}
            for n in layers[r]:
                g.setdefault(group_key(n) or n, []).append(bary[n])
            layers[r].sort(key=lambda n: (sum(g[group_key(n) or n]) / len(g[group_key(n) or n]), bary[n], old[n]))
        c = crossings()
        if c < best_c:
            best, best_c = [l[:] for l in layers], c
    layers = best

    def sep(a, b):
        s = 30 if a[0] != "~" and b[0] != "~" else 22
        return s + (28 if group_key(a) != group_key(b) and (group_key(a) or group_key(b)) else 0)

    x = {}
    for l in layers:
        cur = 0
        for i, n in enumerate(l):
            cur += size[n][0] / 2 + (sep(l[i - 1], n) + size[l[i - 1]][0] / 2 if i else 0)
            x[n] = cur
        mid = (x[l[0]] + x[l[-1]]) / 2 if l else 0
        for n in l:
            x[n] -= mid
    for it in range(60):
        for l in layers if it % 2 == 0 else reversed(layers):
            want = {}
            for n in l:
                near = up[n] + down[n] if it > 40 else (up[n] if it % 2 == 0 else down[n]) or up[n] + down[n]
                want[n] = sum(x[m] for m in near) / len(near) if near else x[n]
            lo, hi = {}, {}
            for i, n in enumerate(l):
                lo[n] = want[n] if i == 0 else max(want[n], lo[l[i - 1]] + (size[l[i - 1]][0] + size[n][0]) / 2 + sep(l[i - 1], n))
            for i in range(len(l) - 1, -1, -1):
                n = l[i]
                hi[n] = want[n] if i == len(l) - 1 else min(want[n], hi[l[i + 1]] - (size[l[i + 1]][0] + size[n][0]) / 2 - sep(n, l[i + 1]))
            for n in l:
                x[n] = (lo[n] + hi[n]) / 2

    # what follows one another alone stands in one line, as far as the neighbours allow: no arrow full of small steps
    def free(n):
        l = layers[rank[n] - base]
        i = l.index(n)
        return (x[l[i - 1]] + (size[l[i - 1]][0] + size[n][0]) / 2 + sep(l[i - 1], n) if i else -1e9,
                x[l[i + 1]] - (size[l[i + 1]][0] + size[n][0]) / 2 - sep(n, l[i + 1]) if i < len(l) - 1 else 1e9)
    alone = {a: down[a][0] for a in rank if len(down[a]) == 1 and len(up[down[a][0]]) == 1}
    for n in [n for l in layers for n in l if n not in alone.values()]:
        while n in alone:
            run, (lo, hi) = [n], free(n)
            while run[-1] in alone:
                a, b = free(alone[run[-1]])
                if max(lo, a) > min(hi, b):
                    break
                run.append(alone[run[-1]])
                lo, hi = max(lo, a), min(hi, b)
            at = min(max(sorted(x[m] for m in run)[len(run) // 2], lo), hi)
            for m in run:
                x[m] = at
            n = run[-1] if len(run) > 1 else alone[n]

    # ports: arrows leave and enter a box at separate points, in the order of where they go
    ports = {}
    for n in nodes:
        for side, near in (("out", down), ("in", up)):
            ends = [(x[(c[1] if side == "out" else c[-2])], i) for i, (c, _) in enumerate(chains) if (c[0] if side == "out" else c[-1]) == n]
            ends.sort()
            k = len(ends)
            span = min((face or across)(n) * 0.6, 34 * (k - 1))  # the box itself, without room kept for a loop
            for j, (_, i) in enumerate(ends):
                ports[(i, side)] = x[n] + (0 if k == 1 else -span / 2 + span * j / (k - 1))
    # a gap between layers holds one horizontal track per crossing arrow
    segs = [[] for _ in range(max(len(layers) - 1, 1))]
    for i, (chain, _) in enumerate(chains):
        for j in range(len(chain) - 1):
            a = ports[(i, "out")] if j == 0 else x[chain[j]]
            b = ports[(i, "in")] if j == len(chain) - 2 else x[chain[j + 1]]
            end, side = (chain[0], "out") if j == 0 else (chain[-1], "in")
            near_ = [ports[(k, side)] for k, (c, _) in enumerate(chains) if k != i and (c[0] if side == "out" else c[-1]) == end]
            to = b if j == 0 else a
            if len(chain) > 2 and j in (0, len(chain) - 2) and abs(a - b) < 16 and abs(to - x[end]) < (face or across)(end) / 2 - 12 and all(abs(to - o) > 13 and (to < o) == ((a if j == 0 else b) < o) for o in near_) or abs(a - b) < 5:  # nearly straight: make it straight
                if j == 0:
                    a = ports[(i, "out")] = b
                elif j == len(chain) - 2:
                    b = ports[(i, "in")] = a
            segs[rank[chain[j]] - base].append({"i": i, "j": j, "a": a, "b": b})
    tops, y, heights = [], 0, [max((size[n][1] for n in l), default=0) for l in layers]
    for r, l in enumerate(layers):
        tops.append(y)
        y += heights[r]
        if r < len(segs):
            bends = sorted((s for s in segs[r] if abs(s["a"] - s["b"]) > .05), key=lambda s: (s["a"] < s["b"], -s["a"] if s["a"] < s["b"] else s["a"]))
            tracks = []
            for s in bends:
                lo_, hi_ = sorted((s["a"], s["b"]))
                for t, used in enumerate(tracks):
                    if all(hi_ + 8 < u or lo_ - 8 > v for u, v in used):
                        break
                else:
                    t = len(tracks)
                    tracks.append([])
                tracks[t].append((lo_, hi_))
                s["t"] = t
            for s in segs[r]:
                s["y"] = y + gap_ / 2 - 3 + 12 * s.get("t", 0)
            y += gap_ + 12 * max(len(tracks) - 1, 0)
    pos = {n: (x[n], tops[rank[n] - base] + heights[rank[n] - base] / 2) for n in rank}
    routes = []
    for i, (chain, e) in enumerate(chains):
        pts = [(ports[(i, "out")], pos[chain[0]][1] + size[chain[0]][1] / 2)]
        for r in range(len(segs)):
            for s in segs[r]:
                if s["i"] == i:
                    if abs(s["a"] - s["b"]) > .05:
                        pts += [(s["a"], s["y"]), (s["b"], s["y"])]
        pts.append((ports[(i, "in")], pos[chain[-1]][1] - size[chain[-1]][1] / 2))
        clean = [pts[0]]
        for p in pts[1:]:
            if abs(p[0] - clean[-1][0]) > .05 or abs(p[1] - clean[-1][1]) > .05:
                clean.append(p)
        routes.append((e, clean[::-1] if e.get("back") else clean))
    return pos, size, routes


def measure(n):
    w, h = max(tw(s) for s in n["lines"]) + 26, len(n["lines"]) * LH + 18
    if n["device"]:
        w, h = max(max(tw(s, 13) for s in n["lines"]) + 6, 72), 50 + len(n["lines"]) * 18
    elif n["ask"]:
        w += 26
    if n["head"]:
        h += 8
    return max(w, 44), h


def shape(svg, n, x, y, w, h, hot):
    """One box, device, question or record."""
    cx, cy = x + w / 2, y + h / 2
    cls = "box hot" if hot else "box ask" if n["ask"] else "box"
    svg.boxes.append((n["id"], x, y, w, h))
    tone = f' style="--card:var(--{n["tone"]})"' if n.get("tone") else ""
    svg.raw(f'<g class="node" data-id="{escape(n["id"], quote=True)}"{tone}>')
    under = [n["state"]] if "state" in n else []
    if n["device"]:
        device(svg, n["device"], round(cx), round(y + 23), cls)
        for i, s in enumerate(n["lines"] + under):
            svg.text(cx, y + 62 + i * 17, s, "t" if i < n["bold"] else "t t2", fs=13)
    elif n["ask"]:
        k = 13
        pts = [(x + k, y), (x + w - k, y), (x + w, cy), (x + w - k, y + h), (x + k, y + h), (x, cy)]
        svg.poly([(a + 5, b + 5) for a, b in pts], "sh")
        svg.poly(pts, cls)
        svg.label(cx, cy, n["lines"] + under, bold=n["bold"])
    else:
        svg.rect(x, y, w, h, cls, True)
        if n["head"]:
            cut = y + 9 + n["head"] * LH + 3
            svg.raw(f'<path class="ink" d="M{x:.1f} {cut:.1f}h{w:.1f}"/>')
            svg.label(cx, y + 9 + n["head"] * LH / 2, n["lines"][: n["head"]], bold=n["bold"])
            for q, s in enumerate(n["lines"][n["head"]:] + under):
                svg.text(x + 13, cut + 17 + q * LH, s, "t t2", "start")
        else:
            svg.label(cx, cy, n["lines"] + under, bold=n["bold"])
    svg.raw("</g>")


def link(svg, e, pts, hot=False):
    cls = "edge" + {"..>": " dash", "=>": " thick"}.get(e["style"], "") + (" on" if hot else "")
    svg.raw(f'<g class="link" data-a="{escape(e["a"], quote=True)}" data-b="{escape(e["b"], quote=True)}">')
    svg.path(pts, cls, arrow=e["style"] != "--", tag=(e["a"], e["b"]))
    if e["style"] == "<->":
        svg.path(pts[::-1], cls, tag=(e["b"], e["a"]))
    svg.raw("</g>")


def words(svg, cx, cy, lines):
    """The words on an arrow."""
    w = max(tw(s, 12.5) for s in lines) + 8
    svg.rect(cx - w / 2, cy - len(lines) * 8.5 - 1, w, len(lines) * 17 + 2, "paper")
    svg.label(cx, cy, lines, "t tl", 12.5)


def title(svg, x, y, name):
    """The name of a group, on its border."""
    svg.rect(x, y - 9, tw(name, 12.5) + 8, 18, "paper")
    svg.text(x + 4, y + 4.5, name, "t", "start", 12.5)


def parts(nodes, edges, groups):
    """The nodes that hang together, part by part, in the order written."""
    of = {n: {n} for n in nodes}
    for ns in [(e["a"], e["b"]) for e in edges] + [m for *_, m in groups]:
        whole = set().union(*(of[n] for n in ns))
        of.update(dict.fromkeys(whole, whole))
    seen = set()
    for n in nodes:
        if n not in seen:
            seen |= of[n]
            yield [m for m in nodes if m in of[n]]


def stairs(svg, nodes, edges, marks, hot_edges):
    """A tree for a narrow page: every box below its parent, one step to the right, the word of its arrow above it."""
    into, y = {}, 0
    for e in edges:
        into.setdefault(e["b"], []).append(e)
    if any(len(v) > 1 for v in into.values()) or any(n.get("loop") for n in nodes.values()) or len(into) == len(nodes):
        raise DrawError(0, "only a tree can be drawn as stairs.")
    at = {}

    def put(n, x):
        nonlocal y
        e = into.get(n, [None])[0]
        if e and e["label"]:
            for s in e["label"]:
                svg.text(x + 2, y + 10, s, "t tl", "start", 12.5)
                y += 17
        w, h = nodes[n]["w"], nodes[n]["h"]
        at[n] = x, y
        shape(svg, nodes[n], x, y, w, h, n in marks)
        if e:
            px, py = at[e["a"]]
            link(svg, e, [(px + 16, py + nodes[e["a"]]["h"]), (px + 16, y + h / 2), (x, y + h / 2)], (e["a"], n) in hot_edges)
        y += h + 14
        for e in edges:
            if e["a"] == n:
                put(e["b"], x + 34)
    for n in nodes:
        if n not in into:
            put(n, 0)
    if len(at) < len(nodes):
        raise DrawError(0, "only a tree can be drawn as stairs.")


def levels(groups):
    """1 for a group with none inside it, 2 for one round such a group."""
    inside = {a: [b for _, b, n in groups if a != b and set(n) < set(m)] for _, a, m in groups}
    level = {}
    for _, name, members in sorted(groups, key=lambda g: len(set(g[2]))):
        level[name] = 1 + max((level[b] for b in inside[name]), default=0)
    return level


@kind("flow")
@kind("tree")
@kind("network")
def graph(svg, lines, which="flow", state=None, room=None, extra_marks=(), hot_edges=()):
    """state: text under a box in this frame; room: the widest such text over all frames."""
    nodes, raw, marks, groups, direction = read_graph(lines, which)
    marks |= set(extra_marks)
    for i in set(extra_marks) | set(state or {}):
        if i not in nodes:
            raise DrawError(lines[0][0], f"a frame names '{i}', which has no box.")
    right = direction == "right"
    for n in nodes.values():
        n["w"], n["h"] = measure(n)
        if n.get("loop"):  # room for the loop on both sides, so the box stays centred
            n["side"] = max(tw(s, 12.5) for s in n["loop"]) + 40
        if room and n["id"] in room:
            n["w"], n["h"] = max(n["w"], tw("0" * room[n["id"]]) + 26), n["h"] + LH
            n["state"] = str((state or {}).get(n["id"], ""))
    edges = []
    for line, a, b, style, label in raw:
        ls = wrap(label, 20) if label else []
        lw, lh = (max(tw(s, 12.5) for s in ls) + 10, len(ls) * 17 + 4) if ls else (0, 0)
        edges.append({"a": a, "b": b, "style": style, "label": ls, "label_size": (lh, lw) if right else (lw, lh)})
    if STAIRS[0]:
        if groups:
            raise DrawError(groups[0][0], "stairs have no groups.")
        return stairs(svg, nodes, edges, marks, hot_edges)
    group_of = {m: name for _, name, members in groups for m in members}
    level = levels(groups)
    more = 24 * (max(level.values(), default=1) - 1)
    wide = lambda n: nodes[n]["w"] + (0 if right else 2 * nodes[n].get("side", 0))
    tall = lambda n: nodes[n]["h"] + (2 * (24 + 17 * len(nodes[n]["loop"])) if right and nodes[n].get("loop") else 0)
    side = (tall, lambda n: nodes[n]["w"]) if right else (wide, tall)
    pos, routes, limit = {}, [], 1e9 if right else SLIM_WIDTH if SLIM[0] else MAX_WIDTH - 40
    at = low = deep = 0
    for part in parts(nodes, edges, groups):
        own, _, ways = layered({n: nodes[n] for n in part}, [e for e in edges if e["a"] in part], *side, group_of, lambda n: nodes[n]["h" if right else "w"], GAP[0] + more)
        pts = [(a + s * side[0](n) / 2, b + side[1](n) / 2) for n in part for a, b in [own[n]] for s in (-1, 1)] + [p for _, way in ways for p in way]
        pts += [(own[e["label_node"]][0] + s * e["label_size"][0] / 2, 0) for e, _ in ways if e["label"] for s in (-1, 1)]
        lo, hi, depth = min(p[0] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts)
        if at and at + hi - lo > limit:
            at, low, deep = 0, low + deep + GAP[0], 0
        pos |= {n: (a - lo + at, b + low) for n, (a, b) in own.items()}
        routes += [(e, [(a - lo + at, b + low) for a, b in way]) for e, way in ways]
        at, deep = at + hi - lo + (58 if group_of else 30), max(deep, depth)
    flip = (lambda p: (p[1], p[0])) if right else (lambda p: p)
    lines = [(p, q) for _, way in routes for p, q in zip([flip(p) for p in way], [flip(p) for p in way[1:]])]
    names, frame = [], {}
    for n, name, members in sorted(groups, key=lambda g: level[g[1]]):
        xs = [flip(pos[m]) for m in members]
        out, w = 12 * (level[name] - 1), tw(name, 12.5) + 8
        x0 = min(p[0] - nodes[m]["w"] / 2 for p, m in zip(xs, members)) - 13 - out
        x1 = max([p[0] + nodes[m]["w"] / 2 + 10 + out for p, m in zip(xs, members)] + [x0 + w + 20] + [frame[g][0] + 12 for g in frame if frame[g][1] < set(members)])
        y0 = min(p[1] - nodes[m]["h"] / 2 for p, m in zip(xs, members)) - 13 - out
        y1 = max(p[1] + nodes[m]["h"] / 2 for p, m in zip(xs, members)) + 10 + out
        for o in nodes:
            ox, oy = flip(pos[o])
            if o not in members and x0 < ox < x1 and y0 < oy < y1:
                raise DrawError(n, f"'{o}' would stand inside the border of group '{name}' without belonging to it. Put it into a group of its own, change 'dir:', or use 'diagram architecture' with rows.")
        # the name stands on the border, above or below, where no arrow comes through; a narrow group grows to make room for it
        spots = [(x0 + 10 + 6 * i, y) for more in (0, w) for y in (y0, y1) for i in range(int((x1 + more - x0 - w - 20) / 6) + 1)]
        at = next((s for s in spots if not any(hits(p, q, (s[0], s[1] - 9, w, 18), 4) for p, q in lines)), spots[0])
        x1 = max(x1, at[0] + w + 10)
        frame[name] = x1, set(members)
        names.append((*at, name))
        svg.rect(x0, y0, x1 - x0, y1 - y0, "group")
    for e, pts in routes:
        link(svg, e, [flip(p) for p in pts], (e["a"], e["b"]) in hot_edges or (e["style"] == "--" and (e["b"], e["a"]) in hot_edges))
        if e["label"]:
            words(svg, *flip(pos[e["label_node"]]), e["label"])
    for at in names:
        title(svg, *at)
    for n in nodes.values():
        cx, cy = flip(pos[n["id"]])
        x, y, w, h = cx - n["w"] / 2, cy - n["h"] / 2, n["w"], n["h"]
        if n.get("loop"):
            ls = [s for s in n["loop"] if s]
            if right:
                svg.path([(cx - 14, y), (cx - 14, y - 20), (cx + 14, y - 20), (cx + 14, y)], "edge", tag=(n["id"], n["id"]))
                if ls:
                    svg.label(cx, y - 24 - len(ls) * 8.5, ls, "t tl", 12.5)
            else:
                svg.path([(x + w, cy - 10), (x + w + 24, cy - 10), (x + w + 24, cy + 10), (x + w, cy + 10)], "edge", tag=(n["id"], n["id"]))
                for q, s in enumerate(ls):
                    svg.text(x + w + 31, cy - (len(ls) - 1) * 8.5 + q * 17 + 4, s, "t tl", "start", 12.5)
        shape(svg, n, x, y, w, h, n["id"] in marks)


# ---------------------------------------------------------------- boxes in rows and columns

class Full(Exception):
    """An arrow found no way; e says which."""


class Room:
    """Boxes in the cells of a table, and the lines between them on which arrows may run. An arrow keeps out of boxes,
    names and other arrows; it may cross an arrow, never run along one."""

    def __init__(self, nodes, cells, level, spans, need, extra, names_right=False):
        self.nodes, self.cells = nodes, cells
        R, C = 1 + max(r for r, _ in cells.values()), 1 + max(c for _, c in cells.values())
        own = {n for n in nodes if nodes[n]["device"] or nodes[n]["ask"]}  # these keep their own size; plain boxes of a row or column share one
        w, h = ([max((nodes[n][side] for n, at in cells.items() if at[i] == q), default=0) for q in range(k)] for side, i, k in (("w", 1, C), ("h", 0, R)))
        plain = [max([nodes[n]["h"] for n, at in cells.items() if at[0] == q and n not in own], default=0) for q in range(R)]
        pad = lambda side, i, step: max([step * level[g] for g, s in spans.items() if s[side] == i], default=0)
        self.box, self.rects = {}, []
        tight = SLIM[0]
        side = 12 if tight else 16

        def axis(sizes, a, b, step, along):  # -> where each row or column begins, and the lines between and through them
            at, lines, y = [], [], 0
            for i in range(len(sizes) + 1):
                before, after = pad(b, i - 1, side) if i else 0, pad(a, i, step) if i < len(sizes) else 0
                before, after = before + (12 if before else 15 if tight else 18), after + (14 if after else 15 if tight else 18)
                k = max(2 - tight + extra[along][i], int((need[along].get(i, 0) - before - after) / 12) + 2)
                lines += [y + before + 12 * j for j in range(k)]
                y += before + 12 * (k - 1) + after
                if i < len(sizes):
                    at.append(y)
                    lines += [y + sizes[i] / 2 + 12 * j for j in range(-int((sizes[i] / 2 - 6) / 12), int((sizes[i] / 2 - 6) / 12) + 1)]
                    y += sizes[i]
            return at, lines
        for _ in range(3):  # a name longer than its group makes the last column wider
            left, self.X = axis(w, 1, 3, side, 1)
            for g, (r0, c0, r1, c1) in spans.items():
                w[c1] += max(0, tw(g, 12.5) + 40 - (left[c1] + w[c1] - left[c0] + 2 * side * level[g]))
        top, self.Y = axis(h, 0, 2, 22, 0)
        for n, (r, c) in cells.items():
            bw, bh = (nodes[n]["w"], nodes[n]["h"]) if n in own else (w[c], plain[r])
            self.box[n] = (left[c] + (w[c] - bw) / 2, top[r] + (h[r] - bh) / 2, bw, bh)
        self.frames = {g: (left[c0] - side * level[g], top[r0] - 22 * level[g] + 4, left[c1] + w[c1] + side * level[g], top[r1] + h[r1] + side * level[g]) for g, (r0, c0, r1, c1) in spans.items()}
        self.names = {g: (x1 - tw(g, 12.5) - 16 if names_right else x0 + 8, y0) for g, (x0, y0, x1, _) in self.frames.items()}
        self.shut, self.used, self.routes = set(), {}, []
        for x, y, bw, bh in self.box.values():
            self.bar(x - 6, y - 6, bw + 12, bh + 12)
        for g, (x, y) in self.names.items():
            self.keep(x, y - 9, tw(g, 12.5) + 8, 18)

    def bar(self, x, y, w, h):
        """No arrow may enter this rectangle."""
        X, Y = self.X, self.Y
        ins = lambda L, a, b: [i for i, v in enumerate(L) if a < v < b]
        over = lambda L, a, b: [i for i in range(len(L) - 1) if L[i] < b and L[i + 1] > a]
        self.shut |= {(i, j, 0) for j in ins(Y, y, y + h) for i in over(X, x, x + w)} | {(i, j, 1) for i in ins(X, x, x + w) for j in over(Y, y, y + h)}

    def keep(self, x, y, w, h):
        self.rects.append((x, y, w, h))
        self.bar(x - 2, y - 2, w + 4, h + 4)

    def ports(self, n, pair=False):
        """-> (line across, line down, direction away from the box, point on its edge, cost)"""
        x, y, w, h = self.box[n]
        cx, cy = x + w / 2, y + h / 2
        for d in range(4):
            size, mid, L, M = ((h, cy, self.Y, self.X) if d % 2 == 0 else (w, cx, self.X, self.Y))
            edge = (x + w, y + h, x, y)[d]
            out = [i for i, v in enumerate(M) if (v > edge + 11 if d < 2 else v < edge - 11)]
            if self.nodes[n]["device"] and d % 2 == 0:
                size, mid, edge = 40, y + 23, cx + (34 if d == 0 else -34)
                mid = min(L, key=lambda v: abs(v - mid))
            for q, v in enumerate(L):
                k = round((v - mid) / 12)
                if abs(v - mid - 12 * k) < .1 and abs(v - mid) < size / 2 - 5.9 and out:
                    o = out[0] if d < 2 else out[-1]
                    p = (edge, v) if d % 2 == 0 else (v, edge)
                    end = (M[o], v) if d % 2 == 0 else (v, M[o])
                    if not any(hits(p, end, r) for r in self.rects):
                        yield (*((o, q) if d % 2 == 0 else (q, o)), d, p, 5 * abs(abs(k) - 1) if pair and size > 30 else 5 * abs(k))

    def way(self, a, b, pair):
        """The cheapest free way from box a to box b: short, few corners, few crossings."""
        X, Y = self.X, self.Y
        goal = {}
        for i, j, d, p, cost in self.ports(b, pair):
            goal.setdefault((i, j), []).append(((d + 2) % 4, p, cost))
        bx, by, bw, bh = self.box[b]
        far = lambda i, j: max(bx - X[i], 0, X[i] - bx - bw) + max(by - Y[j], 0, Y[j] - by - bh)
        heap, best, come = [], {}, {}

        def push(cost, i, j, d, prev, p=None):
            if cost < best.get((i, j, d), 1e9):
                best[i, j, d] = cost
                come[i, j, d] = prev, p
                heapq.heappush(heap, (cost + far(i, j), cost, i, j, d))
        for i, j, d, p, cost in self.ports(a, pair):
            push(cost, i, j, d, None, p)
        found = (1e9, None, None)
        while heap:
            f, cost, i, j, d = heapq.heappop(heap)
            if f >= found[0]:
                break
            if cost > best[i, j, d]:
                continue
            here = self.used.get((i, j))

            def leave(e):  # what it costs to go on from here in direction e, or None
                if e == d:
                    return 0 if here is None else 40 if here == 1 - d % 2 else None
                return 30 if here is None and (e - d) % 4 != 2 else None
            for e, p, c in goal.get((i, j), ()):
                turn = leave(e)
                if turn is not None and cost + turn + c < found[0]:
                    found = cost + turn + c, (i, j, d), p
            for e in range(4):
                turn = leave(e)
                u, v = i + (1, 0, -1, 0)[e], j + (0, 1, 0, -1)[e]
                if turn is not None and 0 <= u < len(X) and 0 <= v < len(Y) and (min(i, u), min(j, v), e % 2) not in self.shut:
                    push(cost + turn + abs(X[u] - X[i]) + abs(Y[v] - Y[j]), u, v, e, (i, j, d))
        if not found[1]:
            raise Full
        at, trail = found[1], []
        while at:
            trail.append(at)
            at, first = come[at]
        trail.reverse()
        return self.take(first, [t[:2] for t in trail], found[2]), found[0]

    def loop(self, n):
        for side in (3, 1, 0, 2):
            ps = {round((p[0] - self.box[n][0] - self.box[n][2] / 2) / 12) if d % 2 else round((p[1] - self.box[n][1] - self.box[n][3] / 2) / 12): (i, j, p) for i, j, d, p, _ in self.ports(n) if d == side}
            if all(k in ps and ps[k][:2] not in self.used for k in (-1, 0, 1)) and not any((*ps[k][:2], 1 - side % 2) in self.shut for k in (-1, 0)):
                return self.take(ps[-1][2], [ps[k][:2] for k in (-1, 0, 1)], ps[1][2])
        raise Full

    def take(self, first, nodes, last):
        """Mark a way as used: 0 and 1 for an arrow passing across or down, 2 for a corner."""
        pts = [first] + [(self.X[i], self.Y[j]) for i, j in nodes] + [last]
        self.before, self.last = dict(self.used), nodes
        for q, node in enumerate(nodes, 1):
            flat, on = abs(pts[q - 1][1] - pts[q][1]) < .01, abs(pts[q][1] - pts[q + 1][1]) < .01
            self.used[node] = 2 if flat != on or node in self.used else 0 if flat else 1
        out = [pts[0]]
        for q in range(1, len(pts) - 1):
            if self.used[nodes[q - 1]] == 2 and (abs(pts[q - 1][0] - pts[q + 1][0]) > .01 and abs(pts[q - 1][1] - pts[q + 1][1]) > .01):
                out.append(pts[q])
        out.append(pts[-1])
        self.routes.append(out)
        return out

    def back(self):
        """Take the last way back. -> its lines, for the search to leave out next time"""
        self.used = self.before
        self.routes.pop()
        return {(min(a[0], b[0]), min(a[1], b[1]), int(a[0] == b[0])) for a, b in zip(self.last, self.last[1:])} - self.shut

    def write(self, pts, w, h, loop, both=False, twin=None):
        """A free place for the words of an arrow: on it, or else beside it. twin: the middle of two arrows that run side by side."""
        segs = sorted(((abs(p[0] - q[0]) + abs(p[1] - q[1]), i, p, q) for i, (p, q) in enumerate(zip(pts, pts[1:]))), key=lambda s: -s[0])
        others = [(p, q) for r in self.routes if r is not pts for p, q in zip(r, r[1:])]
        spots = []
        for beside in (0, 1):
            for size, i, p, q in segs:
                flat, tail, lead = abs(p[1] - q[1]) < .01, 14 if i == len(pts) - 2 else 0, 14 if both and i == 0 else 0  # room for the heads
                room = size - tail - lead - (w if flat else h) - 8
                if beside == 0 and (room < 0 or loop or twin and not flat and abs(p[0] - twin) < 30):
                    continue
                ux, uy = (q[0] - p[0]) / size, (q[1] - p[1]) / size
                mid = (size - tail + lead) / 2
                for s in sorted(range(-int(max(room, size if beside else 0) / 2) // 6, int(max(room, size if beside else 0) / 2) // 6 + 1), key=abs):
                    x, y = p[0] + ux * (mid + 6 * s), p[1] + uy * (mid + 6 * s)
                    for sign in ((1, -1) if twin and p[0] < twin else (-1, 1)) if beside else (0,):
                        spots.append((x + (0 if flat else -sign * (w / 2 + 6)), y + (sign * (h / 2 + 5) if flat else 0), others + (list(zip(pts, pts[1:])) if beside else [x_[2:] for x_ in segs if x_[1] != i])))
        borders = [s for x0, y0, x1, y1 in self.frames.values() for s in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0)))]
        for cx, cy, lines in spots:
            r = (cx - w / 2, cy - h / 2, w, h)
            if not any(meet(r, b, 3) for b in [*self.box.values(), *self.rects]) and not any(hits(p, q, r) for p, q in lines + borders):
                self.keep(*r)
                return cx, cy
        raise Full


def hits(p, q, r, gap=2):
    x, y, w, h = r
    return min(p[0], q[0]) < x + w + gap and max(p[0], q[0]) > x - gap and min(p[1], q[1]) < y + h + gap and max(p[1], q[1]) > y - gap


def meet(a, b, gap=0):
    return a[0] < b[0] + b[2] + gap and b[0] < a[0] + a[2] + gap and a[1] < b[1] + b[3] + gap and b[1] < a[1] + a[3] + gap


def settle(names, edges, start):
    """Cells for states: the main way in one row, every other state in the free place nearest to those it is joined to."""
    way = [start]
    while True:
        nxt = next((b for _, a, b, *_ in edges if a == way[-1] and b not in way), None)
        if not nxt:
            break
        way.append(nxt)
    cells = {n: (0, c) for c, n in enumerate(way)}
    near = {n: {b if a == n else a for _, a, b, *_ in edges if n in (a, b)} - {n} for n in names}

    def cost(n, at):
        total = abs(at[0]) * .1
        for m in near[n]:
            if m in cells:
                (r, c), (R, C) = at, cells[m]
                total += abs(r - R) + abs(c - C) + (1.2 if r != R and c != C else 0)
                total += 2 * sum(1 for k, (i, j) in cells.items() if k not in (n, m) and (r == R == i and min(c, C) < j < max(c, C) or c == C == j and min(r, R) < i < max(r, R)))
        return total
    rest = [n for n in names if n not in cells]
    deep = 1 + len(rest) // len(way)
    for sweep in range(4):
        for n in sorted(rest, key=lambda n: -len(near[n] & set(cells))) if not sweep else rest:
            cells.pop(n, None)
            free = [(r, c) for r in range(0 if SLIM[0] else -deep, deep + 1) for c in range(max(len(way), 2)) if (r, c) not in cells.values()]
            cells[n] = min(free, key=lambda at: (cost(n, at), -at[0], at[1]))
    return cells


@kind("architecture")
@kind("state")
def placed(svg, lines, which="architecture"):
    rows, said, rest = [], {"start": [], "end": [], "wait": []}, []
    for n, line in lines:
        m = re.match(r"^(row|start|end|wait)\s*:\s*(.+)$", line)
        if m and (m[1] == "row" or which == "state"):
            (rows if m[1] == "row" else said[m[1]]).append((n, [x.strip() for x in m[2].split(",")]))
        else:
            rest.append((n, line))
    named = [(n, x) for n, r in rows + sum(said.values(), []) for x in r if x and x != "."]
    nodes, raw, marks, groups, direction = read_graph(rest or [lines[0]], which, named)
    first = {k: {x for _, r in v for x in r} for k, v in said.items()}
    if rows:
        cells = {}
        for r, (n, names) in enumerate(rows):
            for c, x in enumerate(names):
                if x in cells:
                    raise DrawError(n, f"'{x}' stands in two places. Name each box once in the rows.")
                if x and x != ".":
                    cells[x] = (r, c)
        if lost := [x for x in nodes if x not in cells]:
            raise DrawError(lines[0][0], f"'{lost[0]}' stands in no row. Add it to a 'row:' line; '.' is an empty place.")
    elif which == "state":
        cells = settle(list(nodes), raw, next(iter(said["start"][0][1])) if said["start"] else next(iter(nodes)))
    else:
        raise DrawError(lines[0][0], "say where the boxes stand: one line 'row: a, b, c' for each row, '.' for an empty place.")
    if direction == "down":
        cells = {n: (c, r) for n, (r, c) in cells.items()}
    for axis in (0, 1):  # no empty row or column
        full = sorted({at[axis] for at in cells.values()})
        cells = {n: tuple(full.index(v) if i == axis else v for i, v in enumerate(at)) for n, at in cells.items()}

    level, spans = levels(groups), {}
    for n, name, members in groups:
        rs, cs = zip(*(cells[m] for m in members))
        spans[name] = s = min(rs), min(cs), max(rs), max(cs)
        odd = next((x for x, (r, c) in cells.items() if x not in members and s[0] <= r <= s[2] and s[1] <= c <= s[3]), None)
        if odd:
            raise DrawError(n, f"'{odd}' would stand inside the border of group '{name}' without belonging to it. Give it another place in the rows, or add it to the group.")
    for (n, a, ma), (_, b, mb) in itertools.combinations(groups, 2):
        s, o = spans[a], spans[b]
        if s[0] <= o[2] and o[0] <= s[2] and s[1] <= o[3] and o[1] <= s[3] and not (set(ma) < set(mb) or set(mb) < set(ma)):
            raise DrawError(n, f"the borders of '{a}' and '{b}' would cross. Move their boxes apart in the rows, or put one group wholly inside the other.")

    for x, n in nodes.items():
        n["w"], n["h"] = measure(n)
        n["w"] += (38 if x in first["wait"] else 8 if x in first["end"] else 0) - (8 if SLIM[0] and not n["device"] else 0)
    edges = []
    for x, n in nodes.items():
        if n.get("loop"):
            edges.append({"n": 0, "a": x, "b": x, "style": "->", "label": [s for s in n["loop"] if s]})
    for n, a, b, style, text in raw:
        edges.append({"n": n, "a": a, "b": b, "style": style, "label": wrap(text.replace(" [", "|["), 20) if text else []})
    twins = {(e["a"], e["b"]) for e in edges}
    need = [{}, {}]
    for e in edges:
        e["size"] = (max(tw(s, 12.5) for s in e["label"]) + 8, len(e["label"]) * 17 + 2) if e["label"] else None
        (r, c), (R, C) = cells[e["a"]], cells[e["b"]]
        heads = 38 if e["style"] == "<->" else 24
        if e["size"] and r == R and abs(c - C) == 1:
            need[1][max(c, C)] = max(need[1].get(max(c, C), 0), e["size"][0] + heads)
        if e["size"] and c == C and abs(r - R) == 1:
            need[0][max(r, R)] = max(need[0].get(max(r, R), 0), e["size"][1] + heads + 4)
    dist = lambda e: sum(abs(p - q) for p, q in zip(cells[e["a"]], cells[e["b"]]))
    extra = [[0] * (2 + max(at[i] for at in cells.values())) for i in (0, 1)]
    dots = [x for x in cells if x in first["start"]]

    def attempt(order, names_right=False):
        room = Room(nodes, cells, level, spans, need, extra, names_right)
        done, total = [], 0
        for x in dots:  # the dot that says "it begins here" stands to the left, or above when the figure runs downwards
            bx, by, bw, bh = room.box[x]
            room.keep(*((bx + bw / 2 - 7, by - 38, 14, 38) if direction == "down" else (bx - 38, by + bh / 2 - 7, 38, 14)))
        for e in order:
            a, b, at, own = e["a"], e["b"], None, set()
            twin = room.box[a][0] + room.box[a][2] / 2 if a != b and (b, a) in twins else None
            try:
                while True:
                    pts, cost = (room.loop(a), 0) if a == b else room.way(a, b, twin is not None)
                    try:
                        at = room.write(pts, *e["size"], a == b, e["style"] == "<->", twin) if e["size"] else None
                        break
                    except Full:  # its words find no place there: look for another way
                        shut = room.back() if a != b and len(own) < 200 else None
                        if not shut:
                            raise
                        own |= shut
                        room.shut |= shut
            except Full:
                return room, None, e
            room.shut -= own
            done.append((e, pts, at))
            total += cost
        return room, done, total
    order = sorted(edges, key=dist)
    moved = set()
    for _ in range(80):
        room, done, e = attempt(order)
        if done is not None:
            break
        order = [e] + [o for o in order if o is not e]  # the one that found no way goes first; if that did not help, make room round it
        if id(e) in moved:
            for i in (0, 1):
                lo, hi = sorted((cells[e["a"]][i], cells[e["b"]][i]))
                for q in range(lo, hi + 2):
                    extra[i][q] += 1
            moved = set()
        moved.add(id(e))
    else:
        raise DrawError(e["n"] or lines[0][0], f"the arrow from '{e['a']}' to '{e['b']}' finds no way. Move a box in the rows, leave a place empty with '.', or draw two figures.")
    for other, right in itertools.product((order, sorted(edges, key=lambda e: -dist(e)), edges), (False, True) if groups else (False,)):
        r2, d2, e2 = attempt(other, right)
        if d2 is not None and e2 < e:
            room, done, e = r2, d2, e2

    for g in sorted(spans, key=lambda g: -level[g]):
        x0, y0, x1, y1 = room.frames[g]
        svg.rect(x0, y0, x1 - x0, y1 - y0, "group")
    for e, pts, at in done:
        link(svg, e, pts)
        if at:
            words(svg, *at, e["label"])
    for g, (x, y) in room.names.items():
        title(svg, x, y, g)
    for x, n in nodes.items():
        bx, by, bw, bh = room.box[x]
        shape(svg, n, bx, by, bw, bh, x in marks)
        if x in first["end"]:
            svg.raw(f'<rect class="ink" x="{bx + 4:.1f}" y="{by + 4:.1f}" width="{bw - 8:.1f}" height="{bh - 8:.1f}"/>')
        if x in first["wait"]:  # an hourglass
            svg.raw(f'<path class="ink" d="M{bx + (16 if n["ask"] else 8):.1f} {by + bh / 2 - 7:.1f}h10l-10 14h10z"/>')
        if x in dots:
            down = direction == "down"
            px, py = (bx + bw / 2, by - 31) if down else (bx - 31, by + bh / 2)
            svg.path([(px, py), (px, by) if down else (bx, py)], tag=("", x))
            svg.raw(f'<circle class="head" cx="{px:.1f}" cy="{py:.1f}" r="6"/>')
            svg.grow((px - 7, py - 7), (px + 7, py + 7))


def communities(needs, most=30):
    """Ideas that belong together, for a map too large for one drawing: groups of at most 'most' names with few links between them.
    needs: name -> the names it needs. -> [(the name with most links, [names])]; a name without a link is left out.
    Greedy modularity, the measure graphify uses: join the two groups that are linked more than chance would link them."""
    links = {tuple(sorted((a, b))): 1 for a, ns in needs.items() for b in ns if a != b and b in needs}
    near = {n: [b if a == n else a for a, b in links if n in (a, b)] for n in needs}
    group = {n: [n] for n in needs if near[n]}  # the first name of a group stands for it
    of, m = {n: n for n in group}, len(links)
    weight = {n: len(near[n]) for n in group}
    while links:
        gain, a, b = max(((c / m - weight[a] * weight[b] / (2 * m * m), a, b) for (a, b), c in links.items() if len(group[a]) + len(group[b]) <= most), key=lambda g: g[0], default=(0, 0, 0))
        if gain <= 0:
            break
        group[a] += group.pop(b)
        weight[a] += weight.pop(b)
        joined = {}
        for (x, y), c in links.items():
            x, y = a if x == b else x, a if y == b else y
            if x != y:
                key = (y, x) if (y, x) in joined else (x, y)
                joined[key] = joined.get(key, 0) + c
        links = joined
    of = {n: k for k, ns in group.items() for n in ns}
    for _ in range(5):  # a name that has more links to another group moves there
        for n in of:
            count = lambda k: sum(of[x] == k for x in near[n])
            best = max(dict.fromkeys(of[x] for x in near[n]), key=count)
            if count(best) > count(of[n]) and sum(k == best for k in of.values()) < most:
                of[n] = best
    out = {}
    for n in needs:
        if n in of:
            out.setdefault(of[n], []).append(n)
    return [(max(ns, key=lambda n: len(near[n])), ns) for ns in out.values()]


# ---------------------------------------------------------------- fixed shapes

@kind("layers")
def layers_(svg, lines, which=None):
    rows = []
    for n, line in lines:
        m = re.match(r"^(\*?)\s*(.+?)\s*:\s*(.*)$", line)
        if not m:
            raise DrawError(n, f"cannot read '{line}'. Write 'Layer : what it holds' ('*' in front highlights).")
        rows.append((m[1], wrap(m[2], 18), wrap(m[3], 44)))
    lw = max(tw(s) for _, a, _ in rows for s in a) + 28
    rw = max(max(tw(s) for _, _, b in rows for s in b) + 28, 160)
    y = 0
    for hot, a, b in rows:
        h = max(len(a), len(b)) * LH + 20
        svg.rect(0, y, lw, h, "box hot" if hot else "box alt")
        svg.rect(lw, y, rw, h, "box")
        svg.label(lw / 2, y + h / 2, a)
        svg.label(lw + rw / 2, y + h / 2, b, "t t2")
        y += h
    svg.raw(f'<path class="ink" d="M0 0H{lw + rw:.1f}V{y}H0Z"/>')


@kind("sequence")
def sequence(svg, lines, which=None):
    actors, steps = [], []
    for n, line in lines:
        m = re.match(r"^actors\s*:\s*(.+)$", line)
        if m:
            actors = [a.strip() for a in m[1].split(",")]
            continue
        m = re.match(r"^note\s+(.+?)\s*:\s*(.+)$", line)
        if m:
            steps.append((n, "note", m[1], None, wrap(m[2], 26)))
            continue
        m = re.match(r"^(.+?)\s*(->|\.\.>|-x)\s*(.+?)\s*:\s*(.+)$", line)
        if not m:
            raise DrawError(n, f"cannot read '{line}'. Write 'A -> B: message' or 'note A: text'.")
        steps.append((n, m[2], m[1], m[3], wrap(m[4], 34)))
    for n, _, a, b, _ in steps:
        for z in (a, b):
            if z and z not in actors:
                raise DrawError(n, f"'{z}' is not in 'actors:'.")
    if len(actors) < 2:
        raise DrawError(lines[0][0], "needs 'actors: A, B'.")
    idx = {a: i for i, a in enumerate(actors)}
    gap = [max((tw(actors[i]) + tw(actors[i + 1])) / 2 + 50, 120) for i in range(len(actors) - 1)]
    for _, op, a, b, txt in steps:
        w = max(tw(s, 13) for s in txt) + 34
        if op == "note":
            for k in {idx[a] - 1, idx[a]} & set(range(len(gap))):
                gap[k] = max(gap[k], w / 2 + 16)
        else:
            i, j = sorted((idx[a], idx[b]))
            if i < j and sum(gap[i:j]) < w:
                for k in range(i, j):
                    gap[k] += (w - sum(gap[i:j])) / (j - i) if k == i else 0
                if sum(gap[i:j]) < w:
                    gap[i] += w - sum(gap[i:j])
    xs = [0]
    for g in gap:
        xs.append(xs[-1] + g)
    y, body = 58, []
    for _, op, a, b, txt in steps:
        h = len(txt) * 17
        if op == "note":
            body.append(("note", xs[idx[a]], y, max(tw(s, 13) for s in txt) + 18, h + 10, txt))
            y += h + 26
        else:
            y += h
            body.append((op, xs[idx[a]], y, xs[idx[b]], h, txt))
            y += 24
    for a, x in zip(actors, xs):
        svg.path([(x, 34), (x, y)], "life", False)
        w = tw(a) + 26
        svg.rect(x - w / 2, 0, w, 34, "box alt", True, tag=a)
        svg.label(x, 17, [a])
    for op, x, yy, c, h, txt in body:
        if op == "note":
            svg.rect(x - c / 2, yy, c, h, "box hot")
            svg.label(x, yy + h / 2, txt, "t tl", 13)
        else:
            end = x + (c - x) * 0.6 if op == "-x" else c
            svg.path([(x, yy), (end, yy)], "edge dash" if op == "..>" else "edge", op != "-x")
            if op == "-x":
                svg.raw(f'<path class="ink lost" d="M{end - 7} {yy - 7}l14 14m0-14l-14 14"/>')
            for k, s in enumerate(txt):
                mid, w = (x + c) / 2, tw(s, 13) + 6
                svg.rect(mid - w / 2, yy - h - 3 + k * 17, w, 16, "paper")
                svg.text(mid, yy - h + 10 + k * 17, s, "t tl", fs=13)


@kind("array")
def array(svg, lines, which=None):
    rows, index, marks = [], None, {}
    for n, line in lines:
        m = re.match(r"^index\s*:\s*(-?\d+)$", line)
        if m:
            index = int(m[1])
            continue
        m = re.match(r"^mark\s+(.+?)\s+(\d+)(?:\s*:\s*(.*))?$", line)
        if m:
            marks[(m[1], int(m[2]))] = m[3] or ""
            continue
        m = re.match(r"^(.+?)\s*:\s*(.+)$", line)
        if not m:
            raise DrawError(n, f"cannot read '{line}'. Write 'name: 5 | 2 | 9', 'index: 0' or 'mark name 1: note'.")
        rows.append((m[1], [c.strip() for c in m[2].split("|")]))
    if not rows:
        raise DrawError(lines[0][0], "needs at least one row, such as 'data: 5 | 2 | 9'.")
    unknown = {k[0] for k in marks} - {r[0] for r in rows}
    if unknown:
        raise DrawError(lines[0][0], f"mark: there is no row '{unknown.pop()}'. Rows: {', '.join(r[0] for r in rows)}.")
    fit = 12 if SQUEEZE[0] else 60
    cw = max([46] + [tw(w) + 20 for _, r in rows for c in r for w in wrap(c, fit + SQUEEZE[0])] + [tw(w, 12.5) + 8 for v in marks.values() for w in wrap(v, 16 + SQUEEZE[0])])
    if SLIM[0]:  # a note may lean over neighbours that have none
        alone = lambda n, i: not marks.get((n, i - 1)) and not marks.get((n, i + 1))
        cw = max([32] + [tw(w) + 14 for _, r in rows for c in r for w in wrap(c, fit + SQUEEZE[0])] + [tw(w, 12.5) / (2.4 if alone(*k) else 1) + 4 for k, v in marks.items() for w in wrap(v, 9 + SQUEEZE[0])])
    note = (9 if SLIM[0] else 16) + SQUEEZE[0]
    tallest = max(len(wrap(c, fit + SQUEEZE[0])) for _, r in rows for c in r)
    ch = 42 + (tallest - 1) * LH
    y = 0
    for name, cells in rows:
        svg.text(-14, y + ch / 2 + 5, name, "t", "end")
        if index is not None:
            for i in range(len(cells)):
                svg.text(i * cw + cw / 2, y - 6, str(index + i), "t t2", fs=12)
        svg.rect(5, y + 5, cw * len(cells), ch, "sh")
        for i, c in enumerate(cells):
            hot = (name, i) in marks
            svg.rect(i * cw, y, cw, ch, "box hot" if hot else "box", tag=f"{name}{i}")
            svg.label(i * cw + cw / 2, y + ch / 2, wrap(c, fit + SQUEEZE[0]))
            if hot and marks[(name, i)]:
                for q, w in enumerate(wrap(marks[(name, i)], note)):
                    svg.text(i * cw + cw / 2, y + ch + 22 + q * 16, w, "t tl", fs=12.5)
        notes = [len(wrap(v, note)) for k, v in marks.items() if k[0] == name and v]
        y += ch + (38 + 16 * max(notes) if notes else 34)


@kind("memory")
def memory(svg, lines, which=None):
    rows = []
    for n, line in lines:
        p = [c.strip() for c in line.split(" : ")]
        if len(p) < 2:
            raise DrawError(n, f"cannot read '{line}'. Write 'address : value : name' with spaces round ':'.")
        rows.append((p[0].lstrip("* "), p[1], p[2] if len(p) > 2 else "", p[0].startswith("*")))
    w = max(max(tw(v) for _, v, _, _ in rows) + 30, 110)
    svg.rect(5, 5, w, 34 * len(rows), "sh")
    for i, (a, v, name, hot) in enumerate(rows):
        svg.rect(0, i * 34, w, 34, "box hot" if hot else "box", tag=a)
        svg.label(w / 2, i * 34 + 17, [v])
        svg.text(-12, i * 34 + 22, a, "t t2", "end")
        if name:
            svg.text(w + 16, i * 34 + 22, name, "t", "start")


@kind("bits")
def bits(svg, lines, which=None):
    width, fields = 32, []
    for n, line in lines:
        m = re.match(r"^width\s*:\s*(\d+)$", line)
        if m:
            width = int(m[1])
            continue
        for part in line.split("|"):
            m = re.match(r"^\s*(\*?)(.+?):(\d+)\s*$", part)
            if not m:
                raise DrawError(n, f"cannot read '{part.strip()}'. Write 'Name:bits', separated by '|'.")
            fields.append((m[2].strip(), int(m[3]), bool(m[1])))
    if SLIM[0] and width > 16:  # two rows of half the width; a field that crosses the cut is shown in both
        half, at, cut = width // 2, 0, []
        for name, size, hot in fields:
            while size:
                part = min(size, half - at % half)
                cut.append((name, part, hot))
                at, size = at + part, size - part
        width, fields = half, cut
    unit = (400 if SLIM[0] else 720) / width if width <= 80 else 9
    row = col = 0
    for name, size, hot in fields:
        if col + size > width and col:
            raise DrawError(lines[0][0], f"'{name}' ({size} bits) does not fit in the {width - col} bits left in row {row + 1}.")
        h = 40
        rows = max(1, size // width)
        w = unit * min(size, width)
        ls, fs = wrap(name, max(int((w - 6) / 7.3), 3)), 12
        if max(tw(s, fs) for s in ls) > w - 2:
            ls, fs = [name[: max(int(w / 6), 1)]], 9.5
        svg.rect(col * unit, row * h, w, h * rows, "box hot" if hot else "box", tag=f"{name}{row}")
        svg.label(col * unit + w / 2, (row + rows / 2) * h, ls[:2], "t t2", fs)
        if row == 0 and not SLIM[0]:
            svg.text(col * unit + 2, -5, str(col), "t t2", "start", 10.5)
        col += size
        if col >= width:
            row, col = row + rows, 0


@kind("grid")
def grid(svg, lines, which=None):
    cols, rows, marks = [], [], set()
    for n, line in lines:
        name, colon, rest = line.partition(":")
        if not colon and "|" in line:
            name, rest = "", line
        elif not colon:
            raise DrawError(n, f"cannot read '{line}'. Write 'row name: 1 | 0 | 1'.")
        if name.strip() == "cols":
            cols = [c.strip() for c in rest.split("|")]
        elif name.strip() == "mark":
            marks |= {tuple(map(int, m)) for m in re.findall(r"(\d+)\s*,\s*(\d+)", rest)}
        else:
            rows.append((name.strip(), [c.strip() for c in rest.split("|")]))
    if not rows:
        raise DrawError(lines[0][0], "needs at least one row, such as 'a: 1 | 0 | 1'.")
    cw = max(44, max(tw(c) + 18 for _, r in rows for c in r), max((tw(c) + 12 for c in cols), default=0))
    for i, c in enumerate(cols):
        svg.text(i * cw + cw / 2, -9, c)
    svg.rect(5, 5, cw * max(len(r) for _, r in rows), 36 * len(rows), "sh")
    for y, (name, cells) in enumerate(rows):
        if name:
            svg.text(-12, y * 36 + 23, name, "t", "end")
        for x, c in enumerate(cells):
            svg.rect(x * cw, y * 36, cw, 36, "box hot" if (y, x) in marks else "box", tag=f"{y},{x}")
            svg.label(x * cw + cw / 2, y * 36 + 18, [c])


@kind("timeline")
def timeline(svg, lines, which=None):
    rows = []
    for n, line in lines:
        when, colon, what = line.partition(" : ")
        if not colon:
            raise DrawError(n, f"cannot read '{line}'. Write 'when : what happened' with spaces round ':'.")
        rows.append((when.lstrip("* ").strip(), wrap(what, 52), when.startswith("*")))
    y, dots = 0, []
    for when, what, hot in rows:
        svg.text(-20, y + 5, when, "t", "end")
        for i, s in enumerate(what):
            svg.text(22, y + 5 + i * LH, s, "t t2", "start")
        dots.append((y, hot))
        y += max(len(what) * LH, 24) + 14
    svg.path([(0, 0), (0, dots[-1][0])], "edge thick", False)
    for at, hot in dots:
        svg.rect(-7, at - 7, 14, 14, "box hot" if hot else "box ask", tag=str(at))


def render(kind_, body, first_line=0):
    """-> {'svg', 'alt', 'caption', 'canvas'}; raises DrawError with the source line."""
    if kind_ not in KINDS:
        near = difflib.get_close_matches(kind_, KINDS, 1)
        raise DrawError(first_line, f"no diagram kind '{kind_}'. " + (f"Did you mean '{near[0]}'?" if near else f"Use one of: {', '.join(KINDS)}."))
    alt = caption = ""
    lines = []
    for i, line in enumerate(body.splitlines(), 1):
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        if s.startswith("alt:"):
            alt = s[4:].strip()
        elif s.startswith("caption:"):
            caption = s[8:].strip()
        else:
            lines.append((first_line + i, line.rstrip()))
    alt = alt or caption
    if not alt:
        raise DrawError(first_line, "needs 'caption: ...' (or 'alt: ...'): one sentence that says what the figure shows.")
    if not lines:
        raise DrawError(first_line, "the diagram is empty.")
    if kind_ == "tree" and not any(ARROW.search(l) for _, l in lines):
        lines = indented_tree(lines)
    lines = [(n, l.strip()) for n, l in lines]
    # Too wide? Turn it, then wrap its text tighter, before asking the writer for anything.
    turned = [(n, l) for n, l in lines if not l.startswith("dir:")] + [(lines[0][0], "dir: down")]
    graph_ = kind_ in TURNS
    for tried, squeeze in [(lines, 0)] + ([(turned, 0)] if graph_ else []) + [(lines, 9)] + ([(turned, 9), (turned, 14)] if graph_ else [(lines, 14)]):
        SQUEEZE[0] = squeeze
        try:
            svg = Svg()
            KINDS[kind_](svg, tried, kind_)
        finally:
            SQUEEZE[0] = 0
        out = svg.done(alt)
        if svg.size[0] <= MAX_WIDTH:
            return {"svg": out, "alt": alt, "caption": caption, "canvas": svg, "slim": slim(kind_, lines).done(alt) if svg.size[0] > SLIM_WIDTH + 16 else ""}
    raise DrawError(first_line, f"too wide to read ({svg.size[0]:.0f} px, limit {MAX_WIDTH}) even when turned and wrapped. Split it into two figures.")


def slim(kind_, lines, make=None):
    """The same figure laid out for a phone: turned to run downwards, its words wrapped tighter. The first version that fits, or the narrowest."""
    turned = [(n, l) for n, l in lines if not l.startswith("dir:")] + [(lines[0][0], "dir: down")]
    make = make or (lambda svg, ls: KINDS[kind_](svg, ls, kind_))
    tries = [(lines, 0), (turned, 0), (turned, 6), (turned, 9), (turned, 12)] if kind_ in TURNS else [(lines, 0), (lines, 9), (lines, 12)]
    best = None
    SLIM[0] = True
    try:
        for ls, squeeze in tries:
            SQUEEZE[0] = squeeze
            svg = Svg()
            make(svg, ls)
            width = svg.x1 - svg.x0
            if best is None or width < best[0] - 1:
                best = (width, svg)
            if width <= SLIM_WIDTH:
                break
        if best[0] > 480 and kind_ in ("flow", "tree"):  # its words would be under 9 px on a phone
            STAIRS[0], SQUEEZE[0], svg = True, 0, Svg()
            try:
                make(svg, turned)
                best = (0, svg)
            except DrawError:
                pass
    finally:
        SLIM[0], SQUEEZE[0], STAIRS[0] = False, 0, False
    return best[1]


def both(wide, narrow):
    """Two drawings of one figure; the style sheet shows the one that suits the screen."""
    return f'<div class="wide">{wide}</div><div class="slim">{narrow}</div>' if narrow else wide
