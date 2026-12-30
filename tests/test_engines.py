import itertools, random
import pytest
import build, draw, plot, runner, widgets
from book import BookError, parse


def overlaps(a, b):
    _, x, y, w, h = a
    _, X, Y, W, H = b
    return x < X + W - .5 and X < x + w - .5 and y < Y + H - .5 and Y < y + h - .5


def crosses(p, q, box):
    """Does an axis-parallel piece of an arrow run through the inside of a box?"""
    _, x, y, w, h = box
    x0, x1, y0, y1 = min(p[0], q[0]), max(p[0], q[0]), min(p[1], q[1]), max(p[1], q[1])
    return x0 < x + w - 2 and x1 > x + 2 and y0 < y + h - 2 and y1 > y + 2


@pytest.mark.parametrize("seed", range(40))
def test_layout_never_overlaps(seed):
    r = random.Random(seed)
    n = r.randint(2, 12)
    lines = [f"dir: {r.choice(['down', 'right'])}"] + [f"n{i}{r.choice(['', '?'])}: {'word ' * r.randint(1, 6)}" for i in range(n)]
    pairs = set()
    for _ in range(r.randint(1, n + 4)):
        a, b = r.sample(range(n), 2)
        if (a, b) not in pairs and (b, a) not in pairs:
            pairs.add((a, b))
            lines.append(f"n{a} -> n{b}" + (" : a label" if r.random() < .4 else ""))
    svg = draw.Svg()
    draw.graph(svg, list(enumerate(lines, 1)))
    for a, b in itertools.combinations(svg.boxes, 2):
        assert not overlaps(a, b), (seed, a, b)
    for tag, pts in svg.lines:
        for p, q in zip(pts, pts[1:]):
            assert abs(p[0] - q[0]) < .6 or abs(p[1] - q[1]) < .6
            for box in svg.boxes:
                if box[0] not in tag:
                    assert not crosses(p, q, box), (seed, tag, box)


def test_text_stays_inside_its_box():
    svg = draw.render("flow", "alt: x\na: a fairly long label that has to wrap | and a second line\nb?: Is it so?\na -> b")["canvas"]
    for s, x, y, w, fs in svg.texts:
        assert any(bx <= x + .5 and x + w <= bx + bw + .5 for _, bx, _, bw, _ in svg.boxes), s


@pytest.mark.parametrize("kind,body,words", [
    ("flow", "a: A", "caption"), ("flow", "alt: x\nread: Read\nreed -> Done", "Did you mean 'read'"), ("folw", "alt: x\na: A", "Did you mean 'flow'"), ("flow", "alt: x\n!!", "cannot read"), ("cube", "alt: x\na: A", "no diagram kind"),
    ("network", "alt: x\nr = toaster: R", "no device"), ("bits", "alt: x\nA:20 | B:20", "does not fit"), ("sequence", "alt: x\nactors: A, B\nA -> C: hi", "actors")])
def test_faults_name_the_line_and_the_fix(kind, body, words):
    with pytest.raises(draw.DrawError) as e:
        draw.render(kind, body, 10)
    assert words in str(e.value) and e.value.line >= 10


def test_formula_is_not_a_program():
    for bad in ("__import__('os')", "x.real", "[x]", "open('f')"):
        with pytest.raises(draw.DrawError):
            plot.formula(bad, 1)
    assert plot.formula("2*x**2 - 1", 1)(3) == 17


def test_same_input_same_output():
    body = "alt: x\nline \"a\": x**2\npoints: (1,2) (2,3)"
    assert plot.render(body)["svg"] == plot.render(body)["svg"]


def test_maths_and_code_survive_markdown():
    h = build.prose("Use `a_b` and $x_i * y_i$ and $w_1$; it costs $5 and $6 today. **Bold**")
    assert "<code>a_b</code>" in h and "x_i * y_i" in h and h.count('class="tex"') == 2 and "$5 and $6" in h and "<strong>Bold</strong>" in h


def test_list_straight_after_a_sentence():
    assert build.prose("Two things:\n- a\n- b").count("<li>") == 2 and build.prose("x\n\n1. a\n2. b").count("<li>") == 2


