"""Opens the built test book in a real browser."""
import os, shutil, subprocess
import pytest
pw = pytest.importorskip("playwright.sync_api")
from build import build_book, build_library, chromium
from book import Book
HERE = os.path.dirname(os.path.abspath(__file__))


@pytest.fixture(scope="module")
def lib(tmp_path_factory):
    d = tmp_path_factory.mktemp("lib")
    shutil.copytree(os.path.join(HERE, "library/books"), d / "books", ignore=shutil.ignore_patterns("*.pdf", "index.html"))
    build_book(Book(str(d / "books/demo")))
    build_library(str(d))
    return d


@pytest.fixture(scope="module")
def browser():
    with pw.sync_playwright() as p:
        b = p.chromium.launch(executable_path=chromium())
        yield b
        b.close()


def open_(browser, lib, path, **kw):
    pg = browser.new_context(offline=True, **kw).new_page()
    pg.set_default_timeout(5000)
    pg.faults = []
    pg.on("pageerror", lambda e: pg.faults.append(str(e)))
    pg.on("request", lambda r: r.url.startswith(("file:", "data:")) or pg.faults.append("asks the network for " + r.url))
    pg.goto(f"file://{lib}/{path}")
    pg.wait_for_function("document.documentElement.dataset.ready==='1'")
    return pg


PAGE = "books/demo/index.html#/01-one/1"


@pytest.mark.parametrize("path", ["index.html", "books/demo/index.html", "books/demo/index.html#/01-one", PAGE, "books/demo/index.html#/01-one/cheatsheet", "books/demo/index.html#/01-one/cards"])
def test_phone_offline(browser, lib, path):
    pg = open_(browser, lib, path, viewport={"width": 360, "height": 740})
    assert pg.evaluate("document.documentElement.scrollWidth - innerWidth") <= 0
    assert pg.evaluate("document.querySelectorAll('.katex-error').length") == 0 and pg.faults == []


@pytest.mark.parametrize("path", ["index.html", PAGE])
def test_only_one_look(browser, lib, path):
    looks = []
    for scheme in ("light", "dark"):
        pg = open_(browser, lib, path, color_scheme=scheme)
        pg.evaluate("localStorage.setItem('us:theme', 'dark')")
        pg.reload()
        pg.wait_for_function("document.documentElement.dataset.ready==='1'")
        pg.evaluate("Promise.all([...document.fonts].map((f) => f.load())).then(() => document.fonts.ready).then(() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))))")
        looks.append(pg.screenshot())
        assert pg.locator("#theme").count() == 0
    assert looks[0] == looks[1]


def test_player_by_keyboard(browser, lib):
    pg = open_(browser, lib, PAGE)
    p = pg.locator(".derive")
    p.focus()
    pg.keyboard.press("ArrowRight")
    pg.keyboard.press("ArrowRight")
    assert "Step 3 of 4" in p.inner_text()
    p.get_by_text("All steps").click()
    assert p.locator(".frame:visible").count() == 4


def test_try_values(browser, lib):
    pg = open_(browser, lib, PAGE)
    f = pg.locator(".try").nth(0)
    f.locator("input").nth(1).fill("2")
    assert f.locator(".val").all_inner_texts() == ["2", "\u22128", "\u221232", "2.6"]
    s = pg.locator(".try").nth(1)
    s.locator("input").nth(1).fill("28")
    assert "192.168.10.79" in s.inner_text() and "255.255.255.240" in s.inner_text()
    s.locator("input").nth(0).fill("300.1.1.1")
    assert "four numbers" in s.inner_text()


def test_map_says_what_to_read_and_skip(browser, lib):
    pg = open_(browser, lib, "index.html")
    pg.locator(".node").nth(2).click()
    t = pg.locator(".pick").inner_text()
    assert "Read first Every engine on one page" in t and "You can skip A second road" in t
    assert pg.locator(".node.need").count() == 1


