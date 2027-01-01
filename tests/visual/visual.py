#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["playwright==1.66.1", "pillow==13.0.0"]
# ///
"""Take screenshots of the sample pages with a built theme, and compare with another build.

Usage: visual.py <theme> <output dir> [--before <theme>] [--browsers chromium firefox webkit]

A difference is information for the reviewer, not an error. It fails when a theme file does
not load, a script fails, or OPNsense orange is left on a page.
"""
import argparse
import colorsys
import functools
import http.server
import sys
import threading
from pathlib import Path

from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright

PAGES = Path(__file__).resolve().parent / "pages"
THEME = "/ui/themes/secotron/"
THRESHOLD = 12  # per channel, so that font smoothing does not count
MAX_ORANGE = 60  # pixels; red text has a few orange edges
CALM = "*, *::before, *::after { animation: none !important; transition: none !important; caret-color: transparent !important; }"


class Handler(http.server.SimpleHTTPRequestHandler):
    """Serves the sample pages, and the theme at the address OPNsense uses."""

    def __init__(self, *args, theme, **kwargs):
        self.theme = theme
        super().__init__(*args, **kwargs)

    def translate_path(self, path):
        # The stylesheets also use an image of the standard theme, which opnsense-dark has too.
        path = path.split("?")[0].split("#")[0].replace("/ui/themes/opnsense/", THEME)
        root, name = (self.theme, path[len(THEME):]) if path.startswith(THEME) else (PAGES, path.lstrip("/"))
        target = (Path(root) / name).resolve()
        return str(target if target.is_relative_to(Path(root).resolve()) else PAGES / "missing")

    def log_message(self, *args):
        pass


def orange_pixels(image):
    total = 0
    for count, (r, g, b) in image.convert("RGB").getcolors(image.width * image.height):
        hue, light, sat = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
        if 0.036 <= hue <= 0.095 and sat > 0.7 and 0.3 < light < 0.6:
            total += count
    return total


def shoot(browser, theme, folder):
    """Screenshot every page; return {page: image} and a list of errors."""
    folder.mkdir(parents=True, exist_ok=True)
    handler = functools.partial(Handler, theme=Path(theme).resolve())
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    images, errors = {}, []
    page = browser.new_page(viewport={"width": 1280, "height": 800})
    page.on("pageerror", lambda e: errors.append("script: %s" % e))
    page.on("requestfailed", lambda r: errors.append("no answer: %s" % r.url.split("/", 3)[-1]))
    page.on("response", lambda r: r.status >= 400 and "favicon.ico" not in r.url
            and errors.append("%d: %s" % (r.status, r.url.split("/", 3)[-1])))
    for source in sorted(PAGES.glob("*.html")):
        page.goto("http://127.0.0.1:%d/%s" % (server.server_port, source.name), wait_until="networkidle")
        page.add_style_tag(content=CALM)
        page.evaluate("document.fonts.ready.then(() => true)")
        if not page.evaluate("[...document.fonts].some(f => f.status === 'loaded')"):
            errors.append("%s: no font loaded" % source.stem)
        path = folder / (source.stem + ".png")
        page.screenshot(path=path)
        images[source.stem] = Image.open(path).convert("RGB")
        # The OPNsense logo stays orange on purpose.
        page.add_style_tag(content=".navbar-brand img { visibility: hidden !important; }")
        check = folder / "orange-check.png"
        page.screenshot(path=check)
        with Image.open(check) as image:
            orange = orange_pixels(image)
        check.unlink()
        if orange > MAX_ORANGE:
            errors.append("%s: %d pixels of OPNsense orange" % (source.stem, orange))
    page.close()
    server.shutdown()
    return images, errors


def compare(old, new, path):
    """Percentage of changed pixels. Writes old, new and the changed places side by side."""
    width, height = max(old.width, new.width), max(old.height, new.height)
    pair = []
    for image in (old, new):
        canvas = Image.new("RGB", (width, height))
        canvas.paste(image)
        pair.append(canvas)
    channels = ImageChops.difference(*pair).split()
    mask = functools.reduce(ImageChops.lighter, channels).point(lambda v: 255 if v > THRESHOLD else 0)
    changed = mask.histogram()[255]
    if changed:
        sheet = Image.new("RGB", (width * 3, height))
        sheet.paste(pair[0], (0, 0))
        sheet.paste(pair[1], (width, 0))
        sheet.paste(Image.composite(Image.new("RGB", (width, height), "#ff00ff"), pair[1].convert("L").convert("RGB"), mask), (width * 2, 0))
        sheet.save(path)
    return 100 * changed / (width * height)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("theme")
    parser.add_argument("output", type=Path)
    parser.add_argument("--before")
    parser.add_argument("--browsers", nargs="+", default=["chromium", "firefox", "webkit"])
    args = parser.parse_args()
    failed = False
    print("| Browser | Page | Changed |\n| --- | --- | --- |")
    with sync_playwright() as playwright:
        for name in args.browsers:
            # Chromium on Linux gives letters coloured edges, which look like orange on a red button.
            browser = getattr(playwright, name).launch(args=["--disable-lcd-text"] if name == "chromium" else [])
            folder = args.output / name
            images, errors = shoot(browser, args.theme, folder / "after")
            before = shoot(browser, args.before, folder / "before")[0] if args.before else {}
            browser.close()
            for page, image in images.items():
                change = "not compared"
                if page in before:
                    share = compare(before[page], image, folder / (page + "-compare.png"))
                    change = "%.2f%%" % share if share else "no"
                print("| %s | %s | %s |" % (name, page, change))
            for error in dict.fromkeys(errors):
                failed = True
                print("%s: %s" % (name, error), file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
