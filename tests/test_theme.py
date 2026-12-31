"""Builds and installs the theme from the real opnsense-dark theme. Run with `make test`."""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.dom.minidom
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DARK = Path(os.environ["OPNSENSE_DARK"])
LION = ROOT / "logos" / "secotron"
sys.path.insert(0, str(ROOT))
import build_theme  # noqa: E402


class Case(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.tmp = Path(folder.name)


class Recolour(unittest.TestCase):
    def convert(self, css):
        return build_theme.convert(css)

    def test_orange_and_grey_change(self):
        self.assertNotIn("#ea7105", self.convert("a { color: #ea7105; }"))
        self.assertIn("#091c38", self.convert("a { background: #141414; }"))

    def test_colours_with_a_meaning_stay(self):
        for colour in ("#f05050", "#9bd275", "#f0ad4e"):
            self.assertIn(colour, self.convert("a { color: %s; }" % colour))

    def test_embedded_data_stays(self):
        css = 'a { background: url("data:image/svg+xml,%23141414#141414"); }'
        self.assertEqual(self.convert(css), css)


class Build(Case):
    def build(self, *logos):
        out = self.tmp / "secotron"
        subprocess.run([sys.executable, "-B", ROOT / "build_theme.py", DARK, out, *logos], check=True)
        return out / "build"

    def test_every_upstream_stylesheet_is_built(self):
        css = self.build() / "css"
        self.assertEqual(sorted(p.name for p in css.iterdir()), sorted(p.name for p in (DARK / "build/css").iterdir()))
        for path in css.glob("*.css"):
            text = path.read_text(encoding="utf-8")
            self.assertEqual(text.count("{"), text.count("}"), path.name)
            self.assertNotIn("/themes/opnsense-dark/", text, path.name)

    def test_own_files_exist(self):
        """Our own rules may only point to files that are in the theme."""
        build = self.build()
        text = (build / "css/main.css").read_text(encoding="utf-8")
        own = re.findall(r'url\("?(\.\./(?:images/charts\.svg|fonts/inter/)[^")]*)', text)
        self.assertTrue(own)
        for url in own:
            self.assertTrue((build / "css" / re.split("[?#]", url)[0]).is_file(), url)

    def test_filters_exist(self):
        svg = xml.dom.minidom.parse(str(ROOT / "images/charts.svg"))
        ids = {node.getAttribute("id") for node in svg.getElementsByTagName("filter")}
        used = set(re.findall(r"charts\.svg#(\w+)", (ROOT / "secotron.css").read_text(encoding="utf-8")))
        self.assertLessEqual(used, ids)

    def test_original_logo_is_unchanged(self):
        images = self.build() / "images"
        for name in ("default-logo.svg", "icon-logo.svg", "favicon.png"):
            self.assertEqual((images / name).read_bytes(), (DARK / "build/images" / name).read_bytes(), name)

    def test_lion_replaces_the_logo(self):
        images = self.build(LION) / "images"
        self.assertEqual((images / "default-logo.png").read_bytes(), (LION / "default-logo.png").read_bytes())
        self.assertFalse((images / "default-logo.svg").exists())


class Install(Case):
    def setUp(self):
        super().setUp()
        self.themes = self.tmp / "themes"
        shutil.copytree(DARK, self.themes / "opnsense-dark")
        # The real installer, with the paths and the owner of a firewall replaced.
        script = (ROOT / "install.sh").read_text(encoding="utf-8")
        for old, new in (
            ('here=$(cd "$(dirname "$0")" && pwd)', "here='%s'" % ROOT),
            ("themes=/usr/local/opnsense/www/themes", "themes='%s'" % self.themes),
            ("/usr/local/bin/python3", "'%s' -B" % sys.executable),
            ("chown -R root:wheel", ": chown"),
        ):
            self.assertEqual(script.count(old), 1, old)
            script = script.replace(old, new)
        self.script = self.tmp / "install.sh"
        self.script.write_text(script, encoding="utf-8")

    def install(self, *args):
        return subprocess.run(["sh", self.script, *args], capture_output=True, text=True, check=False)

    def test_install_twice(self):
        for _ in range(2):
            result = self.install()
            self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((self.themes / "secotron/build/css/main.css").is_file())

    def test_wrong_logo_keeps_the_installed_theme(self):
        self.assertEqual(self.install("secotron").returncode, 0)
        for name in ("missing", "../secotron", ""):
            self.assertEqual(self.install(name).returncode, 1, name)
        self.assertTrue((self.themes / "secotron/build/images/default-logo.png").is_file())

    def test_needs_opnsense_dark(self):
        shutil.rmtree(self.themes / "opnsense-dark")
        self.assertEqual(self.install().returncode, 1)


if __name__ == "__main__":
    unittest.main()