def test_answers_hidden_terms_open_and_search(browser, lib):
    pg = open_(browser, lib, PAGE)
    assert not pg.locator("details.ans div").first.is_visible()
    pg.locator(".term").first.hover()
    assert pg.locator(".tip").is_visible()
    pg.keyboard.press("/")
    pg.keyboard.type("cable")
    assert "Figures and players" in pg.locator(".u-list").inner_text()  # the page's own hits list, for a page without the app: test_app.py


@pytest.fixture(scope="module")
def pdfs(lib):
    subprocess.run([os.path.join(HERE, "../us"), "build", "demo", "--pdf"], cwd=lib, check=True, capture_output=True)
    return lib / "books/demo"


def words(p):
    return subprocess.run(["pdftotext", "-layout", str(p), "-"], capture_output=True, text=True).stdout


def test_pdfs(pdfs):
    book, answers, chapter = words(pdfs / "book.pdf"), words(pdfs / "answers.pdf"), words(pdfs / "print/01-one.pdf")
    assert "works out the sum" not in book + chapter and "works out the sum" in answers
    assert "Multiply the brackets out" in book and "Multiply the brackets out" in chapter
    assert "Text that can be skipped" in book and "Text that can be skipped" not in chapter


def test_contents_give_the_right_pages(pdfs):
    from pypdf import PdfReader
    r = PdfReader(str(pdfs / "book.pdf"))
    toc = next(p.extract_text() for p in r.pages if "Contents" in p.extract_text())
    n = 1 + next(i for i, p in enumerate(r.pages) if i > 2 and "Text that uses slope" in p.extract_text())
    assert __import__("re").search(rf"Third\s*{n}\b", toc), (n, toc)


def test_nothing_is_cut_or_split_on_paper(browser, lib):
    pg = open_(browser, lib, PAGE)
    pg.evaluate("window.understudy.paper('01-one', true)")
    pg.emulate_media(media="print")
    out = pg.evaluate("""() => { const W = document.querySelector('#paper').getBoundingClientRect();
      return [...document.querySelectorAll('#paper svg.fig, #paper table, #paper pre, #paper .tex.big, #paper .frame, #paper .try')].filter(e => e.getClientRects().length).filter(e => { const r = e.getBoundingClientRect(), box = (e.closest('.frame,.player,.blk,.q') || document.querySelector('#paper')).getBoundingClientRect(); return r.right > box.right + 6 || r.right > W.right + 6 || r.left < W.left - 6 || e.scrollWidth > e.clientWidth + 2 && e.tagName === 'PRE'; }).map(e => e.outerHTML.slice(0, 80)) }""")
    assert out == [] and pg.locator("#paper .ans").count() == 1 and pg.faults == []


def test_print_button_prints_and_puts_the_page_back(browser, lib):
    pg = open_(browser, lib, PAGE)
    pg.evaluate("window.seen = null; window.print = () => { window.seen = [document.body.className, document.querySelectorAll('#paper .sheetset').length, document.querySelectorAll('#paper .frame').length]; window.dispatchEvent(new Event('afterprint')); }; null")  # 'null': evaluate() calls a function that it gets back, and would print at once
    pg.keyboard.press("Control+p")
    pg.locator(".printer [data-go]").click()
    pg.wait_for_function("window.seen")
    kind, parts, frames = pg.evaluate("window.seen")
    assert kind == "print" and parts == 3 and frames > 5
    assert pg.evaluate("[document.body.className, !!document.querySelector('#paper')]") == ["book", False]
    assert pg.locator(".derive .frame:visible").count() == 1


def test_pages_are_full(pdfs):
    """No page ends in a big hole, except where a chapter or part ends. This test page stacks nine widgets without text between them, and a film cannot be split, so just under half is the worst that is allowed."""
    from PIL import Image, ImageChops
    import glob
    subprocess.run(["pdftoppm", "-r", "30", "-png", str(pdfs / "print/01-one.pdf"), str(pdfs / "p")], check=True)
    gaps = []
    for f in sorted(glob.glob(str(pdfs / "p-*.png"))):
        im = Image.open(f).convert("RGB")
        h = int(im.height * .93)
        box = ImageChops.difference(im.crop((0, 0, im.width, h)), Image.new("RGB", (im.width, h), "white")).getbbox()
        gaps.append(1 - (box[3] if box else 0) / h)
    assert sum(g > .45 for g in gaps[:-2]) == 0, gaps


