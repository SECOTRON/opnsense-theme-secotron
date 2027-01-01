#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["playwright==1.66.1", "pillow==13.0.0"]
# ///
"""Install the theme in a real OPNsense and take screenshots of its pages.

Usage: vm.py <output dir> [--browsers chromium firefox webkit]

Needs QEMU. The official image is downloaded once into .cache/ and starts from a copy each
time, without access from outside this computer. The account is the one that every fresh
OPNsense image has. It fails when install.sh fails, a theme file does not load, OPNsense
orange is left, or a large part of a page is white.
"""
import argparse
import bz2
import functools
import hashlib
import http.server
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import Error, sync_playwright

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests" / "visual"))
import visual  # noqa: E402

IMAGE = "https://pkg.opnsense.org/releases/26.7/OPNsense-26.7-nano-amd64.img.bz2"
SHA256 = "28d5e2f37e40d87468a924e3006ef10e2ddc6de485b85333d9e3958c84d0cb9d"
USER, PASSWORD = "root", "opnsense"  # of the image, not of a real firewall
MAX_WHITE = 2  # percent of a page
PAGES = {
    "dashboard": "/ui/core/dashboard",
    "aliases": "/ui/firewall/alias",
    "rules": "/ui/firewall/filter",
    "general": "/system_general.php",
    "interface": "/interfaces.php?if=lan",
    "users": "/ui/auth/user",
    "dnsmasq": "/ui/dnsmasq/settings",
    "unbound": "/ui/unbound/general",
    "firmware": "/ui/core/firmware",
    "log": "/ui/diagnostics/log/core/system",
    "live-view": "/ui/diagnostics/firewall/log",
    "health": "/ui/diagnostics/systemhealth",
}


def image():
    """The unpacked image, from the cache when it is there."""
    target = ROOT / ".cache" / (SHA256[:12] + ".img")
    if target.exists():
        return target
    target.parent.mkdir(exist_ok=True)
    partial, digest, unpack = target.with_suffix(".part"), hashlib.sha256(), bz2.BZ2Decompressor()
    with urllib.request.urlopen(IMAGE, timeout=60) as source, open(partial, "wb") as out:
        while block := source.read(1 << 20):
            digest.update(block)
            out.write(unpack.decompress(block))
    if digest.hexdigest() != SHA256:
        partial.unlink()
        sys.exit("the checksum of the OPNsense image is wrong")
    partial.rename(target)
    return target


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Firewall:
    """A throwaway OPNsense in QEMU, controlled over its serial console."""

    def __init__(self, folder, log):
        self.port, self.log, self.seen = free_port(), log, ""
        disk, serial = folder / "disk.img", folder / "serial"
        shutil.copyfile(image(), disk)
        fast = os.access("/dev/kvm", os.W_OK)
        self.qemu = subprocess.Popen([
            "qemu-system-x86_64", "-m", "2048", "-smp", str(min(4, os.cpu_count() or 1)),
            *(["-accel", "kvm", "-cpu", "host"] if fast else ["-accel", "tcg,thread=multi"]),
            "-drive", "file=%s,format=raw,if=virtio,cache=unsafe" % disk,
            "-netdev", "user,id=lan,net=192.168.1.0/24,host=192.168.1.2,dhcpstart=192.168.1.100,"
                       "hostfwd=tcp:127.0.0.1:%d-192.168.1.1:443" % self.port,
            "-device", "virtio-net-pci,netdev=lan",
            "-netdev", "user,id=wan,restrict=on", "-device", "virtio-net-pci,netdev=wan",
            "-display", "none", "-monitor", "none", "-serial", "unix:%s,server=on,wait=off" % serial])
        self.console = socket.socket(socket.AF_UNIX)
        for _ in range(100):
            try:
                self.console.connect(str(serial))
                break
            except OSError:
                time.sleep(0.1)
        self.console.settimeout(1)

    def wait(self, text, seconds):
        end = time.time() + seconds
        while text not in self.seen:
            if time.time() > end or self.qemu.poll() is not None:
                sys.exit("OPNsense did not show %r. Its last output:\n%s" % (text, self.seen[-1500:]))
            try:
                data = self.console.recv(65536).decode(errors="replace")
            except TimeoutError:
                continue
            self.log.write(data)
            self.seen += data
        before, self.seen = self.seen.split(text, 1)
        return before

    def type(self, line):
        self.console.sendall(line.encode() + b"\n")

    def login(self):
        self.wait("login: ", 600)
        self.type(USER)
        self.wait("Password:", 60)
        self.type(PASSWORD)
        self.wait("Enter an option: ", 60)
        self.type("8")
        self.wait("# ", 30)

    def run(self, command, seconds=120):
        # The console repeats the command, so the marker must not be in it literally.
        self.type(command + "; echo re''sult=$?.")
        output = self.wait("result=", seconds)
        code = self.wait(".", 10)
        if code != "0":
            sys.exit("failed in OPNsense: %s\n%s" % (command, output[-1500:]))

    def stop(self):
        self.qemu.terminate()
        self.qemu.wait(20)


