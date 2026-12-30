"""The app beside the page: palette, notices, revision, map, progress. Made-up books and a clock that is set by hand, in a real browser."""
import json, os, re, shutil, subprocess
import pytest
pw = pytest.importorskip("playwright.sync_api")
from build import build_book, build_library, chromium, site
from book import Book
from states import CASES, DAY, NOON, ZONE, A0, B0, B1, C, E1, ONE, THREE, TWO, at, entries, learn
HERE = os.path.dirname(os.path.abspath(__file__))
SCREEN = {"viewport": {"width": 1280, "height": 860}}
PHONE = {"viewport": {"width": 390, "height": 844}, "is_mobile": True, "has_touch": True}
DATA = re.compile(r'(<script type="application/json" id="data">)(.*?)(</script>)', re.S)


@pytest.fixture(scope="module")
def lib(tmp_path_factory):
    d = tmp_path_factory.mktemp("app")
    shutil.copytree(os.path.join(HERE, "library/books"), d / "books", ignore=shutil.ignore_patterns("*.pdf", "index.html"))
    build_book(Book(str(d / "books/demo")))
    build_library(str(d))
    for p in (d / "index.html", d / "books/demo/index.html"):  # the same pages as they are without the app
        t = p.read_text(encoding="utf-8")
        bare = t.replace(site("app.js"), "").replace(site("app.css"), "")
        assert len(t) - len(bare) > 300_000
        (p.parent / "bare.html").write_text(bare, encoding="utf-8")
    return d


@pytest.fixture(scope="module")
def browser():
    with pw.sync_playwright() as p:
        b = p.chromium.launch(executable_path=chromium())
        yield b
        b.close()


def open_(browser, lib, path="index.html", log=None, when=NOON, data=None, size=SCREEN, ready="app", **kw):
    if data:
        t = (lib / path).read_text(encoding="utf-8")
        whole = json.loads(DATA.search(t)[2])
        whole["learn"] = data
        new = json.dumps(whole).replace("</", "<\\/")
        path = path.replace(".html", "-made.html")
        (lib / path).write_text(DATA.sub(lambda m: m[1] + new + m[3], t), encoding="utf-8")
    pg = browser.new_context(offline=True, timezone_id=ZONE, accept_downloads=True, **size, **kw).new_page()
    pg.set_default_timeout(5000)
    pg.faults = []
    pg.on("pageerror", lambda e: pg.faults.append(str(e)))
    pg.on("console", lambda m: m.type == "error" and pg.faults.append(m.text))
    pg.on("request", lambda r: r.url.startswith(("file:", "data:", "blob:")) or pg.faults.append("asks the network for " + r.url))
    pg.clock.install(time=when)
    if log is not None:
        pg.add_init_script(f"localStorage.getItem('us:log') || localStorage.setItem('us:log', {json.dumps(json.dumps(log))})")
    pg.goto(f"file://{lib}/{path}")
    pg.wait_for_function(f"document.documentElement.dataset.{ready}==='1'")
    return pg


stored = lambda pg: pg.evaluate("understudy.log.all()")
today = lambda pg: re.sub(r"\s+", " ", pg.locator(".u-today").inner_text())
minutes = lambda pg: pg.evaluate("document.querySelector('.u-big number-flow-react').getAttribute('aria-label') || document.querySelector('.u-big number-flow-react').shadowRoot.textContent")


def answer(pg, sure, r):
    pg.keyboard.press("s" if sure else " ")
    pg.locator(".u-card[data-side=back]").wait_for()
    pg.keyboard.press(str(r))


# ---- the file itself

def test_the_built_files_are_safe_inside_a_page():
    js, css = site("app.js"), site("app.css")
    assert not re.search(r"</script|<!--", js, re.I) and "</style" not in css and len(js) < 600_000
    names = re.findall(r"^\| (\S+) \|", open(os.path.join(HERE, "../app/NOTICES.md"), encoding="utf-8").read(), re.M)
    assert {"react", "react-dom", "cmdk", "sonner", "@base-ui/react", "@number-flow/react", "ts-fsrs"} <= set(names)


