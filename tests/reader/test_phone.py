#!/usr/bin/env python3
"""The reading page on a phone (360x740, touch): no view scrolls sideways, every tap target is 44 by 44 CSS pixels
and a small one keeps 8 pixels from its neighbours, no input is under 16 px (iOS zooms), code and tables scroll
inside their own boxes, and a heading a link jumped to is not under the sticky bar.

Run:  python3 tests/reader/test_phone.py        prints one line per view and "N passed, M failed"; exits 1 on any failure

Views: the contents (tree), the filters, the selected-section panel, the graph, the search results (map and
chapter), a chapter at the top, its code and its table, a figure, the chapter's contents drawer. Uses the fixture
books, and also the compiler-design book if PHONE_BOOK (a folder holding a compiler-design book; unset by default) is present.
"""
import os
import shutil
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from shelf import make_shelf  # noqa: E402
from test_reader import serve, SERVERS  # noqa: E402

W, H = 360, 740
BIG = os.environ.get('PHONE_BOOK', '/nonexistent/phone-book')

MEASURE = r"""() => {
  const W = innerWidth, H = innerHeight, de = document.documentElement;
  const vis = e => { if (!e.getClientRects().length || e.closest('[hidden], .sr-only, .skip, [inert]') || getComputedStyle(e).visibility === 'hidden') return false;
    const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && r.bottom > 0 && r.top < H; };
  const name = e => (e.id ? '#' + e.id : e.tagName.toLowerCase() + '.' + String(e.className).split(' ')[0]) + ' "' + (e.getAttribute('aria-label') || e.textContent || '').trim().slice(0, 18) + '"';
  const clip = e => { const b = e.getBoundingClientRect(), r = { left: Math.max(b.left, 0), top: Math.max(b.top, 0), right: Math.min(b.right, W), bottom: Math.min(b.bottom, H) };
    for (let p = e.parentElement; p && p !== document.body; p = p.parentElement) { const cs = getComputedStyle(p); if (cs.overflowX !== 'visible' || cs.overflowY !== 'visible') { const q = p.getBoundingClientRect();
      r.left = Math.max(r.left, q.left); r.top = Math.max(r.top, q.top); r.right = Math.min(r.right, q.right); r.bottom = Math.min(r.bottom, q.bottom); } }
    return r; };
  const onTop = e => { const r = clip(e); if (r.right - r.left < 2 || r.bottom - r.top < 2) return false; const h = document.elementFromPoint((r.left + r.right) / 2, (r.top + r.bottom) / 2); return !!h && (e.contains(h) || h.contains(e)); };
  // links inside running text are exempt (WCAG 2.5.8 inline exception); so is the figure's own enlarge button, which a tap on the figure replaces
  const T = [...document.querySelectorAll('button, a[href], input:not([type=hidden]):not([type=checkbox]), label.check, summary, textarea, [role=option], .tree .row')].filter(vis).filter(onTop)
     .filter(e => !e.closest('.prose p, .prose li, .prose td, .prose th, figcaption, .r-snip, blockquote') && !e.classList.contains('fig-zoom'));
  const R = T.map(e => e.getBoundingClientRect()), C = T.map(clip), big = i => R[i].width >= 43.5 && R[i].height >= 43.5;
  const out = { sw: de.scrollWidth, cw: de.clientWidth, small: [], close: [], inputs: [], n: T.length };
  T.forEach((e, i) => { if (!big(i)) out.small.push(name(e) + ` ${Math.round(R[i].width)}x${Math.round(R[i].height)}`); });
  for (let i = 0; i < T.length; i++) for (let j = i + 1; j < T.length; j++) {
    if (T[i].contains(T[j]) || T[j].contains(T[i])) continue;
    const a = C[i], b = C[j], gap = Math.max(Math.max(a.left, b.left) - Math.min(a.right, b.right), Math.max(a.top, b.top) - Math.min(a.bottom, b.bottom));
    if (gap < -2 || (gap < 7.5 && !(big(i) && big(j)))) out.close.push(name(T[i]) + ' / ' + name(T[j]) + ` ${gap.toFixed(0)}px`);
  }
  for (const e of document.querySelectorAll('input:not([type=checkbox]), textarea, select')) if (vis(e) && parseFloat(getComputedStyle(e).fontSize) < 16) out.inputs.push(name(e) + ' ' + getComputedStyle(e).fontSize);
  out.boxes = [...document.querySelectorAll('.code pre, .tablewrap')].filter(vis).filter(e => e.scrollWidth > e.clientWidth + 1 && !/auto|scroll/.test(getComputedStyle(e).overflowX)).map(e => e.className);
  return out; }"""

RESULTS = []


