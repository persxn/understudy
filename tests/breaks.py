#!/usr/bin/env python3
"""Do the page breaks worked out in page.js match the ones the browser makes?

usage: breaks.py BOOK_DIR CHAPTER
Lists every forced break that did not land at the top of a page right after a well filled one.
"""
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "engines"))
from build import chromium  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402


def main(book, chapter):
    out = os.path.join(book, ".breaks.pdf")
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=chromium())
        pg = b.new_page()
        pg.goto("file://" + os.path.abspath(os.path.join(book, "index.html")))
        pg.wait_for_function("document.documentElement.dataset.ready==='1'")
        pg.evaluate("(c) => window.understudy.paper(c, '')", chapter)
        pushed = pg.evaluate("""() => [...document.querySelectorAll('#paper .pushed, #paper .fresh')].map((e, i) => {
            const m = document.createElement('a'); m.id = 'brk' + i; m.style.cssText = 'position:absolute'; m.style.top = '0'; e.insertBefore(m, e.firstElementChild ? e.firstElementChild.nextSibling : null);
            const l = document.createElement('a'); l.href = '#brk' + i; l.textContent = '.'; l.style.cssText = 'position:absolute;top:0;left:0'; document.querySelector('#paper').firstChild.append(l);
            return [e.className, e.tagName, e.textContent.slice(0, 50).trim()] })""")
        pg.pdf(path=out, prefer_css_page_size=True)
        b.close()
    from pypdf import PdfReader
    r = PdfReader(out)
    at = {k.lstrip("/"): r.get_destination_page_number(d) + 1 for k, d in r.named_destinations.items()}
    pages = [re.sub(r"\s+", " ", x.extract_text()) for x in r.pages]
    os.remove(out)
    print(len(pages), "pages,", len(pushed), "breaks")
    for i, what in enumerate(pushed):
        n = at.get(f"brk{i}")
        if n and n > 1 and len(pages[n - 2]) < 260:
            print(f"page {n - 1} holds only {len(pages[n - 2])} characters before the break at {what}: '{pages[n - 2][:140]}'")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