def test_trace_follows_a_real_run():
    h = widgets.trace("t = 0\nfor n in [3, 4]:\n    t = t + n\nprint(t)\n", 1, build.inline, build.code_lines)
    assert h.count('class="frame"') == 8 and "<pre>7\n</pre>" in h


def test_derivation_needs_reasons():
    with pytest.raises(draw.DrawError):
        widgets.derive("a = 1 || Start.\na = 2 || Next.", 1, build.inline)


def test_try_agrees_with_python():
    h = widgets.try_("inputs: {w: 1, x: 3, y: 10}\nsteps:\n - {name: p, is: w*x, say: P.}\n - {name: g, is: 2*(p-y)*x, say: G.}", 1, build.inline)
    assert "\u221242" in h
    assert dict((a, b) for a, b in widgets.subnet_rows("192.168.10.70", 26))["Broadcast address"] == "192.168.10.127"


@pytest.mark.parametrize("code", ["rm -rf /home", "sudo ls", "rm x ~/y", "echo hi > /etc/x", "curl http://x", "cat a > ../b"])
def test_runner_refuses(code):
    assert runner.refused(code)


def test_runner_allows_ordinary_work():
    assert not runner.refused("echo hi > note.txt\nrm note.txt\ncat x 2>/dev/null")


def test_runner_builds_a_file_from_parts(tmp_path):
    p = tmp_path / "x.md"
    p.write_text("```python file=a.py\nx = 2\n```\n\n```python file=a.py\nprint(x)\n```\n```output\n```\n\n```python file=b.py expect=error\nprint(y)\n```\n```output\n```\n")
    assert runner.run_doc(str(p), write=True) == ([], 3)
    t = p.read_text()
    assert "```output\n2\n```" in t and "NameError" in t and str(tmp_path) not in t
    assert runner.run_doc(str(p)) == ([], 3)


def test_runner_stops_a_program_that_never_ends(monkeypatch):
    monkeypatch.setattr(runner, "SECONDS", 1)
    assert runner.execute("python", {"m.py": "while True: pass"}, "m.py")[1] != 0


def test_blocks_do_not_nest():
    assert parse("x", "::: note\n::: mistake\n:::\n").problems


NET = """```bash net
ip netns add r1; ip netns add pc1
ip link add eth0 type veth peer name eth1
ip link set eth0 netns pc1; ip link set eth1 netns r1
ip -n pc1 addr add 10.0.0.2/30 dev eth0; ip -n r1 addr add 10.0.0.1/30 dev eth1
ip -n pc1 link set eth0 up; ip -n r1 link set eth1 up
ip netns exec r1 sysctl -w net.ipv4.ip_forward=0
```
```output
```

Now ask.

```bash net
ip netns exec pc1 ping -c 1 10.0.0.1
```
```output
```
"""


@pytest.mark.skipif(not runner.net_ready(), reason="run 'us net-setup' first")
def test_network_commands_run_and_carry_on(tmp_path):
    p = tmp_path / "x.md"
    p.write_text(NET)
    assert runner.run_doc(str(p), write=True) == ([], 2)
    t = p.read_text()
    assert "net.ipv4.ip_forward = 0" in t and "1 received, 0% packet loss" in t
    assert runner.run_doc(str(p)) == ([], 2)  # other times, same answer


@pytest.mark.parametrize("code", ["mount /dev/sda /x", "sysctl -w kernel.panic=1", "echo 1 > /proc/sysrq-trigger", "nsenter -t 1 ls"])
def test_network_lab_refuses_anything_else(code):
    assert runner.refused(code, net=True)
    assert not runner.refused("sudo ip link set eth0 up\nsysctl -w net.ipv4.ip_forward=1\nping -c1 10.0.0.1 2>/dev/null", net=True)


def test_a_failing_command_in_the_middle_is_reported(tmp_path):
    p = tmp_path / "x.md"
    p.write_text("```bash\ncat nothing.txt\necho fine\n```\n```output\n```\n")
    assert "fails" in runner.run_doc(str(p), write=True)[0][0][1]