def test_code_shows_the_keys_to_type(browser, lib):
    """No joined signs: '>=' must not look like one character."""
    pg = open_(browser, lib, PAGE)
    same = pg.evaluate("""() => { return [...document.querySelectorAll('code, pre, .vars, svg.fig text')].every(e => getComputedStyle(e).fontVariantLigatures === 'none') }""")
    assert same


def test_page_carries_whole_programs_and_lab_files(browser, lib):
    import base64
    book = Book(str(lib / "books/demo"))
    lab = lib / "books/demo/labs/01-one"
    lab.mkdir(parents=True, exist_ok=True)
    (lab / "start.py").write_text("print('start')\n")
    (lib / "books/demo/chapters/01-one/lab.md").write_text("# Lab\n\n## Run\n\nTake the files at the end.\n")
    build_book(book)
    pg = open_(browser, lib, PAGE)
    f = pg.locator("article:not([hidden]) .file")
    assert f.count() == 1 and "add.py" in f.inner_text()
    f.locator("summary").click()
    assert "print(a + b)" in f.inner_text() and "a = 2" in f.inner_text()
    pg = open_(browser, lib, "books/demo/index.html#/01-one/lab")
    link = pg.locator("article:not([hidden]) .file a").get_attribute("href")
    assert base64.b64decode(link.split(",")[1]) == b"print('start')\n"


def test_everyday_and_is_not_the_term(browser, lib):
    pg = open_(browser, lib, PAGE)
    assert "and" not in pg.locator(".term").all_inner_texts()
    assert not pg.locator(".bar .menu").is_visible()


@pytest.mark.parametrize("width", [1280, 700])
def test_blocks_share_one_left_edge(browser, lib, width):
    """Code, output, figures and boxes start where the text starts, and nothing passes the right edge of the column."""
    pg = open_(browser, lib, PAGE, viewport={"width": width, "height": 900})
    out = pg.evaluate("""() => { const a = document.querySelector('article:not([hidden])'), p = a.querySelector(':scope > p').getBoundingClientRect(), mid = p.left + p.width / 2;
      return [...a.children].filter(e => e.getClientRects().length).map(e => [e.className || e.tagName, e.getBoundingClientRect()]).filter(([n, r]) => Math.abs(r.left + r.width / 2 - mid) > 1.5 || r.width > p.width + 1.5 || (/codebox|screen|blk|player|play|try|\\bq\\b/.test(n) && Math.abs(r.left - p.left) > 1)).map(([n, r]) => n + ' ' + r.left + ' ' + r.width); }""")
    assert out == []


def test_film_and_players_play_by_themselves(browser, lib):
    pg = open_(browser, lib, PAGE)
    f = pg.locator(".film").first
    f.get_by_text("Next", exact=True).click()
    pg.wait_for_function("document.querySelector('.film .at').textContent.startsWith('2 of')")
    f.locator("[data-run]").click()
    assert f.locator("[data-run]").inner_text() == "Pause"
    f.locator("[data-run]").click()
    f.locator("select[data-k]").select_option("aloha")
    assert "without listening" in f.locator(".say").inner_text()
    p = pg.locator(".derive")
    p.get_by_text("Play", exact=True).click()
    pg.wait_for_function("document.querySelector('.derive .at').textContent.startsWith('Step 2')", timeout=9000)
    assert pg.faults == []


def test_less_motion_when_asked(browser, lib):
    pg = open_(browser, lib, PAGE, reduced_motion="reduce")
    f = pg.locator(".film").first
    f.locator("[data-run]").click()
    assert f.locator(".at").inner_text().startswith("2 of") and f.locator("[data-run]").inner_text() == "Play"


