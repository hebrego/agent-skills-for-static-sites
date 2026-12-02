"""Audit native H1–H6 headings in UTF-8 static HTML."""
import argparse
from html.parser import HTMLParser
from pathlib import Path
import sys


HEADINGS = {f"h{level}": level for level in range(1, 7)}
TEXT_CONTAINERS = {"title", "textarea", "xmp", "iframe", "noembed", "noframes", "noscript"}
HTML_SUFFIXES = {".html", ".htm"}


class HeadingParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.headings: list[tuple[int, int]] = []
        self.template_depth = 0
        self.text_container = None

    def handle_starttag(self, tag, attrs):
        if self.text_container is not None:
            return
        if tag in TEXT_CONTAINERS:
            self.text_container = tag
        elif tag == "template":
            self.template_depth += 1
        elif self.template_depth == 0 and tag in HEADINGS:
            self.headings.append((HEADINGS[tag], self.getpos()[0]))

    def handle_startendtag(self, tag, attrs):
        # These are not void HTML elements; a trailing slash does not close them.
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if self.text_container is not None:
            if self.text_container == tag:
                self.text_container = None
            return
        if tag == "template" and self.template_depth:
            self.template_depth -= 1


def audit(html: str) -> list[tuple[int | None, str]]:
    parser = HeadingParser()
    parser.feed(html)
    parser.close()
    violations = []
    h1_lines = [line for level, line in parser.headings if level == 1]
    if len(h1_lines) != 1:
        lines = ", ".join(map(str, h1_lines))
        suffix = f" (lines {lines})" if lines else ""
        violations.append((None, f"Expected exactly one H1; found {len(h1_lines)}{suffix}."))
    previous = None
    for level, line in parser.headings:
        if previous is None and level != 1:
            violations.append((line, f"First heading is H{level}; expected H1."))
        elif previous is not None and level > previous + 1:
            violations.append((line, f"Heading rank jumps from H{previous} to H{level}; expected H{previous + 1} first."))
        previous = level
    return violations


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, help="HTML file or generated site directory")
    args = parser.parse_args(argv)
    path = args.path
    try:
        if path.is_dir():
            pages = sorted(p for p in path.rglob("*") if p.suffix.lower() in HTML_SUFFIXES and p.is_file())
        else:
            pages = [path] if path.is_file() and path.suffix.lower() in HTML_SUFFIXES else []
        if not pages:
            parser.error(f"no HTML files found at {path}")
        violations = 0
        for page in pages:
            for line, message in audit(page.read_text(encoding="utf-8-sig")):
                location = f"{page}:{line}" if line is not None else str(page)
                print(f"{location}: {message}")
                violations += 1
    except (OSError, UnicodeError) as exc:
        parser.error(str(exc))
    print(f"Checked {len(pages)} page(s); {violations} heading violation(s).")
    return 1 if violations else 0


if __name__ == "__main__":
    sys.exit(main())