def test_output_seen_before_is_folded():
    part = lambda code, out: f"```python file=a.py\n{code}\n```\n```output\n{out}\n```\n\n"
    h = build.doc_html(parse("x", part("print(1)", "1") + part("print(2)", "1\n2") + part("a", "1\n2\n3\n4\n5") + part("b", "1\n2\n3\n4\n5\n6")))
    assert '<span class="old">1</span>\n2<' in h and "(5 lines as before)" in h and h.count('class="old"') == 3


def test_a_diagram_in_one_line():
    r = draw.render("flow", "caption: How a program runs\nRead -> Is it valid? -> Run : yes")
    assert [b[0] for b in r["canvas"].boxes] == ["Read", "Is it valid?", "Run"] and r["alt"] == "How a program runs" and "box ask" in r["svg"]


def test_a_tree_from_indentation():
    c = draw.render("tree", "caption: x\nx < 5?\n  (yes) small\n  (no) *large\n    larger")["canvas"]
    assert len(c.boxes) == 4 and len(c.lines) == 3
    with pytest.raises(draw.DrawError):
        draw.render("tree", "caption: x\na\nb")


@pytest.mark.parametrize("d", ["down", "right"])
def test_loops_and_records_stay_clear(d):
    c = draw.render("flow", f"caption: x\ndir: {d}\nIdle -> Idle : tick again\nIdle -> Busy : start\nBusy -> Busy : work\nBusy -> Idle : stop\nu: User || id | name | a long field name\nBusy -> u")["canvas"]
    for a, b in itertools.combinations(c.boxes, 2):
        assert not overlaps(a, b)
    for s, x, y, w, fs in c.texts:
        for box in c.boxes:
            inside = box[1] <= x + 1 and x + w <= box[1] + box[3] + 1 and box[2] <= y and y + fs <= box[2] + box[4] + 4
            clear = x + w <= box[1] + 1 or x >= box[1] + box[3] - 1 or y + fs <= box[2] + 1 or y >= box[2] + box[4] - 1
            assert inside or clear, (s, box)


def test_wide_figures_refit_themselves():
    assert draw.render("flow", "caption: x\ndir: right\n" + " -> ".join(f"Step number {i}" for i in range(9)))["canvas"].size[0] <= draw.MAX_WIDTH
    assert draw.render("array", "caption: x\nuncut /24: 0 to 63 and more | 64 to 127 and more | 128 to 191 and more | 192 to 255 and more | the rest of it\nmark uncut /24 1: where 70 lies")["canvas"].size[0] <= draw.MAX_WIDTH


def test_grid_and_timeline():
    assert len(draw.render("grid", "caption: x\ncols: a | b\na: 0 | 1\nb: 1 | 0\nmark: 0,1")["canvas"].boxes) == 4
    assert len(draw.render("timeline", "caption: x\n1981 : IPv4 is fixed\n*1993 : CIDR replaces classes")["canvas"].boxes) == 2


def test_a_tree_box_may_hold_a_star():
    c = draw.render("tree", "caption: x\n+\n  *\n    2\n  *4")["canvas"]
    assert [t[0] for t in c.texts] == ["+", "*", "2", "4"]


@pytest.mark.parametrize("d", ["down", "right"])
def test_arrows_end_on_their_boxes(d):
    c = draw.render("flow", f"caption: x\ndir: {d}\nIdle -> Idle : tick\nIdle -> Busy : start\nBusy -> Busy : work\nBusy -> Idle : stop")["canvas"]
    at = {b[0]: b[1:] for b in c.boxes}
    for (a, b), pts in c.lines:
        for name, (x, y) in ((a, pts[0]), (b, pts[-1])):
            bx, by, w, h = at[name]
            assert bx - 1 <= x <= bx + w + 1 and by - 1 <= y <= by + h + 1, (a, b, name)
            corner = min(abs(x - bx), abs(x - bx - w)) < 4 and min(abs(y - by), abs(y - by - h)) < 4
            assert not corner, (a, b)