def test_drag_the_line(browser, lib):
    pg = open_(browser, lib, PAGE)
    g = pg.locator("[data-grip='1']").first
    g.scroll_into_view_if_needed()
    r = g.bounding_box()
    pg.mouse.move(r["x"] + 9, r["y"] + 9); pg.mouse.down(); pg.mouse.move(r["x"] + 9, r["y"] - 30, steps=4); pg.mouse.up()
    assert float(pg.locator(".play input[name=w][type=number]").first.input_value()) > 0.12
    pg.locator("[data-bit='31']").click()
    assert "192.168.10.71" == pg.locator(".ip").input_value()


@pytest.mark.parametrize("path", ["index.html", "books/demo/index.html", "books/demo/index.html#/01-one", PAGE, "books/demo/index.html#/01-one/cheatsheet", "books/demo/index.html#/01-one/cards"])
def test_a_shadow_means_you_can_use_it(browser, lib, path):
    """site/DESIGN.md: raised things can be pressed or played with; things to read are flat."""
    pg = open_(browser, lib, path)
    out = pg.evaluate("""() => [...document.querySelectorAll('body *')].filter(e => e.getClientRects().length && /[1-9]\\d*px [1-9]\\d*px 0px/.test(getComputedStyle(e).boxShadow) && !e.matches('button,summary,a,.player,.try,.play,.card,.hits,dialog')).map(e => e.outerHTML.slice(0, 80))""")
    assert out == []


def test_progress_and_going_on(browser, lib):
    pg = open_(browser, lib, "books/demo/index.html")
    assert pg.locator("[data-start]").first.inner_text() == "Start reading"
    pg.goto(f"file://{lib}/{PAGE}")
    pg.locator(".turn .go").click()
    pg.goto(f"file://{lib}/books/demo/index.html#/01-one")
    assert "Continue" in pg.locator("article:not([hidden]) [data-start]").inner_text() and pg.locator(".secs a.read").count() >= 1
    assert pg.locator("[data-print]:visible").count() == 1


def test_copy_takes_the_code_only(browser, lib):
    pg = open_(browser, lib, PAGE)
    pg.evaluate("Object.defineProperty(navigator, 'clipboard', {value: {writeText: (t) => { window.got = t; return Promise.resolve(); }}})")
    pg.locator(".codebox .copy").first.click()
    pg.wait_for_function("window.got")
    assert pg.evaluate("window.got") == "a = 2\nb = 3\n"


def test_map_of_ideas(tmp_path):
    import build
    from types import SimpleNamespace as N
    terms = {k: {"name": k, "kind": "key", "needs": n} for k, n in {"a": [], "b": ["small"], "c": ["b", "a"], "d": ["c"]}.items()} | {"small": {"name": "small", "kind": "support", "needs": ["a"]}}
    h, nodes = build.ideas(N(id="x", terms=terms), {k: {"html": k, "at": "01.md"} for k in terms}, {"01.md": "x/1"})
    link = lambda a, b: f'data-a="{a}" data-b="{b}"' in h
    assert link("i0", "i1") and link("i1", "i2") and link("i2", "i3") and not link("i0", "i2")  # through 'small'; and no arrow that a longer path already says
    assert nodes["i2"]["needs"] == ["a", "b"] and nodes["i3"]["at"] == "x/1"


@pytest.mark.parametrize("width", [390, 360])
def test_words_in_figures_stay_readable_on_a_phone(browser, lib, width):
    """A figure slides sideways before its words get smaller than 9 px."""
    pg = open_(browser, lib, PAGE, viewport={"width": width, "height": 780})
    pg.wait_for_timeout(200)
    out = pg.evaluate("""() => [...document.querySelectorAll('article:not([hidden]) svg.fig text')].filter(t => t.getClientRects().length && t.textContent.trim()).map(t => [t.textContent, parseFloat(t.getAttribute('font-size') || 14) * t.ownerSVGElement.getBoundingClientRect().width / t.ownerSVGElement.viewBox.baseVal.width]).filter(([, s]) => s < 9)""")
    assert out == [] and pg.evaluate("document.documentElement.scrollWidth - innerWidth") <= 0


