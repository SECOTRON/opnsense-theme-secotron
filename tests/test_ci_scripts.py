"""Tests the scripts that follow OPNsense releases."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts" / "ci"))
import opnsense_version  # noqa: E402
import upstream_report  # noqa: E402


class Version(unittest.TestCase):
    def newest(self, *tags):
        return opnsense_version.newest("abc\trefs/tags/%s\n" % tag for tag in tags)

    def test_numbers_not_text(self):
        self.assertEqual(self.newest("26.7.9", "26.7.11", "26.7.2", "26.1.12"), "26.7.11")

    def test_candidate_comes_before_its_release(self):
        self.assertEqual(self.newest("26.7.11", "27.1.r", "27.1.r1"), "27.1.r1")
        self.assertEqual(self.newest("27.1.r2", "27.1"), "27.1")

    def test_other_tags_are_ignored(self):
        self.assertEqual(self.newest("26.7", "27.1.b", "v99", "99.1-test", "27.1.b_12"), "26.7")


class Report(unittest.TestCase):
    def report(self, old, new):
        with tempfile.TemporaryDirectory() as tmp:
            for name, css in (("old", old), ("new", new)):
                folder = Path(tmp, name, "build", "css")
                folder.mkdir(parents=True)
                (folder / "main.css").write_text(css, encoding="utf-8")
            return upstream_report.report(Path(tmp, "old"), Path(tmp, "new"))

    def test_new_colours(self):
        kept = self.report("a { color: #f05050; }", "a { color: #f05050; }\nb { color: #00ff00; }\ni { color: #ea7105; }")
        kept = kept.split("<details>")[0]
        self.assertIn("color: #00ff00", kept)
        self.assertNotIn("#ea7105", kept, "the build changes orange")
        self.assertNotIn("#f05050", kept, "not new")

    def test_no_change(self):
        text = self.report("a { color: #fff; }", "a { color: #fff; }")
        self.assertIn("| Changed | none |", text)
        self.assertNotIn("<details>", text)

    def test_long_diff_is_cut(self):
        text = self.report("", "\n".join("a%d { top: 0; }" % i for i in range(1000)))
        self.assertIn("more lines are not shown", text)
        self.assertLess(len(text.splitlines()), 400)


if __name__ == "__main__":
    unittest.main()