def check(page, label):
    d = page.evaluate(MEASURE)
    bad = []
    if d['sw'] > d['cw']:
        bad.append(f"the page scrolls sideways ({d['sw']} > {d['cw']})")
    if d['small']:
        bad.append('targets under 44x44: ' + '; '.join(d['small'][:4]))
    if d['close']:
        bad.append('targets closer than 8 px: ' + '; '.join(d['close'][:3]))
    if d['inputs']:
        bad.append('inputs under 16 px: ' + '; '.join(d['inputs']))
    if d['boxes']:
        bad.append('a box wider than itself that does not scroll: ' + ', '.join(d['boxes'][:3]))
    RESULTS.append((label, not bad))
    print(('PASS  ' if not bad else 'FAIL  ') + label + (': ' + ' | '.join(bad) if bad else f"  ({d['n']} targets)"), flush=True)


def views(browser, base, book, sec, fig_sec):
    ctx = browser.new_context(viewport={'width': W, 'height': H}, device_scale_factor=2, is_mobile=True, has_touch=True)
    page = ctx.new_page()
    page.set_default_timeout(8000)
    page.goto(f'{base}/index.html#map-{sec}')
    page.wait_for_function("window.__us && __us.S.book && document.body.dataset.mode === 'map'")
    page.wait_for_timeout(500)
    tag = f'{W}x{H} {book}'
    page.click('.tabs [data-tab=tree]'); page.wait_for_timeout(250); check(page, f'{tag} contents')
    if page.is_visible('#tree-opts'):
        page.click('#tree-opts'); page.wait_for_timeout(200); check(page, f'{tag} filters')
    page.click('.tabs [data-tab=detail]'); page.wait_for_timeout(250); check(page, f'{tag} selected section')
    page.click('.tabs [data-tab=graph]'); page.wait_for_timeout(400); check(page, f'{tag} graph')
    page.fill('#q', 'the'); page.wait_for_selector('.r-hit'); check(page, f'{tag} search results on the map')
    page.press('#q', 'Escape')
    read = lambda s: (page.evaluate(f"__us.go('{s}')"), page.wait_for_function(f"__us.R.sec && __us.R.sec.id === '{s}' && document.querySelector('#article h1')"), page.wait_for_timeout(400))  # noqa: E731
    read(sec)
    check(page, f'{tag} chapter top')
    for q, what in (('.code.prog, .code.term', 'code'), ('.tablewrap', 'table')):
        if page.evaluate(f"!!document.querySelector('{q}')"):
            page.evaluate(f"document.querySelector('{q}').scrollIntoView()"); page.wait_for_timeout(150); check(page, f'{tag} chapter {what}')
    hid = page.evaluate("(document.querySelectorAll('.prose h2.beat')[2] || {}).id || ''")
    if hid:
        page.evaluate(f"location.hash = '{hid}'"); page.wait_for_timeout(400)
        j = page.evaluate(f"(() => {{ const b = document.querySelector('.bar').getBoundingClientRect(), t = document.getElementById('{hid}').getBoundingClientRect(); return [b.bottom, t.top]; }})()")
        ok = j[1] >= j[0] - 1
        RESULTS.append((f'{tag} jump', ok))
        print(('PASS  ' if ok else 'FAIL  ') + f'{tag} a jumped-to heading is below the sticky bar (bar ends {j[0]:.0f}, heading at {j[1]:.0f})')
    read(fig_sec)
    page.wait_for_timeout(300)
    page.evaluate("document.querySelector('figure.fig').scrollIntoView()"); page.wait_for_timeout(150); check(page, f'{tag} figure')
    page.click('#search-btn'); page.wait_for_timeout(150)
    page.keyboard.type('the'); page.wait_for_selector('.r-hit'); check(page, f'{tag} search results in a chapter')
    page.keyboard.press('Escape')
    page.click('#toc-btn'); page.wait_for_timeout(350); check(page, f'{tag} contents drawer')
    page.keyboard.press('Escape')
    ctx.close()


def main():
    shelf = make_shelf(books=('first-steps-c', 'ship-it'))
    try:
        if os.path.isdir(os.path.join(BIG, 'compiler-design')):
            # its data beside the fixtures: one manifest per shelf, so it gets a shelf of its own
            big = os.path.join(shelf, 'big')
            os.makedirs(big)
            for f in ('manifest.json', 'search.json', 'compiler-design'):
                (shutil.copytree if os.path.isdir(os.path.join(BIG, f)) else shutil.copy)(os.path.join(BIG, f), os.path.join(big, f))
            shutil.copy(os.path.join(shelf, 'index.html'), big)
        with sync_playwright() as p:
            browser = p.chromium.launch()
            base = serve(shelf)
            views(browser, base, 'first-steps-c', 'first-steps-c-1-2', 'first-steps-c-1-2')
            views(browser, base, 'ship-it', 'ship-it-1-1', 'first-steps-c-1-2')
            if os.path.isdir(os.path.join(shelf, 'big')):
                views(browser, base + '/big', 'compiler-design', 'compiler-design-4-7', 'compiler-design-2-5')
            browser.close()
    finally:
        for s in SERVERS:
            s.terminate()
        shutil.rmtree(shelf, ignore_errors=True)
    bad = sum(1 for _, ok in RESULTS if not ok)
    print(f'{len(RESULTS) - bad} passed, {bad} failed')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