def test_the_view_follows_the_packet_on_a_phone(browser, lib):
    pg = open_(browser, lib, PAGE, viewport={"width": 360, "height": 780})
    f = pg.locator(".film").last
    seen = []
    for t in (0.05, 0.55):
        f.evaluate("(e, t) => e.film.seek(t)", t)
        seen.append(f.evaluate("""(e) => { const b = e.querySelector('.scene').getBoundingClientRect(); return [...e.querySelectorAll('.scene g:last-of-type .hot')].some(x => { const r = x.getBoundingClientRect(); return r.left >= b.left - 2 && r.right <= b.right + 2; }) }"""))
    assert seen == [True, True]


def test_letters_name_points():
    import plot
    s = plot.render('alt: x\nx: a, 0..10\ny: b, 0..10\nline: x\npoints "p": A (2,4) B (6,3)\nresiduals: x')["svg"]
    assert ">A<" in s and ">B<" in s and s.index('class="resid"') < s.index('class="dot"')


# ---------------------------------------------------------------- the phone
PHONE = dict(viewport={"width": 390, "height": 760}, is_mobile=True, has_touch=True)
SMALL = dict(viewport={"width": 320, "height": 600}, is_mobile=True, has_touch=True)


@pytest.mark.parametrize("size", [PHONE, SMALL])
@pytest.mark.parametrize("path", ["index.html", "books/demo/index.html", "books/demo/index.html#/01-one", PAGE, "books/demo/index.html#/01-one/cheatsheet", "books/demo/index.html#/01-one/cards"])
def test_phone_fits(browser, lib, path, size):
    """No sideways scrolling; a box runs from edge to edge or keeps to the text; its words start where the text starts."""
    pg = open_(browser, lib, path, **size)
    w = size["viewport"]["width"]
    assert pg.evaluate("document.documentElement.scrollWidth") <= w and pg.faults == []
    if path == PAGE:
        out = pg.evaluate("""(w) => { const a = document.querySelector('article:not([hidden])'), left = a.querySelector(':scope > p:not(.crumb)').getBoundingClientRect().left;
          const box = [...a.children].filter(e => e.getClientRects().length).map(e => [e.className || e.tagName, e.getBoundingClientRect()]).filter(([n, r]) => !(Math.abs(r.left) < 1 && Math.abs(r.right - w) < 1) && Math.abs(r.left - left) > 1).map(([n, r]) => n + ' ' + r.left);
          const words = [...a.querySelectorAll(':scope > .blk > p, :scope > .q > p')].map(e => e.getBoundingClientRect().left).filter(x => Math.abs(x - left) > 1);
          return [...box, ...words]; }""", w)
        assert out == []


def test_phone_bars(browser, lib):
    pg = open_(browser, lib, PAGE, **PHONE)
    dock = pg.locator(".dock")
    assert dock.is_visible() and not pg.locator(".find").is_visible() and "Figures and players" in pg.locator(".here").inner_text()
    assert pg.evaluate("[...document.querySelectorAll('.dock > *')].every(e => e.getBoundingClientRect().height >= 44)")
    pg.locator("[data-dock=menu]").click()
    assert pg.locator(".side").is_visible() and pg.locator("[data-dock=menu]").inner_text() == "Close"
    pg.locator("[data-dock=menu]").click()
    pg.locator("[data-dock=find]").click()
    pg.locator(".u-find input").fill("cable")
    r = pg.locator(".u-row").first.bounding_box()
    assert r["x"] >= 0 and r["x"] + r["width"] <= 390
    pg.locator(".u-row").first.click()
    pg.locator(".u-win").wait_for(state="detached")
    assert not pg.locator(".find").is_visible() and pg.evaluate("getComputedStyle(document.body).overflow") == "visible"
    pg.evaluate("scrollTo(0, 900)")
    pg.wait_for_function("document.querySelector('.dock').classList.contains('away')")
    pg.evaluate("scrollBy(0, -60)")
    pg.wait_for_function("!document.querySelector('.dock').classList.contains('away')")
    pg.locator(".dock [data-go='1']").click()
    pg.wait_for_function("!document.querySelector('.here').textContent.includes('Figures')")