@pytest.mark.parametrize("size", [SCREEN, PHONE])
def test_a_book_page_is_the_same_until_something_is_opened(browser, lib, size):
    looks = []
    for path, ready in (("books/demo/index.html", "app"), ("books/demo/bare.html", "ready")):
        pg = open_(browser, lib, path + "#/01-one/1", size=size, ready=ready)
        pg.evaluate("Promise.all([...document.fonts].map((f) => f.load())).then(() => document.fonts.ready)")
        pg.clock.run_for(500)
        looks.append(pg.screenshot(full_page=True))
        assert pg.locator("#us-ui").count() == 0 and pg.faults == []
    assert looks[0] == looks[1]


def test_without_the_app_the_page_searches_by_itself(browser, lib):
    pg = open_(browser, lib, "books/demo/bare.html#/01-one/1", ready="ready")
    pg.keyboard.press("/")
    pg.keyboard.type("cable")
    assert "Figures and players" in pg.locator(".hits").inner_text()
    pg = open_(browser, lib, "books/demo/bare.html#/01-one/1", ready="ready", size=PHONE)
    pg.locator("[data-dock=find]").click()
    pg.locator(".find input").fill("cable")
    pg.locator(".hits a").first.click()
    assert not pg.locator(".find").is_visible()


def test_an_app_that_breaks_leaves_the_page_whole(browser, lib):
    pg = open_(browser, lib, "books/demo/index.html", data={**learn(), "cards": None}, ready="ready")
    pg.keyboard.press("/")
    pg.keyboard.type("cable")
    assert "Figures and players" in pg.locator(".hits").inner_text()


# ---- the palette

def test_palette_opens_by_every_door_and_gives_the_focus_back(browser, lib):
    pg = open_(browser, lib, "books/demo/index.html#/01-one/1")
    win = pg.locator(".u-win")
    pg.locator(".menu, [data-print]").last.focus()
    for key in ("Control+k", "Meta+k", "/"):
        pg.keyboard.press(key)
        assert win.is_visible() and pg.evaluate("document.activeElement.matches('.u-ask input')"), key
        assert pg.evaluate("getComputedStyle(document.querySelector('.u-win')).transitionDuration") == "0s"
        pg.keyboard.press("Escape")
        win.wait_for(state="detached")
        assert pg.evaluate("document.activeElement.matches('[data-print]')"), key
    pg.locator(".find input").click()
    assert win.is_visible() and not pg.locator(".hits").is_visible()
    for _ in range(4):
        pg.keyboard.press("Tab")
        assert pg.evaluate("!!document.activeElement.closest('.u-win')")
    pg.keyboard.press("Control+k")
    win.wait_for(state="detached")
    pg.locator(".find input").focus()  # reached with Tab: what is typed goes on in the palette
    pg.keyboard.type("cable")
    assert pg.locator(".u-ask input").input_value() == "cable" and "Figures and players" in pg.locator(".u-list").inner_text() and pg.faults == []


def test_palette_ranks_titles_then_words_in_the_text(browser, lib):
    pg = open_(browser, lib, "books/demo/index.html", data=learn())
    pg.keyboard.press("/")
    pg.keyboard.type("figures")
    assert pg.locator(".u-row").first.inner_text().startswith("Figures and players")
    pg.keyboard.press("Control+a")
    pg.keyboard.type("cable")
    assert pg.locator("[cmdk-group-heading]").all_inner_texts() == ["In the text"] and pg.locator(".u-found mark").first.inner_text().lower() == "cable"
    pg.keyboard.press("Enter")
    pg.wait_for_function("location.hash.startsWith('#/01-one/')")
    pg.locator(".u-win").wait_for(state="detached")
    pg = open_(browser, lib, data=learn())
    pg.keyboard.press("/")
    pg.keyboard.type("slope")
    names = [x.split("\n")[0] for x in pg.locator(".u-row").all_inner_texts()]
    assert names == ["slope", "steep slope", "downslope", "Slopes </script> x", "How a slope grows", "Downslope and up"]  # whole title, later word, middle; then the sections: start, later word, middle
    pg.keyboard.press("ArrowUp")  # it goes round
    assert pg.locator(".u-row[data-selected=true]").inner_text().startswith("Downslope and up")
    pg.keyboard.press("Control+a")
    pg.keyboard.type("qqq")
    assert "Nothing found" in pg.locator(".u-list").inner_text() and pg.faults == []


