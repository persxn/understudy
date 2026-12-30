"""Boxes in rows and columns: nothing overlaps, no arrow runs through a box or along another, whatever the input."""
import itertools, random, re
import pytest
import draw
from test_engines import crosses, overlaps


def pieces(c):
    return [(tag, p, q) for tag, pts in c.lines for p, q in zip(pts, pts[1:])]


def sound(c, seed=None, devices=()):
    """What must hold for every figure with rows; c is the canvas."""
    for a, b in itertools.combinations(c.boxes, 2):
        assert not overlaps(a, b), (seed, a, b)
    at = {b[0]: b[1:] for b in c.boxes}
    for tag, p, q in pieces(c):
        assert abs(p[0] - q[0]) < .1 or abs(p[1] - q[1]) < .1, (seed, "slanted", tag)
        for box in c.boxes:
            assert box[0] in devices and box[0] in tag or not crosses(p, q, box), (seed, "through a box", tag, box)
    for (a, b), pts in c.lines:
        for name, (x, y) in ((a, pts[0]), (b, pts[-1])) if a else ((b, pts[-1]),):  # the dot before a first state is no box
            bx, by, w, h = at[name]
            assert bx - .1 <= x <= bx + w + .1 and by - .1 <= y <= by + h + .1, (seed, "ends off its box", a, b)
    once = {tuple(sorted((tuple(p), tuple(q)))): (tag, p, q) for tag, p, q in pieces(c)}.values()  # '<->' is drawn twice
    for (s, p, q), (t, u, v) in itertools.combinations(once, 2):
        if set(s) != set(t) or s == t and s[0] != s[1]:
            for i in (0, 1):  # both lie on one line
                if max(abs(p[i] - q[i]), abs(u[i] - v[i]), abs(p[i] - u[i])) < .1:
                    k = 1 - i
                    assert min(max(p[k], q[k]), max(u[k], v[k])) <= max(min(p[k], q[k]), min(u[k], v[k])) + .1, (seed, "two arrows in one line", s, t)
    words = [(s, x, y, w, fs) for s, x, y, w, fs in c.texts]
    for a, b in itertools.combinations(words, 2):
        assert not overlaps((0, a[1], a[2], a[3], a[4]), (0, b[1], b[2], b[3], b[4])), (seed, "words on words", a[0], b[0])
    for s, x, y, w, fs in words:
        for box in c.boxes:
            inside = box[1] <= x + 1 and x + w <= box[1] + box[3] + 1 and box[2] <= y + 1 and y + fs <= box[2] + box[4] + 4
            assert inside or not overlaps((0, x, y, w, fs), box), (seed, "words on a box", s, box)


def draw_random(seed, kind):
    r = random.Random(seed)
    R, C = r.randint(1, 4), r.randint(2, 4)
    spots = [(i, j) for i in range(R) for j in range(C)]
    n = r.randint(2, min(len(spots), 10))
    spots = {at: k for k, at in enumerate(r.sample(spots, n))}
    lines = [f"n{k}{r.choice(['', '', '?', ' = database'])}: {' '.join(['word'] * r.randint(1, 5))}" for k in range(n)]
    if kind == "architecture" or r.random() < .3:
        lines += ["row: " + ", ".join(f"n{spots[i, j]}" if (i, j) in spots else "." for j in range(C)) for i in range(R)]
    if kind == "architecture":
        i0, i1, j0, j1 = *sorted(r.choices(range(R), k=2)), *sorted(r.choices(range(C), k=2))
        inner = [f"n{k}" for (i, j), k in spots.items() if i0 <= i <= i1 and j0 <= j <= j1]
        if inner:
            lines.append(f"group A name for it: {', '.join(inner)}")
            if len(inner) < n:
                lines.append(f"group All of them: {', '.join(f'n{k}' for k in range(n))}")
    else:
        lines += [f"start: n{r.randrange(n)}", f"end: n{r.randrange(n)}", f"wait: n{r.randrange(n)}"]
    pairs = set()
    for _ in range(r.randint(1, n + 3)):
        a, b = r.randrange(n), r.randrange(n)
        if (a, b) not in pairs and (a != b or kind == "state"):
            pairs.add((a, b))
            lines.append(f"n{a} {r.choice(['->', '->', '..>', '=>', '--'] + ['<->'] * ((b, a) not in pairs)) if a != b else '->'} n{b}" + r.choice(["", " : go", " : some more words", " : when it is [n < 5]"]))
    svg = draw.Svg()
    draw.placed(svg, list(enumerate([f"dir: {r.choice(['down', 'right'])}"] + lines, 1)), kind)
    return svg, lines


@pytest.mark.parametrize("kind", ["architecture", "state"])
@pytest.mark.parametrize("seed", range(60))
def test_rows_and_columns_never_overlap(kind, seed):
    svg, lines = draw_random(seed, kind)
    sound(svg, seed, [l.split()[0] for l in lines if "= database" in l])  # an arrow goes on to the picture of a device


