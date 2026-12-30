"""Films outside the page: what happens in them as text, and as GIFs. Both ask the page's own script, so they cannot disagree with it."""
import html
import io
import json
import os
import re

import build
from book import BookError, locate, parse


def found(path):
    out = []
    for f in parse(path).fences:
        if f.lang == "scene":
            h = build.fence_html(f)
            out.append((f, h, json.loads(html.unescape(re.search(r'data-scene="(.*?)" aria', h, re.S)[1]))))
    if not out:
        raise BookError(f"{path} has no scene.")
    return out


def page(p, colour=""):
    pg = p.chromium.launch(executable_path=build.chromium()).new_page(viewport={"width": 720, "height": 900}, device_scale_factor=1)
    pg.set_content(f"<!doctype html><html style=\"{colour}\"><style>{build.font_css(False)}{build.site('style.css')}body{{background:#fff}}figure.player{{margin:0!important;box-shadow:none!important}}.ctl,.ins,.picks{{display:none!important}}</style><main></main><script>{build.site('play.js')}</script>")
    return pg


def frame(path):
    """The colour of the book the file belongs to, if it belongs to one."""
    try:
        return build.own(locate(path)[0])
    except BookError:
        return ""


def events(path):
    from playwright.sync_api import sync_playwright
    out = []
    with sync_playwright() as p:
        pg = page(p)
        for f, _, d in found(path):
            beats = pg.evaluate("(d) => Play.sim[d.kind](d.p).beats.map(b => [b.t, b.say.replace(/<[^>]*>/g, '')])", d)
            out += [f"line {f.line}: scene {d['kind']}"] + [f"  {t:>4}  {s}" for t, s in beats]
    return "\n".join(out)


def gifs(path, only=None):
    from PIL import Image
    from playwright.sync_api import sync_playwright
    made = []
    with sync_playwright() as p:
        pg = page(p, frame(path))
        for i, (_, h, _) in enumerate(found(path), 1):
            if only and i != only:
                continue
            pg.evaluate("(h) => { document.querySelector('main').innerHTML = h; const f = document.querySelector('figure'); Play.film(f); f.querySelector('.say').style.minHeight = '5.4em'; }", h)
            pg.evaluate("document.fonts.ready.then(() => 1)")
            frames, times = [], []
            for t, s in pg.evaluate("document.querySelector('figure').film.plan()"):
                pg.evaluate("(t) => document.querySelector('figure').film.seek(t)", t)
                im = Image.open(io.BytesIO(pg.locator("figure").screenshot())).convert("RGB")
                if frames and im.size != frames[0].size:
                    im = im.crop((0, 0, *frames[0].size))
                frames.append(im.quantize(64, dither=Image.Dither.NONE))
                times.append(round(s * 1000))
            out = f"{os.path.splitext(path)[0]}-film-{i}.gif"
            frames[0].save(out, save_all=True, append_images=frames[1:], duration=times, loop=0, optimize=True)
            made.append(f"{out}  {os.path.getsize(out) // 1024} KB, {len(frames)} pictures")
    return "\n".join(made)