def test_what_the_reader_types_is_shown_and_marked(tmp_path):
    import widgets
    p = tmp_path / "t.md"
    ask = 'p = input("Price: ")\nprint(float(p) * 2)\n'
    p.write_text(f"```python typed=\"12.50\"\n{ask}```\n```output\n```\n")
    assert runner.run_doc(str(p), write=True) == ([], 1)
    d = parse(str(p))
    assert d.fences[1].body == "Price: 12.50\n25.0\n"
    build.fold_repeats(d)
    assert "Price: <kbd>12.50</kbd>\n25.0" in build.fence_html(d.fences[1]) and "underlined" in build.fence_html(d.fences[1])
    p.write_text(f"```python\n{ask}```\n")
    assert "asks for input" in runner.run_doc(str(p))[0][0][1]
    assert "<kbd>3</kbd>" in widgets.trace(ask, 1, str, lambda c: c.splitlines(), typed=["3"])


def test_a_data_file_lies_beside_the_program(tmp_path):
    p = tmp_path / "t.md"
    p.write_text("```text file=bank.csv\na,1\n```\n```python\nprint(open('bank.csv').read().strip())\n```\n```output\n```\n")
    assert runner.run_doc(str(p), write=True) == ([], 1) and parse(str(p)).fences[2].body == "a,1\n"


def test_two_names_for_one_list_are_drawn_as_one_list(tmp_path):
    see = lambda code, note="": widgets.trace(code + (f"---\n{note}\n" if note else ""), 1, str, lambda c: c.splitlines())
    h = see("a = [1, 2]\nb = a\nb.append(3)\n")
    last = h.split('class="mem"')[-1].split("</svg>")[0]
    assert "a leads to list 1; b leads to list 1; list 1 holds 1, 2, 3" in last and last.count(">list<") == 1
    assert "list 2" in see("a = [1, 2]\nb = a\nb = a.copy()\n").split('class="mem"')[-1]
    assert 'class="mem"' not in see("a = [1, 2]\nb = 3\n") and 'class="mem"' in see("a = [1, 2]\n", "memory: on")
    inner = see("def add(xs):\n    xs.append(1)\n\nweek = []\nadd(week)\n")
    assert "in add" in inner and "week leads to list 1; xs leads to list 1" in inner


def test_teachers_are_found_and_only_text_is_saved(tmp_path):
    import teachers
    web = {"/api/search?q=wireshark&limit=8": {"skills": [{"id": "a/b/shark", "installs": 12}, {"id": "c/d/net", "installs": 90}]},
           "/api/download/a/b/shark": {"files": [{"path": "SKILL.md", "contents": "look"}, {"path": "scripts/x.sh", "contents": "bad"}, {"path": "../../out.md", "contents": "bad"}]}}
    text, code = teachers.run(["wireshark"], str(tmp_path), web.__getitem__)
    assert code == 0 and text.index("c/d/net") < text.index("a/b/shark")
    text, code = teachers.run(["--read", "a/b/shark"], str(tmp_path), web.__getitem__)
    assert code == 0 and [p.name for p in tmp_path.rglob("*") if p.is_file()] == ["SKILL.md"]

    def gone(path):
        raise OSError
    assert teachers.run(["x"], str(tmp_path), gone)[1] == 3


def test_a_box_may_not_stand_in_a_group_it_does_not_belong_to():
    text = "alt: an office\ndir: right\na: A\nb: B\nc: C\na -> b\nb -> c\ngroup Office: a, c"
    with pytest.raises(draw.DrawError, match="without belonging"):
        draw.render("flow", text)


def test_a_colon_in_a_box_name_cannot_tear_a_figure_apart():
    import draw
    with pytest.raises(draw.DrawError, match="became two boxes"):
        draw.render("tree", "caption: heap\nat 0: 1 -> at 1: 1\nat 1: 1 -> at 3: 3")
    draw.render("flow", "caption: fine\nLook up amount: 14.0 -> Work out -> Tie it")
    draw.render("flow", "caption: fine\nA -> B : yes\nB -> C : no")
