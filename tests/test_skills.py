import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for skill in ("static-url-cleanup", "static-sitemap", "canonical-redirect-check", "content-word-count"):
    sys.path.insert(0, str(ROOT / "skills" / skill / "scripts"))

from clean_urls import apply, plan, rewrite_links
from sitemap import audit_xml, pages, render
from check_redirects import check
from word_count import count_html

class SkillsTest(unittest.TestCase):
    def test_nested_migration_and_asset(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "guide").mkdir()
            (root / "index.html").write_text('<a href="guide/chapter.html?x=1#top">Chapter</a>', encoding="utf-8")
            (root / "guide/chapter.html").write_text('<img src="../logo.svg"><a href="../index.html#home">Home</a>', encoding="utf-8")
            (root / "logo.svg").write_text("<svg/>", encoding="utf-8")
            apply(root, plan(root))
            self.assertIn('guide/chapter/?x=1#top', (root / "index.html").read_text())
            page = (root / "guide/chapter/index.html").read_text()
            self.assertIn('../../logo.svg', page)
            self.assertIn('../../index.html#home', page)
            self.assertFalse((root / "guide/chapter.html").exists())

    def test_external_urls_and_comments_untouched(self):
        markup = '<a href="https://example.test/about.html">External</a><!-- <a href="about.html">Example</a> -->'
        self.assertEqual(markup, rewrite_links(markup, {"about.html": "about/index.html"}, "index.html"))

    def test_collision_changes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "about").mkdir()
            (root / "about/index.html").write_text("keep")
            (root / "about.html").write_text("old")
            with self.assertRaises(ValueError):
                apply(root, plan(root))
            self.assertEqual((root / "about/index.html").read_text(), "keep")
            self.assertEqual((root / "about.html").read_text(), "old")

    def test_sitemap_subpath_index_and_lastmod(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "guide").mkdir()
            (root / "guide/index.html").write_text('<main data-lastmod="2026-01-02">Example</main>')
            (root / "about.html").write_text("<main>About</main>")
            (root / "draft.html").write_text('<meta content="noindex, follow" name="robots">')
            base = "https://example.test/site"
            entries, issues = pages(root, base)
            self.assertEqual(issues, [])
            self.assertEqual(entries, [(base + "/about.html", None), (base + "/guide/", "2026-01-02")])
            target = root / "out.xml"
            target.write_text(render(entries), encoding="utf-8")
            self.assertEqual(audit_xml(target, base, (u for u, _ in entries)), [])
            target.write_text(render(entries + [(base + "/about.html", "2026-02-30")]), encoding="utf-8")
            self.assertEqual(len(audit_xml(target, base, (u for u, _ in entries))), 2)

    def test_four_redirect_variants(self):
        rows = json.loads((ROOT / "examples/redirect-fixture.json").read_text(encoding="utf-8"))
        report = check("example.test", fetch=lambda url, _: rows[url])
        self.assertEqual(len(report), 4)
        self.assertTrue(all(row["ok"] for row in report))

    def test_redirect_http_success_cannot_pass(self):
        result = check("www.example.test", "/guide/?q=one", fetch=lambda url, _: (200, None))
        self.assertEqual(sum(row["ok"] for row in result), 1)

    def test_redirect_never_requests_off_host(self):
        requests = []
        def fetch(url, _):
            requests.append(url)
            return 301, "https://different.test/"
        self.assertFalse(any(row["ok"] for row in check("example.test", fetch=fetch)))
        self.assertEqual(len(requests), 4)
        self.assertTrue(all("different.test" not in url for url in requests))

    def test_exact_299_and_300(self):
        self.assertFalse(count_html("<main>" + (" palabra" * 299) + "</main>")["pass"])
        self.assertTrue(count_html("<main>" + (" palabra" * 300) + "</main>")["pass"])

    def test_boilerplate_excluded(self):
        markup = "<header>" + (" word" * 400) + "</header><main>one two<nav>skip</nav><footer>skip</footer></main>"
        self.assertEqual(count_html(markup)["count"], 2)

if __name__ == "__main__":
    unittest.main()
