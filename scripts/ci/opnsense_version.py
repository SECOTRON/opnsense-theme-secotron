#!/usr/bin/env python3
"""Print the newest OPNsense version from `git ls-remote --tags` on stdin.

Release candidates (27.1.r1) count, and come before their release (27.1). Betas and other
tags are ignored.
"""
import re
import sys

TAG = re.compile(r"^(\d{2})\.(\d{1,2})(?:\.(\d+)|\.r(\d*))?$")


def key(version):
    match = TAG.match(version)
    if not match:
        return None
    year, month, patch, candidate = match.groups()
    if candidate is not None:
        return int(year), int(month), 0, int(candidate or 0)
    return int(year), int(month), 1, int(patch or 0)


def newest(lines):
    versions = [line.split("refs/tags/")[-1].strip() for line in lines]
    return max((v for v in versions if key(v)), key=key)


if __name__ == "__main__":
    print(newest(sys.stdin))