def test_phone_things_are_big_enough_to_touch(browser, lib):
    pg = open_(browser, lib, PAGE, **PHONE)
    out = pg.evaluate("""() => [...document.querySelectorAll('article:not([hidden]) :is(.btn, summary, select, input, button)')].filter(e => e.getClientRects().length && !e.matches('.copy,.b1')).map(e => [e.outerHTML.slice(0, 60), e.getBoundingClientRect().height]).filter(([, h]) => h < 44)""")
    assert out == [] and pg.evaluate("document.querySelector('button.b1').getBoundingClientRect().width") >= 34
    assert pg.evaluate("[...document.querySelectorAll('input:not([type=range]), select')].filter(e => e.getClientRects().length && !e.matches('.speed')).every(e => parseFloat(getComputedStyle(e).fontSize) >= 16)")  # below 16 px an iPhone zooms in


def test_phone_graph_stays_in_sight_while_a_slider_moves(browser, lib):
    pg = open_(browser, lib, PAGE, **PHONE)
    pg.locator(".play:has(.graphs) .desk input[type=range]").last.evaluate("(e) => { const y = e.getBoundingClientRect().top; scrollBy(0, y - 600); }")
    pg.wait_for_timeout(100)
    g, bar = pg.locator(".play .graphs").first.bounding_box(), pg.locator(".bar").bounding_box()
    assert g["y"] >= bar["y"] + bar["height"] - 4 and g["y"] + g["height"] < 600
    pg.locator(".play .desk input[type=range]").first.evaluate("(e) => { e.value = 0.3; e.dispatchEvent(new Event('input', {bubbles: true})); }")
    pg.wait_for_function("document.querySelector('.nowbar').textContent.includes('loss')")
    assert pg.evaluate("[getComputedStyle(document.querySelector('.pad')).touchAction, getComputedStyle(document.querySelector('.finger')).touchAction]") == ["pan-y", "none"]  # the page scrolls past a graph; only its handles hold on


def test_phone_map_is_a_list(browser, lib):
    pg = open_(browser, lib, "books/demo/index.html", **PHONE)
    rows = pg.locator(".maplist > li")
    assert not pg.locator(".stage").is_visible() and rows.count() == pg.evaluate("JSON.parse(document.getElementById('data').textContent).chapters.length")
    rows.nth(2).locator("button").click()
    assert "Read first Every engine on one page" in rows.nth(2).inner_text().replace("\n", " ") and "need" in rows.nth(0).get_attribute("class")
    rows.nth(2).locator("button").first.click()
    assert pg.locator(".maplist .need").count() == 0


def test_the_phone_leaves_the_desktop_alone(browser, lib):
    pg = open_(browser, lib, PAGE)
    assert pg.evaluate("[...document.querySelectorAll('.dock, .slim, .here, .shut, .maplist, .nowbar, .blurb')].every(e => getComputedStyle(e).display === 'none')")


def test_paper_keeps_headings_with_their_text_and_lets_long_output_run_over(browser, lib):
    pg = open_(browser, lib, PAGE)
    pg.evaluate("""() => { const a = document.querySelector('article[data-page="01-one/1"]'), out = Array.from({length: 24}, (_, i) => 'line ' + i).join('\\n');
      const more = Array.from({length: 9}, (_, i) => `<h2>Part ${i}</h2><p>One sentence.</p><div class="codebox"><b>a.py</b><pre class="code"><code>${out}</code></pre></div><h2>Tasks ${i}</h2><section class="q"><header><b>1</b><span>Fix</span></header><p>Mend it.</p><div class="codebox"><b>b.py</b><pre class="code"><code>${out.slice(0, 60)}</code></pre></div></section>`).join('');
      const html = a._raw || a.innerHTML; a._raw = html + more; a.innerHTML = a._raw; }""")
    pg.evaluate("window.understudy.paper('01-one', false)")
    pg.emulate_media(media="print")
    assert pg.locator("#paper pre.runs").count() > 0  # a long listing goes on over the page
    assert pg.evaluate("[...document.querySelectorAll('#paper .pushed')].filter(x => x.previousElementSibling && x.previousElementSibling.matches('h1,h2,h3,h4')).length") == 0 and pg.faults == []


