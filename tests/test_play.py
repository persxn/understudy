"""Live graphs and films. The simulators are checked against cases worked out by hand."""
import itertools, math, random, subprocess, os
import pytest
pw = pytest.importorskip("playwright.sync_api")
import build, play, plot, scene, widgets
from draw import DrawError
from films import page

md = str


@pytest.fixture(scope="module")
def pg():
    with pw.sync_playwright() as p:
        yield page(p)


def test_formulas_mean_the_same_in_both_languages(pg):
    texts = ["-x**2", "x % 3", "-x % 3", "2**-x", "x - (y - 2)", "x / y / 2", "1 < x < 3", "x if x > y else -y", "abs(-x)**0.5", "max(x, y, 2) - min(x, y)", "log(abs(x) + 1, 2)", "-x**2**0.5", "floor(x) + ceil(y)", "2*pi*x"]
    r = random.Random(1)
    rows = [(t, r.uniform(-4, 4), r.uniform(.5, 4)) for t in texts for _ in range(8)]
    got = pg.evaluate("(rows) => rows.map(([js, x, y]) => { const v = Play.calc(js, {x, y}, []); return isFinite(v) ? v : null; })", [[plot.to_js(t), x, y] for t, x, y in rows])
    for (t, x, y), g in zip(rows, got):
        want = plot.formula(t, 1, ("x", "y"))(x, y)
        assert (want is None) == (g is None) and (want is None or math.isclose(want, g, abs_tol=1e-9)), (t, x, y, want, g)


GOOD = """
alt: a line
data: [[1, 2], [3, 5]]
inputs: {w: {value: 1, min: 0, max: 3, step: 0.1}}
show: [{name: loss, is: "mean((w*px - py)**2)", say: "How far off."}]
graphs: [{x: "a, 0..4", y: "b, 0..9", marks: [points, {line: w*x}]}]
moves: [{name: Step, set: {w: w + 0.1}}]
cases: [{name: Low, set: {w: 0}, say: Flat.}, {name: Ten steps, set: {w: 0.5}, run: Step, times: 10, say: Steep.}]
goals: [{do: "Get close.", when: "loss < 0.3", then: "Good."}]
"""


def test_a_good_play_passes_and_agrees_with_the_page(pg):
    h = play.render(GOOD, 1, md)
    pg.evaluate("(h) => { document.querySelector('main').innerHTML = h; Play.play(document.querySelector('.play')); }", h)
    assert pg.locator(".res output").inner_text() == "2.5"  # ((1-2)^2 + (3-5)^2) / 2
    for _ in range(7):
        pg.evaluate("document.querySelector('[data-move]').click()")
    assert "Good." in pg.locator(".goal").inner_text()
    pg.evaluate("document.querySelector('[data-reset]').click()")
    assert pg.locator(".res output").inner_text() == "2.5" and "Get close." in pg.locator(".goal").inner_text()


@pytest.mark.parametrize("old,new,words", [
    ("alt: a line", "", "alt"), ("w*x}", "w*z}", "unknown name 'z'"), ("w*x}", "w*px}", "only inside mean"), ("mean((w*px - py)**2)", "1/(w-1)", "no value at the start"), ("mean((w*px - py)**2)", "log(w) + 5", "no value when w = 0"),
    ("value: 1,", "value: 9,", "outside"), ("0..9", "0..4", "data points lie outside"), ("loss < 0.3", "loss < 0", "not reached"), ("loss < 0.3", "loss < 9", "already met"), ("{line: w*x}", "{line: w*x + 50}", "cannot be seen"),
    ("line: w", "lime: w", "no mark"), ("is:", "was:", "name, is and say"), ("run: Step", "run: Jump", "which is no move"), ("{w: 0}, say: Flat", "{w: 7}, say: Flat", "cannot be 7"), ("set: {w:", "set: {q:", "set: {INPUT"), ("w*x}", "w.real}", "not allowed")])
def test_faults_of_a_play_are_explained(old, new, words):
    assert old in GOOD
    with pytest.raises(DrawError) as e:
        play.render(GOOD.replace(old, new), 1, md)
    assert words in str(e.value)


CASES = [{"name": "a", "say": "x"}, {"name": "b", "say": "y"}]