def test_ask_claude_copies_the_passage_and_a_question(browser, lib):
    pg = open_(browser, lib, "books/demo/index.html#/01-one/1")
    pg.evaluate("Object.defineProperty(navigator, 'clipboard', {value: {writeText: (t) => { window.got = t; return Promise.resolve(); }}})")
    ask = lambda: (pg.keyboard.press("Control+k"), pg.keyboard.type("ask claude"), pg.keyboard.press("Enter"), pg.locator(".u-toast").last.wait_for(), pg.evaluate("window.got"))[-1]
    said = ask()
    assert '"Figures and players"' in said and "books/demo/chapters/01-one/01-engines.md" in said and "three short questions" in said
    words = pg.evaluate("(() => { const p = document.querySelector('article:not([hidden]) p:not(.crumb)'), r = document.createRange(); r.selectNodeContents(p); getSelection().removeAllRanges(); getSelection().addRange(r); return getSelection().toString().trim(); })()")
    said = ask()
    assert "> " + words.split("\n")[0] in said and "explain it in plain words" in said and pg.faults == []


def test_an_idea_leads_to_its_definition(browser, lib):
    pg = open_(browser, lib, "books/demo/index.html#/02-two/1")
    pg.keyboard.press("/")
    pg.keyboard.type("slope")
    pg.keyboard.press("Enter")
    pg.wait_for_function("(() => { const d = document.querySelector('article:not([hidden]) #t-slope'); if (!d) return false; const y = d.getBoundingClientRect().top; return y >= 0 && y < 300; })()")
    pg.locator(".u-win").wait_for(state="detached")
    assert pg.evaluate("location.hash") == "#/01-one/1" and pg.faults == []


# ---- notices

def test_a_notice_can_be_undone_also_over_an_open_window(browser, lib):
    pg = open_(browser, lib, "books/demo/index.html#/01-one/1")
    pg.evaluate("understudy.toast('Noted.', {undo: () => { window.undone = (window.undone || 0) + 1; }})")
    pg.locator(".u-toast button").click()
    assert pg.evaluate("window.undone") == 1
    pg.keyboard.press("Control+k")
    pg.evaluate("understudy.toast('Noted again.', {undo: () => { window.undone++; }})")
    pg.clock.run_for(400)
    pg.locator(".u-toast", has_text="again").locator("button").click()
    assert pg.evaluate("window.undone") == 2 and pg.locator(".u-win").is_visible()
    pg.mouse.move(5, 5)  # it waits as long as a pointer rests on it
    pg.evaluate("understudy.toast('Goes by itself.')")
    pg.clock.run_for(9000)
    assert pg.locator(".u-toast").count() == 0 and pg.faults == []


# ---- revision

def test_first_visit_says_what_to_do_first(browser, lib):
    pg = open_(browser, lib, data=learn())
    assert "Start here" in today(pg) and "Read the first section" in today(pg)
    assert pg.locator(".u-start a").get_attribute("href") == "books/demo/index.html#/01-one/1"
    assert pg.evaluate("document.querySelector('.u-today').getBoundingClientRect().bottom < document.querySelector('.covers').getBoundingClientRect().top")


