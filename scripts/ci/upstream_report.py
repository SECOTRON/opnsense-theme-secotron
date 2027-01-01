#!/usr/bin/env python3
"""Report in Markdown what changed in opnsense-dark and which new colours stay as they are.

Usage: upstream_report.py <old opnsense-dark> <new opnsense-dark>
"""
import difflib
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import build_theme  # noqa: E402

MAX_LINES = 300
COLOUR = re.compile(r"#(?:[0-9a-f]{6}|[0-9a-f]{3})\b|rgba?\([^)]*\)", re.I)
DECLARATION = re.compile(r"([\w-]+)\s*:\s*((?:url\([^)]*\)|[^;{}])+)[;}]")


def files(theme):
    build = Path(theme) / "build"
    return {str(p.relative_to(build)): p for p in build.rglob("*") if p.is_file()}


def read(path):
    return path.read_text(encoding="utf-8-sig") if path else ""


def declarations(css):
    """(property, value) of every declaration with a colour."""
    return {(p.lower(), v.strip()) for p, v in DECLARATION.findall(css)
            if COLOUR.search(re.sub(r"url\([^)]*\)", "", v))}


def kept_colours(old, new):
    """New declarations with a colour that the build does not change."""
    kept = []
    for prop, value in sorted(declarations(new) - declarations(old)):
        rule = "a{%s: %s;}" % (prop, value)
        if build_theme.convert(rule) == rule:
            kept.append("%s: %s" % (prop, value))
    return kept


def report(old_theme, new_theme):
    old, new = files(old_theme), files(new_theme)
    added, removed = sorted(new.keys() - old.keys()), sorted(old.keys() - new.keys())
    changed = sorted(n for n in old.keys() & new.keys() if old[n].read_bytes() != new[n].read_bytes())
    out = ["| Change | Files |", "| --- | --- |"]
    for label, names in (("Added", added), ("Removed", removed), ("Changed", changed)):
        out.append("| %s | %s |" % (label, ", ".join("`%s`" % n for n in names) or "none"))

    kept, diff = [], []
    for name in sorted(n for n in {*added, *removed, *changed} if n.endswith(".css")):
        before, after = read(old.get(name)), read(new.get(name))
        kept += ["%s  (%s)" % (c, name) for c in kept_colours(before, after)]
        diff += difflib.unified_diff(before.splitlines(), after.splitlines(), "old/" + name, "new/" + name, lineterm="", n=2)

    out += ["", "### New colours that the build keeps", ""]
    # Code blocks also keep text such as @media from notifying GitHub users.
    out += ["Check that they fit the theme.", "", "~~~text", *kept, "~~~"] if kept else ["None."]
    if diff:
        out += ["", "<details><summary>Changes in the stylesheets</summary>", "", "~~~diff", *diff[:MAX_LINES], "~~~"]
        if len(diff) > MAX_LINES:
            out.append("%d more lines are not shown." % (len(diff) - MAX_LINES))
        out += ["", "</details>"]
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    print(report(*sys.argv[1:3]), end="")
