#!/usr/bin/env python3
"""A PDF's pages side by side, and how much of each page is empty at the foot.

usage: sheet.py FILE.pdf OUT_PREFIX      (needs pdftoppm and Pillow)
"""
import glob
import subprocess
import sys
import tempfile

from PIL import Image, ImageChops


def main(pdf, out):
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["pdftoppm", "-r", "50", "-png", pdf, d + "/p"], check=True)
        pages = [Image.open(f).convert("RGB") for f in sorted(glob.glob(d + "/p*.png"))]
    w, h = pages[0].size
    body = int(h * 0.93)  # leaves out the page number
    gaps = []
    for p in pages:
        box = ImageChops.difference(p.crop((0, 0, w, body)), Image.new("RGB", (w, body), "white")).getbbox()
        gaps.append(round(100 * (1 - (box[3] if box else 0) / body)))
    print(f"{pdf}: {len(pages)} pages; empty at the foot, %: {gaps}")
    for part in range(0, len(pages), 18):
        sheet = Image.new("RGB", ((w + 6) * 6, (h + 6) * 3), "grey")
        for i, p in enumerate(pages[part : part + 18]):
            sheet.paste(p, ((i % 6) * (w + 6), (i // 6) * (h + 6)))
        sheet.save(f"{out}-{part // 18}.png")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
