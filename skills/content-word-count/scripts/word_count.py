import argparse
import re
import unicodedata
from html.parser import HTMLParser
from pathlib import Path


WORD = re.compile(r"[^\W_]+(?:['’][^\W_]+)*")
EXCLUDED = {"head", "header", "footer", "nav", "script", "style", "template"}
VOID = set("area base br col embed hr img input link meta param source track wbr".split())
BREAK = set(
    "address article aside blockquote br caption dd details dialog div dl dt "
    "fieldset figcaption figure form h1 h2 h3 h4 h5 h6 hr li main ol p pre "
    "section summary table tbody td th thead tr ul".split()
)
SEMANTIC = {"main", "article"}


class Counter(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack = []
        self.has_body = False
        self.has_semantic = [False, False]
        self.all_text = [[], []]
        self.semantic_text = [[], []]

    def _context(self):
        # Each frame inherits its parent's visibility and scope.
        return self.stack[-1][1:] if self.stack else (False, False, False)

    def _append(self, data):
        excluded, in_body, semantic = self._context()
        if not excluded:
            self.all_text[in_body].append(data)
            if semantic:
                self.semantic_text[in_body].append(data)

    def handle_starttag(self, tag, attrs):
        excluded, in_body, semantic = self._context()
        attributes = dict(attrs)
        hidden = (
            tag in EXCLUDED
            or "hidden" in attributes
            or (attributes.get("aria-hidden") or "").strip().lower() == "true"
        )
        if tag in BREAK or hidden:
            self._append(" ")
        if tag in VOID:
            return
        in_body = in_body or tag == "body"
        self.has_body = self.has_body or tag == "body"
        excluded = excluded or hidden
        semantic = semantic or tag in SEMANTIC
        if semantic and not excluded:
            self.has_semantic[in_body] = True
        self.stack.append((tag, excluded, in_body, semantic))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        for index in range(len(self.stack) - 1, -1, -1):
            if self.stack[index][0] == tag:
                _, excluded, _, _ = self.stack[index]
                if tag in BREAK:
                    self._append(" ")
                del self.stack[index:]
                if tag in BREAK or excluded:
                    self._append(" ")
                break

    def handle_data(self, data):
        self._append(data)

    def count(self):
        body = self.has_body
        parts = self.semantic_text[body] if self.has_semantic[body] else self.all_text[body]
        copy = unicodedata.normalize("NFC", "".join(parts))
        return len(WORD.findall(copy))


def count_html(text):
    parser = Counter()
    parser.feed(text)
    parser.close()
    n = parser.count()
    return {
        "count": n,
        "pass": n >= 300,
        "shortfall": max(0, 300 - n),
        "used_main_or_article": parser.has_semantic[parser.has_body],
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("html", type=Path)
    args = ap.parse_args()
    print(count_html(args.html.read_text(encoding="utf-8")))