def test_the_log_remembers_and_names_never_depend_on_places(browser, lib):
    import base64
    pg = open_(browser, lib, PAGE)
    learn = pg.evaluate("JSON.parse(document.getElementById('data').textContent).learn")
    assert learn["book"] == "demo" and learn["sections"][0]["ref"] == "demo/01-one/01-engines" and learn["cards"] and all(c["ref"].startswith("demo/01-one/c-") for c in learn["cards"])
    assert pg.locator("article[data-ref='demo/01-one/01-engines']").count() == 1
    q = pg.locator("article:visible .q[data-ref]").first
    ref = q.get_attribute("data-ref")
    pg.locator("article:visible details.ans > summary").first.click()
    pg.locator("article:visible .went button[data-r='3']").first.click()
    log = pg.evaluate("window.understudy.log.all()")
    assert [(x["k"], x["ref"], x["r"]) for x in log if x["k"] == "task"] == [("task", ref, 3)] and pg.locator("article:visible .q.solved").count() == 1
    n = pg.evaluate("window.understudy.log.merge([{i: 'a1', t: 5, k: 'read', ref: 'demo/01-one/01-engines'}, {i: 'a1', t: 5, k: 'read', ref: 'x'}, {i: 'bad'}])")
    assert n >= 1 and pg.evaluate("window.understudy.log.merge([{i: 'a1', t: 5, k: 'read', ref: 'x'}])") == 0 and pg.faults == []


def test_a_trace_with_shared_objects_prints(browser, tmp_path):
    """The first step has no picture yet, because no name exists. The paper view compares each step with the one before."""
    shutil.copytree(os.path.join(HERE, "library/books"), tmp_path / "books", ignore=shutil.ignore_patterns("*.pdf", "index.html"))
    section = next((tmp_path / "books/demo/chapters/01-one").glob("01-*.md"))
    section.write_text(section.read_text() + "\n\n```trace\na = [1, 2]\nb = a\nb.append(3)\nprint(a)\n```\n")
    build_book(Book(str(tmp_path / "books/demo")))
    pg = open_(browser, tmp_path, "books/demo/index.html")
    pg.evaluate("window.understudy.paper('01-one', '')")
    assert pg.locator("#paper .traced .mem").count() >= 2 and pg.faults == []


HARD = """

## Which lines wait

```python file=w.py
total = 88.5
if total > 200:
    print("Over")
print("Stop")
```

::: predict%s
What is shown?
options: nothing | Stop
answer: Stop, because the line stands at the left edge.
:::

```output
Stop
```

If you expected nothing, you read the meaning.

::: define slope
The rule that gives it away.
:::

More that gives it away.

## Another part

Free to read.
"""


@pytest.mark.parametrize("mark, rest", [(" hard=H1", True), ("", False)])
def test_nothing_gives_the_answer_away_before_the_guess(browser, tmp_path, mark, rest):
    shutil.copytree(os.path.join(HERE, "library/books"), tmp_path / "books", ignore=shutil.ignore_patterns("*.pdf", "index.html"))
    section = next((tmp_path / "books/demo/chapters/01-one").glob("01-*.md"))
    section.write_text("# One\n" + HARD % mark)
    build_book(Book(str(tmp_path / "books/demo")))
    pg = open_(browser, tmp_path, PAGE)
    sees = lambda t: pg.evaluate("(t) => [...document.querySelectorAll('article p, article .define')].some((x) => x.textContent.includes(t) && x.getClientRects().length && !x.closest('.veiled') && getComputedStyle(x).visibility === 'visible')", t)
    assert not sees("If you expected nothing") and not sees("The rule that gives it away") and sees("Free to read.") and sees("More that gives it away") != rest
    pg.locator(".predict button").first.click()
    assert sees("If you expected nothing") and sees("The rule that gives it away") and sees("More that gives it away") and pg.faults == []
    pg.evaluate("window.understudy.paper('01-one', '')")
    assert "More that gives it away" in pg.locator("#paper").inner_text()
