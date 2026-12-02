from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "skills/heading-structure/scripts/check_headings.py"


class TestHeadingStructure(unittest.TestCase):
    def check(self, html):
        with TemporaryDirectory() as directory:
            page = Path(directory) / "page.html"
            page.write_text(html, encoding="utf-8")
            return self.run_cli(page)

    def run_cli(self, path):
        return subprocess.run([sys.executable, str(SCRIPT), str(path)], text=True, capture_output=True, check=False)

    def test_subsections_and_shallower_return(self):
        result = self.check("<h1>Title</h1><h2>A</h2><h3>B</h3><h4>C</h4><h2>D</h2><h3>E</h3>")
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_zero_and_multiple_h1(self):
        for html, count in (("<p>No heading</p>", 0), ("<h1>One</h1>\n<H1>Two</H1>", 2)):
            with self.subTest(count=count):
                result = self.check(html)
                self.assertEqual(result.returncode, 1)
                self.assertIn(f"found {count}", result.stdout)

    def test_skips_report_location(self):
        result = self.check("<h1>Title</h1>\n<h3>Orphan</h3>\n<h2>Section</h2>\n<h4>Skipped</h4>")
        self.assertEqual(result.returncode, 1)
        self.assertIn(":2: Heading rank jumps from H1 to H3", result.stdout)
        self.assertIn(":4: Heading rank jumps from H2 to H4", result.stdout)

    def test_heading_before_h1_does_not_pass(self):
        result = self.check("<h3>Orphan</h3><h1>Title</h1>")
        self.assertEqual(result.returncode, 1)
        self.assertIn("First heading is H3", result.stdout)

    def test_inert_markup_is_ignored(self):
        result = self.check("""<title><h1>Text</h1></title>
        <!-- <h1>Comment</h1> -->
        <template><template><h1>Nested</h1></template><h6>Example</h6></template>
        <script>const example = "<h1>Example</h1>";</script>
        <textarea><h1>Text</h1></textarea><h1>Real title</h1>""")
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_recursive_audit_counts_h1_per_page(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "index.html").write_text("<h1>Home</h1>", encoding="utf-8")
            (root / "nested").mkdir()
            (root / "nested" / "article.HTM").write_text("<p>No title</p>", encoding="utf-8")
            (root / "not-a-page.txt").write_text("", encoding="utf-8")
            result = self.run_cli(root)
            self.assertEqual(result.returncode, 1)
            self.assertIn("article.HTM", result.stdout)
            self.assertIn("Checked 2 page(s); 1", result.stdout)

    def test_empty_directory_is_not_a_pass(self):
        with TemporaryDirectory() as directory:
            result = self.run_cli(directory)
            self.assertEqual(result.returncode, 2)
            self.assertIn("no HTML files", result.stderr)
