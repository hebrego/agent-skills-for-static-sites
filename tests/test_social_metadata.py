"""Offline regression tests for the social metadata CLI and audit."""

import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "skills/social-metadata-check/scripts/check_social.py"
SPEC = importlib.util.spec_from_file_location("check_social", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)

HEAD = """<meta property="og:title" content="An &amp; example">
<meta property="og:type" content="website">
<meta property="og:description" content="A preview description">
<meta property="og:image" content="https://example.test/images/preview.png">
<meta property="og:url" content="https://example.test/about">
<meta name="twitter:card" content="summary_large_image">"""


def page(head=HEAD, body=""):
    return f"<!doctype html><html><head>{head}</head><body>{body}</body></html>"


class SocialMetadataTests(unittest.TestCase):
    def test_default_accepts_og_fallback_and_ordered_images(self):
        second = '<meta property="og:image" content="https://example.test/second.png">'
        self.assertEqual(MODULE.audit(page(HEAD + second)), [])

    def test_strict_x_distinguishes_fallbacks_and_explicit_values(self):
        self.assertEqual(len(MODULE.audit(page(), require_explicit_x=True)), 3)
        explicit = (
            '<meta name="twitter:title" content="X title">'
            '<meta name="twitter:description" content="X description">'
            '<meta name="twitter:image" content="https://example.test/x.png">'
        )
        self.assertEqual(MODULE.audit(page(HEAD + explicit), require_explicit_x=True), [])

    def test_empty_override_unknown_card_and_relative_image(self):
        broken = HEAD.replace("summary_large_image", "enormous").replace(
            "https://example.test/images/preview.png", "/images/preview.png"
        )
        broken += '<meta name="twitter:title" content=" ">'
        issues = "\n".join(MODULE.audit(page(broken)))
        self.assertIn("Invalid twitter:card", issues)
        self.assertIn("og:image must contain an absolute HTTP(S) URL", issues)
        self.assertIn("twitter:title has missing or empty content", issues)

    def test_ignores_comments_titles_and_inert_templates_and_flags_body_tags(self):
        og = '<meta property="og:title" content="Not in the head">'
        remaining = HEAD.split("\n", 1)[1]
        head = f"<!-- {og} --><template>{og}</template><title>{og}</title>{remaining}"
        issues = "\n".join(MODULE.audit(page(head, og)))
        self.assertIn("Missing og:title", issues)
        self.assertIn("og:title belongs inside <head>", issues)

    def test_wrong_attribute_and_duplicate_value(self):
        broken = HEAD.replace('name="twitter:card"', 'property="twitter:card"')
        broken += '<meta property="og:title" content="Duplicate">'
        issues = "\n".join(MODULE.audit(page(broken)))
        self.assertIn("twitter:card should use name=", issues)
        self.assertIn("Multiple og:title", issues)

    def test_cli_recursive_finds_case_insensitive_suffix_and_reports_bad_page(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "nested").mkdir()
            (root / "nested" / "index.HTM").write_text(page(), encoding="utf-8")
            (root / "broken.html").write_text(page(""), encoding="utf-8")
            run = subprocess.run(
                [sys.executable, str(SCRIPT), str(root)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(run.returncode, 1, run.stderr)
            self.assertIn("broken.html: Missing og:title", run.stdout)
            self.assertIn("1/2 HTML pages passed", run.stdout)


if __name__ == "__main__":
    unittest.main()