def install(firewall, folder):
    """Copy the files of this checkout to the firewall and run the real installer."""
    share = folder / "share"
    share.mkdir()
    subprocess.run(["tar", "-czf", share / "theme.tgz", "install.sh", "build_theme.py", "secotron.css", "logos", "fonts", "images"],
                   cwd=ROOT, check=True, env={**os.environ, "COPYFILE_DISABLE": "1"})

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=share))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    firewall.run("mkdir -p /tmp/t && cd /tmp/t")
    firewall.run("fetch -qo t.tgz http://192.168.1.2:%d/theme.tgz && tar xzf t.tgz" % server.server_port)
    firewall.run("sh install.sh")
    server.shutdown()
    firewall.run("sed -i '' -e 's,<theme>.*</theme>,<theme>secotron</theme>,' -e '/<trigger_initial_wizard/d' /conf/config.xml")
    firewall.run("rm -f /tmp/config.cache")


def white_share(picture):
    small = picture.convert("L").histogram()
    return 100 * sum(small[225:]) / (picture.width * picture.height)


def shoot(browser, port, folder):
    folder.mkdir(parents=True, exist_ok=True)
    base, errors = "https://127.0.0.1:%d" % port, []
    page = browser.new_page(viewport={"width": 1440, "height": 900}, ignore_https_errors=True)
    page.on("response", lambda r: r.status >= 400 and "/ui/themes/" in r.url
            and errors.append("%d: %s" % (r.status, re.sub(r"^https://[^/]+", "", r.url))))

    def check(name):
        try:
            page.wait_for_load_state("networkidle", timeout=6000)
        except Error:
            pass  # pages with live data never become idle
        page.add_style_tag(content=visual.CALM)
        page.screenshot(path=folder / (name + ".png"))
        # These keep their orange on purpose: the logo, and charts that need many different colours.
        page.add_style_tag(content=".navbar-brand img, #fw-chart, #intf-stats { visibility: hidden !important; }")
        hidden = folder / "check.png"
        page.screenshot(path=hidden)
        with visual.Image.open(hidden) as picture:
            picture = picture.convert("RGB")
            orange, white = visual.orange_pixels(picture), white_share(picture)
        hidden.unlink()
        if not page.evaluate("[...document.styleSheets].some(s => (s.href || '').includes('/themes/secotron/'))"):
            errors.append("%s: does not use the theme" % name)
        if orange > visual.MAX_ORANGE:
            errors.append("%s: %d pixels of OPNsense orange" % (name, orange))
        if white > MAX_WHITE:
            errors.append("%s: %.1f%% is white" % (name, white))

    page.goto(base + "/")
    check("login")
    page.fill("#usernamefld", USER)
    page.fill("#passwordfld", PASSWORD)
    page.press("#passwordfld", "Enter")  # Playwright's WebKit puts mouse clicks in the wrong place on macOS 26
    page.wait_for_selector("#mainmenu", timeout=60000)
    for name, path in PAGES.items():
        answer = page.goto(base + path, wait_until="domcontentloaded", timeout=60000)
        if answer.status >= 400 or page.locator("#mainmenu").count() == 0:
            errors.append("%s: page not found" % name)
            continue
        check(name)
    page.close()
    return errors


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--browsers", nargs="+", default=["chromium", "firefox", "webkit"])
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    failed, start = False, time.time()

    def say(text):
        print("%4ds  %s" % (time.time() - start, text), flush=True)

    with tempfile.TemporaryDirectory(prefix="vm") as tmp, open(args.output / "console.log", "w") as log:
        firewall = Firewall(Path(tmp), log)
        try:
            say("OPNsense starts")
            firewall.login()
            say("OPNsense is ready")
            install(firewall, Path(tmp))
            say("install.sh passed")
            with sync_playwright() as playwright:
                for name in args.browsers:
                    browser = getattr(playwright, name).launch(args=["--disable-lcd-text"] if name == "chromium" else [])
                    errors = shoot(browser, firewall.port, args.output / name)
                    browser.close()
                    say("%s: %d pages, %d problems" % (name, len(PAGES) + 1, len(set(errors))))
                    for error in dict.fromkeys(errors):
                        failed = True
                        print("      %s: %s" % (name, error), flush=True)
        finally:
            firewall.stop()
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
