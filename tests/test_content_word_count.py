import ast
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/content-word-count/scripts/word_count.py"
sys.path.insert(0, str(SCRIPT.parent))

from word_count import count_html


class ContentWordCountTest(unittest.TestCase):
    def test_falls_back_to_body_without_counting_page_chrome(self):
        html = (
            "<html><head><title>Do not count</title></head><body>"
            "<header>skip</header><nav>skip</nav><section>"
            + " palabra" * 300
            + "</section><footer>skip</footer></body></html>"
        )
        self.assertEqual(count_html(html), {
            "count": 300, "pass": True, "shortfall": 0, "used_main_or_article": False,
        })

    def test_falls_back_to_fragment_and_ignores_excluded_semantic_elements(self):
        html = (
            "<template><main>skip</main></template>"
            "<article hidden>skip</article><p>Dos palabras</p>"
        )
        self.assertEqual(count_html(html), {
            "count": 2, "pass": False, "shortfall": 298, "used_main_or_article": False,
        })

    def test_visible_semantic_content_takes_precedence_and_is_not_double_counted(self):
        html = "<body>outside<main>one<article>two</article></main>outside</body>"
        self.assertEqual(count_html(html)["count"], 2)
        self.assertTrue(count_html(html)["used_main_or_article"])

    def test_void_elements_cannot_keep_hidden_scope_open(self):
        html = (
            "<body><main><div aria-hidden=' TRUE '><img src='x'>skip</div>"
            "<img hidden src='y'><br/><p>Dos palabras</p></main></body>"
        )
        self.assertEqual(count_html(html)["count"], 2)

    def test_unmatched_end_tag_cannot_pop_visible_scope(self):
        self.assertEqual(count_html("<main><div>one</span> two</div></main>")["count"], 2)

    def test_unicode_punctuation_and_inline_markup(self):
        html = "<main>— ¡Ca<em>fé</em>! cafe\u0301 l’amour 42 😊 __</main>"
        self.assertEqual(count_html(html)["count"], 4)

    def test_cli_does_not_let_punctuation_pass_299_word_page(self):
        with tempfile.TemporaryDirectory() as tmp:
            page = Path(tmp) / "page.html"
            page.write_text("<main>" + " palabra" * 299 + " —</main>", encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(SCRIPT), str(page)],
                check=True, capture_output=True, text=True,
            )
        self.assertEqual(ast.literal_eval(result.stdout), {
            "count": 299, "pass": False, "shortfall": 1, "used_main_or_article": True,
        })


if __name__ == "__main__":
    unittest.main()