def test_a_whole_session_by_keyboard(browser, lib):
    pg = open_(browser, lib, data=learn(), log=entries((0.1, "read", ONE)))
    assert "8 cards" in today(pg) and "2" in minutes(pg)  # 12 core cards of a read section, at most 8 new a day, 12 seconds each
    pg.get_by_role("button", name="Start").click()
    assert pg.locator(".u-front").inner_text() == "Question a0?" and pg.locator(".u-back-side").count() == 0
    pg.clock.run_for(5000)
    pg.keyboard.press("s")
    assert pg.locator(".u-back-side").inner_text() == "Answer a0."
    assert [" ".join(re.findall("[A-Za-z]+", t)) for t in pg.locator(".u-three button").all_inner_texts()] == ["Forgot tomorrow", "Hard Thursday", "Knew it Friday"]  # FSRS-6: 1, 2 and 3 days for a new card
    pg.keyboard.press("1")
    assert "You were sure, so it comes back tomorrow." in pg.locator(".u-undo").inner_text()
    answer(pg, False, 1)
    answer(pg, False, 2)
    answer(pg, True, 3)
    pg.keyboard.press("u")  # that was a slip
    assert pg.locator(".u-front").inner_text() == "Question a3?" and pg.locator(".u-card").get_attribute("data-side") == "front"
    for _ in range(5):
        answer(pg, False, 3)
    end = pg.locator(".u-end").inner_text()
    assert "Done." in end and "Next: tomorrow, 6 cards." in end and re.sub(r"\s+", " ", pg.locator(".u-tally").inner_text()) == "5 knew it 1 hard 2 forgot"  # two forgotten, four still new
    log = [x for x in stored(pg) if x["k"] != "read"]
    assert [(x["k"], x["ref"][-2:], x.get("r"), x.get("s")) for x in log[:4]] == [("card", "a0", 1, True), ("card", "a1", 1, False), ("card", "a2", 2, False), ("card", "a3", 3, True)]
    assert log[4]["k"] == "undo" and log[4]["ref"] == log[3]["i"] and len(log) == 10 and 5000 <= log[0]["ms"] < 6000 and log[0]["t"] >= NOON
    pg.keyboard.press("Escape")
    pg.locator(".u-win").wait_for(state="detached")
    assert "Done" in today(pg) and "Next: tomorrow, 6 cards." in today(pg) and pg.evaluate("document.activeElement === document.body || !!document.activeElement.closest('.u-today')")
    pg.clock.set_fixed_time(at("2026-12-30T07:00"))  # less than a day later, but tomorrow
    pg.reload()
    pg.wait_for_function("document.documentElement.dataset.app==='1'")
    assert "6 cards" in today(pg) and pg.faults == []


def test_sure_but_wrong_comes_back_tomorrow_whatever_was_known(browser, lib):
    log = entries((90, "read", ONE), (74, "card", C("a", 0), 3), (71, "card", C("a", 0), 3), (57, "card", C("a", 0), 3), *((1, "card", C("a", i), 3) for i in range(1, 12)))  # 3, 14 and 57 days: due today
    for key, forgot in ((" ", "Friday"), ("s", "tomorrow")):
        pg = open_(browser, lib, data=learn(), log=log)
        assert "1 card" in today(pg)
        pg.get_by_role("button", name="Start").click()
        pg.keyboard.press(key)
        assert forgot in pg.locator(".u-three button").first.inner_text()