@pytest.mark.parametrize("kind", ["architecture", "state"])
@pytest.mark.parametrize("seed", range(20))
def test_the_phone_drawing_is_as_sound(kind, seed, monkeypatch):
    monkeypatch.setattr(draw, "SLIM", [True])
    svg, lines = draw_random(seed, kind)
    sound(svg, seed, [l.split()[0] for l in lines if "= database" in l])


SHOP = "caption: a shop\nweb: Shop\ndb = database: Orders\nmail: Mail service\nrow: web, db\nrow: ., mail\nweb -> db : save\ndb -> mail"


@pytest.mark.parametrize("more,words", [
    ("group Ours: web, mail", "'db' would stand inside the border of group 'Ours'"), ("row: web", "stands in two places"), ("cache: Cache", "'cache' stands in no row"), ("row: wev", "Did you mean 'web'"),
    ("colour green: web", "not 'green'"), ("colour teal: x", "'x' has no box"), ("group A: web, db\ngroup B: db, mail", "would cross")])
def test_faults_in_rows_say_how_to_mend_them(more, words):
    with pytest.raises(draw.DrawError) as e:
        draw.render("architecture", SHOP + "\n" + more)
    assert words in str(e.value)


def test_rows_are_needed_and_kept():
    with pytest.raises(draw.DrawError, match="row: a, b, c"):
        draw.render("architecture", "caption: x\na -> b")
    at = {b[0]: b[1:] for b in draw.render("architecture", SHOP + "\ngroup Ours: web, db\ncolour teal: db")["canvas"].boxes}
    assert at["web"][0] < at["db"][0] and at["mail"][1] > at["db"][1]


def test_a_state_diagram_places_itself():
    r = draw.render("state", "caption: a process\nstart: New\nend: Done\nwait: Ready\nNew -> Ready : admitted\nReady -> Running : chosen\nRunning -> Done : exit\nRunning -> Ready : time is up\nRunning -> Running : tick [n < 5]\nRunning -> Waiting : asks\nWaiting -> Ready : data")
    at = {b[0]: b[1:] for b in r["canvas"].boxes}
    assert at["New"][0] < at["Ready"][0] < at["Running"][0] < at["Done"][0] and at["New"][1] == at["Done"][1] < at["Waiting"][1]
    assert r["svg"].count("<circle") == 1 and "[n &lt; 5]" in r["svg"] and r["slim"]
    sound(r["canvas"])


@pytest.mark.parametrize("seed", range(40))
def test_no_arrow_runs_through_the_name_of_a_group(seed):
    r = random.Random(seed)
    lines = [f"dir: {r.choice(['down', 'right'])}"] + [f"n{i}: {'word ' * r.randint(1, 3)}" for i in range(6)] + [f"n{i} -> n{i + 1}" + r.choice(["", " : go"]) for i in range(5)] + [f"group The group: n{seed % 4}, n{seed % 4 + 1}, n{seed % 4 + 2}"]
    svg = draw.Svg()
    draw.graph(svg, list(enumerate(lines, 1)))
    (x, y, w, fs), = [t[1:] for t in svg.texts if t[0] == "The group"]
    for _, p, q in pieces(svg):
        assert not draw.hits(p, q, (x, y, w, fs), 0), seed


def test_a_wide_tree_becomes_stairs_on_a_phone():
    body = "caption: which error\nWhich kind is it? -> Check the spelling : NameError\nWhich kind is it? -> Check the types : TypeError\nWhich kind is it? -> Check the content : ValueError\nWhich kind is it? -> Check the divisor : ZeroDivisionError\nWhich kind is it? -> Check the folder : FileNotFoundError"
    r = draw.render("flow", body)
    width = float(re.search(r'viewBox="\S+ \S+ (\S+)', r["slim"])[1])
    assert r["canvas"].size[0] > 700 and width < 400 and r["slim"].count('class="node"') == 6


def test_parts_that_do_not_touch_stand_close():
    c = draw.render("flow", "caption: x\na1 -> a2\nb1 -> b2\nc1 -> c2")["canvas"]
    tops = sorted(b[1:4:2] for b in c.boxes if b[0][1] == "1")
    assert all(0 < b[0] - a[0] - a[1] < 60 for a, b in zip(tops, tops[1:]))


def test_the_whole_title_is_bold_and_the_second_line_is_not():
    svg = draw.render("flow", "caption: x\na: Can the file really be opened now | a note\na -> Done")["svg"]
    assert re.findall(r'<text class="(t[^"]*)"[^>]*>([^<]*)', svg)[:3] == [("t", "Can the file really be"), ("t", "opened now"), ("t t2", "a note")]


def test_ideas_that_belong_together():
    needs = {"byte": [], "bit": ["byte"], "code point": ["byte"], "utf-8": ["byte", "code point", "bit"], "path": [], "folder": ["path"], "file": ["path", "folder", "utf-8"], "mode": ["file", "path"], "alone": []}
    assert [(h, sorted(ns)) for h, ns in draw.communities(needs)] == [("utf-8", ["bit", "byte", "code point", "utf-8"]), ("file", ["file", "folder", "mode", "path"])]
    assert max(len(ns) for _, ns in draw.communities({str(i): [str(i // 2)] for i in range(200)}, 20)) <= 20