def run(pg, kind, **p):
    d = scene.simulator(kind, {**p, "cases": CASES}, 1)
    return pg.evaluate("([k, p]) => { const r = Play.sim[k](p); return JSON.parse(JSON.stringify(r)); }", [kind, d["p"]])


def test_csma_by_hand(pg):
    """A at 0 and C at 10 start at 0 and 4. C hears A at 10. A hears C, which started at 4, at 14."""
    r = run(pg, "csma", stations={"A": 0, "C": 10}, ready={"A": 0, "C": 4}, frame=24, jam=3)
    first = [(s["id"], s["a"], s["b"], s["kind"]) for s in r["sig"][:4]]
    assert first == [("A", 0, 14, "frame"), ("C", 4, 10, "frame"), ("C", 10, 13, "jam"), ("A", 14, 17, "jam")]
    assert r["bad"] == 2 and r["tries"] >= 4


def test_csma_waits_when_it_can_hear(pg):
    r = run(pg, "csma", stations={"A": 0, "C": 10}, ready={"A": 0, "C": 12}, frame=24)
    assert [(s["id"], s["a"]) for s in r["sig"]] == [("A", 0), ("C", 34)] and r["bad"] == 0  # A's last bit passes C at 24 + 10


def test_a_short_frame_hides_the_collision(pg):
    r = run(pg, "csma", stations={"A": 0, "B": 5, "C": 10}, ready={"A": 0, "C": 1}, frame=6)
    assert r["bad"] == 2 and all(s["kind"] == "frame" for s in r["sig"]) and any("too short" in b["say"] for b in r["beats"])


def test_no_collision_goes_unseen_when_the_frame_is_long_enough(pg):
    for gap, luck in itertools.product(range(0, 10), range(1, 4)):  # 2 x 10 ticks there and back, plus 1
        r = run(pg, "csma", stations={"A": 0, "B": 4, "C": 10}, ready={"A": 0, "C": gap}, frame=21, luck=luck)
        assert not any("too short" in b["say"] for b in r["beats"]) and all(s["state"] in ("done", "quiet") for s in r["S"]), gap


def test_aloha_does_not_listen(pg):
    r = run(pg, "csma", mode="aloha", stations={"A": 0, "B": 5, "C": 10}, ready={"A": 0, "C": 12}, frame=24)
    assert r["sig"][1]["a"] == 12 and r["bad"] >= 2


def test_hidden_stations(pg):
    near = dict(mode="csma-ca", stations={"A": 0, "B": 4, "C": 8}, ready={"A": 0, "C": 9}, frame=20, to="B")
    hidden, heard = run(pg, "csma", reach=5, **near), run(pg, "csma", **near)
    assert hidden["bad"] >= 2 and heard["bad"] == 0
    assert hidden["sig"][1]["id"] == "C" and hidden["sig"][1]["a"] < 20  # C cannot hear A and starts during A's frame


def test_window_by_hand(pg):
    base = dict(packets=6, window=4, delay=4, timeout=10, lose="2")
    assert run(pg, "window", protocol="gbn", **base)["sent"] == 10  # 0 1 2 3 4 5, then 2 3 4 5
    assert run(pg, "window", protocol="sr", **base)["sent"] == 7    # only 2 goes twice
    r = run(pg, "window", protocol="stop", packets=3, window=4, delay=4, lose="none")
    assert r["sent"] == 3 and r["T"] == 24  # three round trips of 8


@pytest.mark.parametrize("protocol,lose,loseack,window", list(itertools.product(["gbn", "sr", "stop"], ["none", "0", "2", "5"], ["none", "0", "3", "5"], [1, 3, 6])))
def test_every_packet_arrives(pg, protocol, lose, loseack, window):
    r = run(pg, "window", protocol=protocol, lose=lose, loseack=loseack, window=window)
    assert r["beats"][-1]["say"].startswith("The last ACK") or "every packet is delivered" in r["beats"][-1]["say"]


@pytest.mark.parametrize("rule", ["fcfs", "sjf", "rr"])
def test_schedule_by_the_book(pg, rule):
    """P1 needs 24, P2 and P3 need 3: FCFS waits 0, 24, 27; shortest first 6, 0, 3; round robin with quantum 4 waits 6, 4, 7 (arriving in the order P1, P2, P3 at 0)."""
    r = run(pg, "schedule", rule=rule, quantum=4, jobs={"P1": [0, 24], "P2": [0, 3], "P3": [0, 3]})
    book = {"fcfs": (0, 24, 27), "sjf": (6, 0, 3), "rr": (6, 4, 7)}[rule]
    assert tuple(r["wait"][k] for k in ("P1", "P2", "P3")) == book


