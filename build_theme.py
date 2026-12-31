#!/usr/bin/env python3
"""Build the SECOTRON theme from the opnsense-dark theme that comes with OPNsense.

Usage: build_theme.py <opnsense-dark dir> <output dir> [logo dir]

Reads images/, fonts/ and secotron.css next to this script. The OPNsense
logos come along from opnsense-dark, unchanged. A logo folder can hold other
logos and a branding.css that is added at the end. Default: branding/, if it exists.

opnsense-dark is recoloured instead of copied into this repository, so running this again after
an OPNsense upgrade picks up upstream layout fixes.
"""
import colorsys
import hashlib
import os
import re
import shutil
import sys

DEEP, BLUE, LIGHT, GOLD = "30638e", "3e92cc", "6fb3e0", "c29532"
LINE = "2a4a78"

# Grey lightness -> navy scale (taken from the SECOTRON dark VS Code theme).
NAVY = [
    (0.000, "000000"), (0.035, "040c1f"), (0.060, "06102a"), (0.078, "091c38"),
    (0.127, "0d2446"), (0.160, "0f2848"), (0.210, "163d70"), (0.320, "2f547f"),
    (0.470, "8494a8"), (0.800, "b7c4d4"), (0.925, "c5d0de"), (1.000, "ffffff"),
]


# Family names opnsense-dark uses -> font-weight of the Inter variable font.
FAMILIES = {
    "SourceSansProRegular": "100 900",
    "SourceSansProSemibold": "600",
    "SourceSansProBold": "700",
}
SUBSETS = {
    "inter-latin-ext-wght-normal.woff2":
        "U+100-2BA,U+2BD-2C5,U+2C7-2CC,U+2CE-2D7,U+2DD-2FF,U+304,U+308,U+329,U+1D00-1DBF,"
        "U+1E00-1E9F,U+1EF2-1EFF,U+2020,U+20A0-20AB,U+20AD-20C4,U+2113,U+2C60-2C7F,U+A720-A7FF",
    "inter-latin-wght-normal.woff2":
        "U+??,U+131,U+152-153,U+2BB-2BC,U+2C6,U+2DA,U+2DC,U+304,U+308,U+329,U+2000-206F,"
        "U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD",
}


def use_inter(css):
    """Serve Inter under the family names of opnsense-dark, so every rule keeps working."""
    css, count = re.subn(r"@font-face\s*\{[^}]*SourceSansPro[^}]*\}", "", css)
    if count != len(FAMILIES):
        raise SystemExit("expected %d Source Sans fonts in opnsense-dark, found %d" % (len(FAMILIES), count))
    # size-adjust: Inter is wider than Source Sans Pro.
    return "".join(
        "@font-face { font-family: '%s'; font-weight: %s; font-display: swap; size-adjust: 89%%; "
        "src: url(\"../fonts/inter/%s\") format(\"woff2\"); unicode-range: %s; }\n" % (family, weight, name, subset)
        for family, weight in FAMILIES.items() for name, subset in SUBSETS.items()
    ) + css


def rgb(h):
    return [int(h[i:i + 2], 16) for i in (0, 2, 4)]


def navy(light):
    for (l0, c0), (l1, c1) in zip(NAVY, NAVY[1:]):
        if light <= l1:
            t = (light - l0) / (l1 - l0)
            return [round(a + (b - a) * t) for a, b in zip(rgb(c0), rgb(c1))]
    return [255, 255, 255]


def recolour(r, g, b, prop, selector=""):
    hue, light, sat = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
    spread = max(r, g, b) - min(r, g, b)
    # The dark greys of opnsense-dark have a touch of blue.
    if spread <= 18 or (spread <= 30 and light < 0.3 and 0.55 < hue < 0.75):
        # Its light grey borders are too bright around glass panels.
        if light > 0.45 and prop.startswith("border"):
            return rgb(LINE)
        return navy(light)
    # Brand orange only. Red, amber, yellow, green and blue carry a meaning.
    if 0.036 <= hue <= 0.095 and sat > 0.6 and light < 0.6:
        # Gold marks warnings and the active menu bar.
        if "warning" in selector or ("list-group-item" in selector and ":before" in selector):
            return rgb(GOLD)
        if prop.startswith(("background", "border", "outline")):
            return rgb(DEEP if light < 0.5 else BLUE)
        return rgb(LIGHT)
    return None