def test_ten_minutes_with_one_problem_at_most(browser, lib):
    known = [(30, "card", C("a", i), 3) for i in range(80)]
    pg = open_(browser, lib, data=learn(80), log=entries((40, "read", ONE), *known))
    assert "50 cards" in today(pg) and "10" in minutes(pg) and "problem" not in today(pg)  # 600 seconds at 12 each
    tried = [(9, "task", "demo/01-one/e1", 3), (9, "task", "demo/01-one/e3", 1)]
    pg = open_(browser, lib, data=learn(80), log=entries((40, "read", ONE), *known, *tried))
    assert "35 cards and 1 problem" in today(pg)  # three minutes of the ten
    # a problem not solved returns the next day; the question of its kind that was seen longest ago is served
    pg = open_(browser, lib, data=learn(1), log=entries((9, "read", ONE), (0.2, "card", C("a", 0), 3), (1, "task", "demo/01-one/e1", 1)))
    assert "1 problem" in today(pg)
    pg.get_by_role("button", name="Start").click()
    assert "Problem e2" in pg.locator(".u-card").inner_text()
    pg.get_by_role("button", name="Not now").click()
    assert "Another time." in pg.locator(".u-end").inner_text() and "tomorrow, one problem" in pg.locator(".u-end").inner_text()
    pg = open_(browser, lib, data=learn(1), log=entries((9, "read", ONE), (0.2, "card", C("a", 0), 3), (1, "task", "demo/01-one/e1", 1), (0.1, "task", "demo/01-one/e2", 3)))
    assert "problem" not in today(pg).split("Next")[0]


def test_only_core_cards_of_sections_already_read(browser, lib):
    pg = open_(browser, lib, data=learn(2), log=entries((1, "read", ONE)))
    assert "2 cards" in today(pg)  # not the third, which is no core card, and none of the unread sections
    pg = open_(browser, lib, data=learn(2), log=entries((1, "read", ONE), (0.5, "read", THREE)))
    assert "3 cards" in today(pg)


# ---- the map

@pytest.mark.parametrize("rows, stability, state", CASES)
def test_state_of_an_idea(browser, lib, tmp_path, rows, stability, state):
    pg = open_(browser, lib, data=learn(), log=entries(*rows))
    pg.evaluate("understudy.open('map')")
    one = pg.locator("[data-idea='demo/a']")
    assert one.locator("small").inner_text() == state and one.get_attribute("data-s") == state.replace(" ", "-")
    pg.evaluate("understudy.open('progress')")  # and the file it saves holds the numbers that 'us reader' is tried with: test_reader.py
    with pg.expect_download() as d:
        pg.get_by_role("button", name="Save progress").click()
    d.value.save_as(tmp_path / "p.json")
    memory = json.loads((tmp_path / "p.json").read_text())["memory"]
    assert {r: m["s"] for r, m in memory.items() if "/c-" in r} == pytest.approx(stability, abs=1e-3)


@pytest.mark.parametrize("size", [SCREEN, PHONE])
def test_map_shows_needs_and_offers_the_fading_ones(browser, lib, size):
    pg = open_(browser, lib, data=learn(), log=entries((30, "read", ONE), (30, "read", TWO), (20, "card", B0, 3), (20, "card", B1, 1), (1, "card", A0, 3)), size=size)
    pg.get_by_role("button", name="My map").click()
    fills = pg.evaluate("[...document.querySelectorAll('.u-legend .u-state')].map(e => { const s = getComputedStyle(e); return s.backgroundColor + s.backgroundImage + s.borderStyle; })")
    assert len(set(fills)) == 5 and "1 fading" in pg.locator(".u-legend").inner_text()
    pg.locator("[data-idea='demo/b']").click()
    about = pg.locator(".u-about")
    assert "The meaning of downslope." in about.inner_text() and "slope" in about.locator(".u-needs").inner_text() and pg.locator("[data-idea='demo/a']").get_attribute("data-need") == "true"
    assert about.get_by_role("button", name="Read").is_visible()
    if size is SCREEN:
        pg.locator("[data-idea='demo/b']").focus()
        pg.keyboard.press("ArrowRight")
        assert pg.evaluate("document.activeElement.dataset.idea") == "demo/c"
    pg.get_by_role("button", name=re.compile("^Revise (the|1) fading")).click()
    assert pg.locator(".u-title").inner_text() == "Fading ideas" and pg.locator(".u-front").inner_text() == "Question b1?"  # the weaker one first
    assert pg.faults == []