def test_shortest_time_left(pg):
    r = run(pg, "schedule", rule="srtf", jobs={"P1": [0, 8], "P2": [1, 4], "P3": [2, 9], "P4": [3, 5]})
    assert r["mean"] == 6.5  # (9 + 0 + 15 + 2) / 4


@pytest.mark.parametrize("by", ["bubble", "insertion", "selection", "quick"])
def test_sorting_sorts(pg, by):
    r = random.Random(by)
    for n in (2, 3, 6, 10):
        v = [r.randint(1, 20) for _ in range(n)]
        got = run(pg, "sort", by=by, values=v)
        assert got["sorted"] == sorted(v) and len(got["S"][-1]["done"]) == n
    if by == "bubble":
        assert run(pg, "sort", by=by, values=[3, 2, 1])["moves"] == 3


@pytest.mark.parametrize("kind,body,words", [("csma", "mode: token", "mode is one of"), ("csma", "change: [ready.Z]", "cannot change"), ("window", "window: 99", "from 1 to 8"), ("schedule", "jobs: {A: [0]}", "arrival"), ("sort", "values: [1]", "two to ten"), ("ring", "a: 1", "no scene 'ring'"),
    ("", "alt: x\nbase: 'a -- b'\nbeats: [{say: one}, {say: two, move: 'a-c: hi'}]", "no line joins"), ("", "alt: x\nbase: 'a -- b'\nbeats: [{say: one}, {move: 'a-b: hi'}]", "has no 'say'")])
def test_faults_of_a_scene_are_explained(kind, body, words):
    with pytest.raises(DrawError) as e:
        scene.render(kind, body, 1, md)
    assert words in str(e.value)


def test_the_picture_depends_only_on_the_moment(pg):
    pg.evaluate("(h) => { document.querySelector('main').innerHTML = h; Play.film(document.querySelector('.film')); }", scene.render("csma", "change: [frame]\ncases: [{name: a, say: b}, {name: c, set: {frame: 6}, at: 9, say: d}]", 1, md))
    look = "(t) => { const f = document.querySelector('.film'); f.film.seek(t); return f.querySelector('.scene').innerHTML; }"
    a = pg.evaluate(look, 30)
    pg.evaluate(look, 70)
    assert pg.evaluate(look, 30) == a and pg.evaluate(look, 31) != a


def test_gif(tmp_path):
    from PIL import Image
    f = tmp_path / "a.md"
    f.write_text("# T\n\n```scene\nalt: x\nbase: |\n  a: A\n  b: B\n  a -> b\nbeats: [{say: One goes., move: 'a-b: hi'}, {say: It is there., glow: [b]}]\n```\n")
    us = lambda *a: subprocess.run([os.path.join(os.path.dirname(__file__), "../us"), *a, str(f)], capture_output=True, text=True).stdout
    assert "a-film-1.gif" in us("gif")
    im = Image.open(tmp_path / "a-film-1.gif")
    assert im.n_frames > 8 and "One goes." in us("events")


def test_cases_are_buttons_here_and_pictures_on_paper(pg):
    h = play.render(GOOD, 1, md)
    pg.evaluate("(h) => { document.querySelector('main').innerHTML = h; Play.play(document.querySelector('.play')); }", h)
    pg.evaluate("document.querySelector('[data-case=\"0\"]').click()")
    assert pg.locator(".res output").inner_text() == "14.5" and pg.locator(".note-case").inner_text() == "Flat."  # (2^2 + 5^2) / 2
    pg.evaluate("(h) => { document.querySelector('main').innerHTML = h; Play.play(document.querySelector('.play'), true); }", h)
    t = pg.locator(".cases > li").all_inner_texts()
    assert len(t) == 2 and "14.5" in t[0] and "after 10 steps" in t[1] and "0.25" in t[1]  # w = 1.5: (0.5^2 + 0.5^2) / 2
    assert pg.locator("button, input").count() == 0