def convert(css):
    def rule(block):
        selector, body = block.group(1), block.group(2)

        def declaration(match):
            prop, value = match.group(1).lower(), match.group(3)

            def hexa(m):
                h = m.group(1)
                if not h:
                    return m.group(0)
                if len(h) == 3:
                    h = "".join(c * 2 for c in h)
                new = recolour(*rgb(h), prop, selector)
                return "#%02x%02x%02x" % tuple(new) if new else m.group(0)

            def func(m):
                if not m.group(1):
                    return m.group(0)
                r, g, b = (float(m.group(i)) for i in (2, 3, 4))
                if (r, g, b) in ((0, 0, 0), (255, 255, 255)):
                    return m.group(0)
                new = recolour(r, g, b, prop, selector)
                return "%s(%d, %d, %d%s)" % (m.group(1), *new, m.group(5)) if new else m.group(0)

            # The first alternative skips url(...) as a whole, so embedded data never changes.
            value = re.sub(r"url\([^)]*\)|#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b", hexa, value)
            value = re.sub(r"url\([^)]*\)|(rgba?)\(([\d.]+), ?([\d.]+), ?([\d.]+)((?:, ?[\d.]+)?)\)", func, value)
            return match.group(1) + match.group(2) + value

        # A semicolon inside url(...) does not end the declaration.
        body = re.sub(r"([\w-]+)(\s*:\s*)((?:url\([^)]*\)|[^;])+)", declaration, body)
        return selector + "{" + body + "}"

    css = css.replace("/themes/opnsense-dark/", "/themes/secotron/")
    css = re.sub(r"([^{}]*)\{([^{}]*)\}", rule, css)
    return css


def main():
    source, target = sys.argv[1:3]
    here = os.path.dirname(os.path.abspath(__file__))
    build = os.path.join(target, "build")
    shutil.copytree(os.path.join(source, "build"), build)
    with open(os.path.join(here, "secotron.css"), encoding="utf-8") as handle:
        extra = handle.read()
    branding = sys.argv[3] if len(sys.argv) > 3 else os.path.join(here, "branding")
    if os.path.exists(os.path.join(branding, "branding.css")):
        with open(os.path.join(branding, "branding.css"), encoding="utf-8") as handle:
            extra += "\n" + handle.read()
    # Browsers keep images for 50 hours. A new address after each change makes them
    # load the filters again, otherwise new rules point to filters they do not have.
    with open(os.path.join(here, "images", "charts.svg"), "rb") as handle:
        version = hashlib.sha256(handle.read()).hexdigest()[:8]
    extra = extra.replace("charts.svg#", f"charts.svg?v={version}#")
    folder = os.path.join(build, "css")
    for name in sorted(os.listdir(folder)):
        if name.endswith(".css"):
            path = os.path.join(folder, name)
            with open(path, encoding="utf-8-sig") as handle:
                css = convert(handle.read())
            if name == "main.css":
                css = use_inter(css) + extra
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(css)
    shutil.copytree(os.path.join(here, "images"), os.path.join(build, "images"), dirs_exist_ok=True)
    images = os.path.join(build, "images")
    for name in ("default-logo.svg", "default-logo.png", "icon-logo.svg", "icon-logo.png", "favicon.png"):
        path = os.path.join(branding, name)
        if os.path.exists(path):
            # OPNsense prefers SVG, so the original would hide a PNG.
            original = os.path.join(images, os.path.splitext(name)[0] + ".svg")
            if name.endswith("logo.png") and os.path.exists(original):
                os.remove(original)
            shutil.copy(path, images)
    shutil.copytree(os.path.join(here, "fonts"), os.path.join(build, "fonts", "inter"))


if __name__ == "__main__":
    main()