# ---- progress

def test_save_and_load(browser, lib, tmp_path):
    log = entries((9, "read", ONE), (3, "card", A0, 3), (2, "task", E1, 3), (1, "card", C("a", 1), 1))
    pg = open_(browser, lib, data=learn(), log=log)
    pg.get_by_role("button", name="Save or load progress").click()
    assert "lives in this browser" in pg.locator(".u-progress").inner_text() and "never" in pg.locator(".u-facts").inner_text()
    with pg.expect_download() as d:
        pg.get_by_role("button", name="Save progress").click()
    assert d.value.suggested_filename == "understudy-progress.json"
    d.value.save_as(tmp_path / "p.json")
    f = json.loads((tmp_path / "p.json").read_text())
    assert f["understudy"] == 1 and NOON <= f["saved"] < NOON + 60 and [x["i"] for x in f["log"]] == ["n0", "n1", "n2", "n3"]
    m = f["memory"]
    assert set(m) == {A0, C("a", 1), E1} and m[A0] == {"s": 2.3065, "d": 2.1181, "due": at("2026-12-29T00:00"), "last": NOON - 3 * DAY} and m[C("a", 1)]["s"] == 0.212
    assert "today" in pg.locator(".u-facts").inner_text()
    # another device, which knows something of its own
    pg = open_(browser, lib, data=learn(), log=[{"i": "own", "t": NOON - 60, "k": "card", "ref": C("a", 2), "r": 3}])

    def load(path):
        with pg.expect_file_chooser() as c:
            pg.get_by_role("button", name="Load progress").click()
        c.value.set_files(path)
        pg.locator(".u-toast").first.wait_for()
    pg.evaluate("understudy.open('progress')")
    load(tmp_path / "p.json")
    pg.locator(".u-toast", has_text="4 new entries").wait_for()
    assert [x["i"] for x in stored(pg)] == ["n0", "n1", "n2", "n3", "own"]
    load(tmp_path / "p.json")
    pg.locator(".u-toast", has_text="here already").wait_for()
    assert len(stored(pg)) == 5
    (tmp_path / "bad.json").write_text('{"something": "else"}')
    load(tmp_path / "bad.json")
    pg.locator(".u-toast", has_text="not a progress file").wait_for()
    assert len(stored(pg)) == 5 and pg.faults == []


def test_the_way_to_the_shelf_carries_what_is_new(browser, lib):
    log = entries((3, "read", ONE), (1, "card", A0, 2))
    pg = open_(browser, lib, "books/demo/index.html", log=log)
    pg.evaluate("document.querySelector('.brand').addEventListener('click', (e) => e.preventDefault())")
    pg.locator(".brand").click()
    href = pg.locator(".brand").evaluate("(a) => a.href")
    assert "/index.html#log=" in href
    pg = open_(browser, lib, "index.html" + href[href.index("#"):])  # a browser that has never seen the book
    assert stored(pg) == log and "#" not in pg.url and pg.faults == []


def test_a_gentle_word_after_seven_days_without_a_save(browser, lib):
    days = lambda n: entries((n, "read", ONE), *((n - 1 - i, "card", C("a", i), 3) for i in range(n - 1)))
    assert "Save it now" not in today(open_(browser, lib, data=learn(), log=days(6)))
    pg = open_(browser, lib, data=learn(), log=days(7))
    assert "7 days" in today(pg) and pg.locator(".u-toast").count() == 0
    with pg.expect_download():
        pg.get_by_role("button", name="Save it now").click()
    pg.wait_for_function("!document.querySelector('.u-note')")


# ---- the Back button of a phone

