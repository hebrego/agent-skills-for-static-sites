"""Audit share-preview metadata in local static HTML without network access."""

import argparse
from collections import defaultdict
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

OG_FIELDS = ("og:title", "og:type", "og:image", "og:url", "og:description")
X_FALLBACK = {
    "twitter:title": "og:title",
    "twitter:description": "og:description",
    "twitter:image": "og:image",
}
CARD_TYPES = {"summary", "summary_large_image", "app", "player"}
URL_FIELDS = {"og:image", "og:url", "twitter:image"}


def absolute_web_url(value):
    if any(c.isspace() or ord(c) < 32 or ord(c) == 127 for c in value) or "\\" in value:
        return False
    try:
        url = urlsplit(value)
        _ = url.port  # Reject malformed and out-of-range ports.
        return (
            url.scheme in {"http", "https"}
            and bool(url.hostname)
            and url.username is None
            and url.password is None
        )
    except ValueError:
        return False


class PreviewParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.in_head = False
        self.in_body = False
        self.template_depth = 0
        self.ignored = None
        self.fields = defaultdict(list)
        self.issues = []

    def handle_starttag(self, tag, attrs):
        if self.ignored is not None:
            return
        if tag in {"title", "textarea", "noscript", "script", "style"}:
            self.ignored = tag
            return
        if tag == "template":
            self.template_depth += 1
            return
        if self.template_depth:
            return
        if tag == "head" and not self.in_body:
            self.in_head = True
        elif tag == "body":
            self.in_head = False
            self.in_body = True
        if tag != "meta":
            return

        line, _ = self.getpos()
        values = dict(attrs)
        keys = [
            (attr, value.strip().lower())
            for attr, value in attrs
            if attr in {"name", "property"} and value
            and value.strip().lower().startswith(("og:", "twitter:"))
        ]
        for attr, key in keys:
            expected = "property" if key.startswith("og:") else "name"
            if attr != expected:
                self.issues.append(f"line {line}: {key} should use {expected}=, not {attr}=.")
                continue
            if not self.in_head:
                self.issues.append(f"line {line}: {key} belongs inside <head>.")
                continue
            value = (values.get("content") or "").strip()
            self.fields[key].append((line, value))
            if not value:
                self.issues.append(f"line {line}: {key} has missing or empty content.")
            elif key in URL_FIELDS and not absolute_web_url(value):
                self.issues.append(f"line {line}: {key} must contain an absolute HTTP(S) URL without credentials.")
        if keys and any(sum(a == attr for a, _ in attrs) > 1 for attr in ("name", "property", "content")):
            self.issues.append(f"line {line}: social metadata has a duplicate HTML attribute.")

    def handle_startendtag(self, tag, attrs):
        if self.ignored is not None or tag == "template":
            return
        self.handle_starttag(tag, attrs)
        if tag != "meta":
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if self.ignored is not None:
            if tag == self.ignored:
                self.ignored = None
            return
        if tag == "template":
            self.template_depth = max(self.template_depth - 1, 0)
        elif tag == "head" and not self.template_depth:
            self.in_head = False


def audit(html, require_explicit_x=False):
    parser = PreviewParser()
    parser.feed(html)
    parser.close()
    issues = parser.issues

    def first(key):
        entries = parser.fields.get(key)
        return entries[0][1] if entries else ""

    for key in (*OG_FIELDS, "twitter:card"):
        if key not in parser.fields:
            issues.append(f"Missing {key} in <head>.")
    for key in (*OG_FIELDS, "twitter:card", *X_FALLBACK):
        # Open Graph supports repeated images as an ordered list.
        if key != "og:image" and len(parser.fields.get(key, [])) > 1:
            issues.append(f"Multiple {key} entries; keep one unambiguous value.")
    card = first("twitter:card")
    if card and card not in CARD_TYPES:
        issues.append("Invalid twitter:card; expected summary, summary_large_image, app, or player.")
    for key, fallback in X_FALLBACK.items():
        if key in parser.fields:
            # An explicitly empty field is already reported; don't assume it falls back.
            continue
        if require_explicit_x:
            issues.append(f"Missing {key} in <head> (explicit X tags required).")
        elif not first(fallback):
            issues.append(f"Missing {key} in <head> and no usable {fallback} fallback.")
    return issues


def html_files(path):
    if path.is_file() and path.suffix.lower() in {".html", ".htm"}:
        return [path]
    if path.is_dir():
        return sorted(
            file for file in path.rglob("*")
            if file.suffix.lower() in {".html", ".htm"} and file.is_file()
            and not file.is_symlink()
        )
    return []


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("path", type=Path, help="UTF-8 HTML file or directory, scanned recursively")
    cli.add_argument("--require-explicit-x", action="store_true", help="Require X title, description, and image tags")
    args = cli.parse_args()
    try:
        pages = html_files(args.path)
    except OSError as exc:
        cli.exit(2, f"{exc}\n")
    if not pages:
        cli.exit(2, f"No HTML files found at {args.path}.\n")
    failed = unreadable = 0
    for page in pages:
        try:
            issues = audit(page.read_text(encoding="utf-8-sig"), args.require_explicit_x)
        except (OSError, UnicodeError) as exc:
            print(f"{page}: could not read UTF-8 HTML: {exc}")
            unreadable += 1
            continue
        if issues:
            failed += 1
            for issue in issues:
                print(f"{page}: {issue}")
    print(f"{len(pages) - failed - unreadable}/{len(pages)} HTML pages passed; "
          f"{failed} with findings, {unreadable} unreadable.")
    return 2 if unreadable else int(bool(failed))


if __name__ == "__main__":
    raise SystemExit(main())
