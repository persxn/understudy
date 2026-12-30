#!/usr/bin/env python3
"""Screenshot built pages. usage: look.py OUT_DIR FILE.html[#/page] [desktop|phone ...]"""
import concurrent.futures as cf, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "engines"))
from build import chromium
from playwright.sync_api import sync_playwright
SIZES = {"desktop": (1280, 900), "phone": (360, 760)}

def shot(job):
    out, url, size = job
    w, h = SIZES[size]
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=chromium())
        pg = b.new_page(viewport={"width": w, "height": h})
        errors = []
        pg.on("pageerror", lambda e: errors.append(str(e))); pg.on("console", lambda m: m.type == "error" and errors.append(m.text))
        pg.goto("file://" + url); pg.wait_for_function("document.documentElement.dataset.ready==='1'"); pg.wait_for_timeout(300)
        wide = pg.evaluate("document.documentElement.scrollWidth - innerWidth")
        bad = pg.evaluate("[...document.querySelectorAll('.katex-error')].map(e=>e.title).slice(0,5)")
        name = os.path.join(out, (url.split("#")[-1].strip("/").replace("/", "-") if "#" in url else os.path.basename(os.path.dirname(url))) + f"-{size}.png")
        pg.screenshot(path=name, full_page=True); b.close()
    return f"{name}  sideways={wide}px  errors={errors or 'none'}  maths={bad or 'ok'}"

if __name__ == "__main__":
    out, url, *sizes = sys.argv[1:]
    os.makedirs(out, exist_ok=True)
    file, _, frag = url.partition("#")
    url = os.path.abspath(file) + ("#" + frag if frag else "")
    with cf.ProcessPoolExecutor(4) as ex:
        print("\n".join(ex.map(shot, [(out, url, s) for s in sizes or SIZES])))