def test_back_closes_a_sheet_and_leaves_the_page(browser, lib):
    pg = open_(browser, lib, "books/demo/index.html#/02-two/1", size=PHONE)
    pg.evaluate("location.hash = '/01-one/1'")
    pg.wait_for_function("document.querySelector('.here').textContent.includes('Figures')")
    pg.evaluate("scrollTo(0, 900)")
    where = lambda: pg.evaluate("[location.hash, Math.round(scrollY), !!document.querySelector('.u-win'), !!history.state]")
    here, n = ["#/01-one/1", 900, False, False], pg.evaluate("history.length")
    quiet = lambda: (pg.locator(".u-win").wait_for(state="detached"), pg.wait_for_function("!history.state"), pg.wait_for_timeout(80))
    for view in ("palette", "map"):  # by Back, with one entry for the sheet
        pg.evaluate(f"understudy.open('{view}')")
        assert pg.evaluate("history.length") == n + 1 and where()[2:] == [True, True]
        pg.evaluate("history.back()")
        quiet()
        assert where() == here
    pg.evaluate("understudy.open('palette'); understudy.open('map')")  # from one sheet to the next it is still one
    assert pg.evaluate("history.length") == n + 1
    pg.get_by_role("button", name="Close").click()
    quiet()
    assert where() == here
    pg.evaluate("understudy.open('map')")  # closed and opened again before the browser has gone back
    pg.evaluate("document.querySelector('.u-shut').click(); understudy.open('progress')")
    pg.wait_for_timeout(150)
    assert where()[2:] == [True, True] and pg.locator(".u-title").inner_text() == "Your progress"
    pg.evaluate("history.back()")
    quiet()
    assert where() == here
    pg.evaluate("history.forward()")  # there is nothing to go forward to
    pg.wait_for_timeout(150)
    assert where() == here
    pg.evaluate("history.back()")  # and no dead entry: one step leads to the page before
    pg.wait_for_function("location.hash === '#/02-two/1' && document.querySelector('.here').textContent.includes('Another')")
    assert pg.faults == []


def test_a_sheet_that_leads_on_gives_its_place_to_the_new_page(browser, lib):
    pg = open_(browser, lib, "books/demo/index.html#/01-one/1", size=PHONE)
    pg.evaluate("scrollTo(0, 900)")
    pg.locator("[data-dock=find]").evaluate("(e) => e.click()")
    pg.keyboard.type("another")
    pg.locator(".u-row").first.click()
    pg.wait_for_function("location.hash === '#/02-two/1' && document.querySelector('.here').textContent.includes('Another')")
    pg.locator(".u-win").wait_for(state="detached")
    pg.evaluate("history.back()")
    pg.wait_for_function("location.hash === '#/01-one/1' && document.querySelector('.here').textContent.includes('Figures')")
    pg.locator(".u-win").wait_for(state="detached")
    pg.locator("[data-dock=find]").evaluate("(e) => e.click()")  # an idea of the very page one is on: to its definition, and the entry is gone
    pg.keyboard.type("slope")
    pg.locator(".u-row").first.click()
    pg.wait_for_function("(() => { const y = document.querySelector('article:not([hidden]) #t-slope').getBoundingClientRect().top; return !history.state && y >= 0 && y < 200; })()")
    pg.wait_for_timeout(100)
    assert pg.evaluate("document.querySelector('article:not([hidden]) #t-slope').getBoundingClientRect().top") < 200
    pg.evaluate("understudy.open('map')")
    pg.reload()
    pg.wait_for_function("document.documentElement.dataset.app==='1' && !history.state")
    assert pg.locator(".u-win").count() == 0 and pg.evaluate("history.state") is None and pg.faults == []


def test_a_desk_keeps_its_history(browser, lib):
    pg = open_(browser, lib, "books/demo/index.html#/01-one/1")
    n = pg.evaluate("history.length")
    pg.evaluate("understudy.open('map')")
    assert pg.evaluate("[history.length, history.state]") == [n, None]


# ---- formulas

@pytest.mark.parametrize("path", ["index.html", "books/demo/index.html"])
def test_formulas_are_set_on_cards_and_ideas(browser, lib, path):
    pg = open_(browser, lib, path, log=entries((1, "read", ONE)))
    pg.evaluate("understudy.open('revise')")
    pg.keyboard.press(" ")
    assert pg.locator(".u-back-side .tex .katex").count() == 1
    pg.evaluate("understudy.open('map')")
    pg.locator("[data-idea='demo/slope']").click()
    assert pg.locator(".u-about .tex .katex").count() == 2 and pg.locator("#us-ui .katex-error").count() == 0 and pg.faults == []


def test_a_library_without_formulas_does_not_carry_katex(lib, monkeypatch):
    import build
    seen = []
    monkeypatch.setattr(build, "page", lambda *a, maths=False, **k: seen.append(maths) or "")
    monkeypatch.setattr(build, "open", lambda *a, **k: open(os.devnull, "w"), raising=False)
    build.build_library(str(lib))
    monkeypatch.setattr(build.learn, "of_books", lambda *a, **k: learn())
    build.build_library(str(lib))
    assert seen == [True, False]


# ---- all screens, both sizes

@pytest.mark.parametrize("size", [SCREEN, PHONE])
@pytest.mark.parametrize("path", ["index.html", "books/demo/index.html"])
def test_every_screen_fits_and_has_a_name(browser, lib, size, path):
    pg = open_(browser, lib, path, data=learn(), log=entries((30, "read", ONE), (30, "read", TWO), (20, "card", B0, 1)), size=size, reduced_motion="reduce")
    for view in ("palette", "revise", "map", "progress"):
        pg.evaluate(f"understudy.open('{view}')")
        assert pg.get_by_role("dialog").count() == 1 and pg.evaluate("(() => { const d = document.querySelector('[role=dialog]'); return document.getElementById(d.getAttribute('aria-labelledby')).textContent.length > 3 && d.contains(document.activeElement); })()"), view
        assert pg.evaluate("document.documentElement.scrollWidth - innerWidth") <= 0
        if view == "revise":
            pg.keyboard.press(" ")
            assert pg.evaluate("getComputedStyle(document.querySelector('.u-card')).animationName") == "none"
        flat = pg.evaluate("""() => [...document.querySelectorAll('#us-ui *, .u-today, .u-today *')].filter(e => e.getClientRects().length && /[1-9]\\d*px [1-9]\\d*px 0px/.test(getComputedStyle(e).boxShadow) && !e.matches('button,a')).map(e => e.className)""")
        assert flat == []
        if size is PHONE:
            r = pg.locator(".u-win").bounding_box()
            assert (r["x"], r["y"], r["width"], r["height"]) == (0, 0, 390, 844)
            small = pg.evaluate("() => [...document.querySelectorAll('#us-ui :is(button,input,.u-row), .u-today :is(button,a)')].filter(e => e.getClientRects().length && e.getBoundingClientRect().height < 44).map(e => e.outerHTML.slice(0, 90))")
            assert small == [], view
    pg.keyboard.press("Escape")
    pg.locator(".u-win").wait_for(state="detached")
    assert pg.evaluate("getComputedStyle(document.body).overflow") == "visible" and pg.faults == []


def test_nothing_of_the_app_on_paper(browser, lib, tmp_path):
    def words(path, ready, act=None):
        pg = open_(browser, lib, path, ready=ready, log=entries((1, "read", ONE)))
        if act:
            pg.evaluate(act)
        pg.pdf(path=tmp_path / "x.pdf", prefer_css_page_size=True)
        return subprocess.run(["pdftotext", "-layout", str(tmp_path / "x.pdf"), "-"], capture_output=True, text=True).stdout
    for p in ("", "books/demo/"):
        bare = words(p + "bare.html", "ready")
        assert len(bare) > 100 and words(p + "index.html", "app") == bare
        assert words(p + "index.html", "app", "understudy.open('map'); understudy.toast('Noted.')") == bare
