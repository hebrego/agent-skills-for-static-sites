"""Audit or generate a static site's XML sitemap without inventing dates."""
import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from datetime import date, datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, urljoin, urlsplit
from xml.sax.saxutils import escape

NS = "http://www.sitemaps.org/schemas/sitemap/0.9"

class Metadata(HTMLParser):
    def __init__(self):
        super().__init__()
        self.canonical = []
        self.noindex = False
        self.lastmod = None

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == "link" and "canonical" in (values.get("rel") or "").lower().split():
            self.canonical.append(values.get("href") or "")
        if tag == "meta":
            name = (values.get("name") or "").lower()
            value = values.get("content") or ""
            if name == "robots" and "noindex" in re.split(r"[,\s]+", value.lower()):
                self.noindex = True
            if name == "datemodified" and value:
                self.lastmod = value
        if values.get("data-lastmod"):
            self.lastmod = values["data-lastmod"]

def valid_date(value):
    if not isinstance(value, str):
        return False
    try:
        if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
            date.fromisoformat(value)
            return True
        if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}(?::[0-9]{2}(?:\.[0-9]+)?)?(?:Z|[+-][0-9]{2}:[0-9]{2})", value):
            return datetime.fromisoformat(value.replace("Z", "+00:00")).tzinfo is not None
    except ValueError:
        return False
    return False

def base_url(value):
    url = urlsplit(value)
    if url.scheme != "https" or not url.hostname or url.username or url.password or url.query or url.fragment or any(c.isspace() for c in value):
        raise ValueError("Use an absolute HTTPS base URL with no credentials, query or fragment.")
    return value.rstrip("/") + "/"

def pages(root, base, excludes=(), clean=False, dates=None):
    if not root.is_dir():
        raise ValueError("Site directory not found")
    base = base_url(base)
    entries, issues, seen = [], [], set()
    for file in sorted(root.rglob("*.html")):
        if file.is_symlink():
            continue
        relative = file.relative_to(root)
        rel = relative.as_posix()
        if any(part.startswith(".") for part in relative.parts) or any(relative.match(x) for x in excludes):
            continue
        tags = Metadata()
        tags.feed(file.read_text(encoding="utf-8"))
        if tags.noindex:
            continue
        if rel == "index.html":
            route = ""
        elif rel.endswith("/index.html"):
            route = rel[:-len("index.html")]
        elif clean:
            route = rel.removesuffix(".html") + "/"
        else:
            route = rel
        url = base + quote(route, safe="/")
        if url in seen:
            issues.append(f"Duplicate route: {url}")
            continue
        seen.add(url)
        if tags.canonical and [urljoin(url, x) for x in tags.canonical] != [url]:
            issues.append(f"Conflicting canonical metadata: {rel}")
        latest = (dates or {}).get(rel, tags.lastmod)
        if latest and not valid_date(latest):
            issues.append(f"Invalid lastmod: {rel}")
            latest = None
        entries.append((url, latest))
    return entries, issues

def audit_xml(path, base, expected):
    base = base_url(base)
    document = ET.parse(path).getroot()
    if document.tag != f"{{{NS}}}urlset":
        return ["Expected a sitemap urlset in the official namespace (not a sitemap index)."]
    urls, issues = set(), []
    for row in document.findall(f"{{{NS}}}url"):
        locs = row.findall(f"{{{NS}}}loc")
        loc = (locs[0].text or "").strip() if len(locs) == 1 else ""
        if not loc or not loc.startswith(base) or urlsplit(loc).fragment:
            issues.append(f"URL is outside the HTTPS site base or invalid: {loc!r}")
        if loc in urls:
            issues.append(f"Duplicate URL: {loc}")
        if loc:
            urls.add(loc)
        lastmod = row.findall(f"{{{NS}}}lastmod")
        if len(lastmod) > 1 or (lastmod and not valid_date((lastmod[0].text or "").strip())):
            issues.append(f"Invalid lastmod: {loc!r}")
    expected = set(expected)
    issues.extend(f"Missing URL: {url}" for url in sorted(expected - urls))
    issues.extend(f"Unexpected URL: {url}" for url in sorted(urls - expected))
    return issues

def render(entries):
    rows = []
    for url, lastmod in entries:
        modified = f"<lastmod>{escape(lastmod)}</lastmod>" if lastmod else ""
        rows.append(f"  <url><loc>{escape(url)}</loc>{modified}</url>")
    return '\n'.join(['<?xml version="1.0" encoding="UTF-8"?>', f'<urlset xmlns="{NS}">', *rows, "</urlset>"]) + '\n'

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--base", required=True)
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--audit", type=Path)
    output.add_argument("--output", type=Path)
    parser.add_argument("--clean", action="store_true", help="Use only if the host serves slash routes for .html files")
    parser.add_argument("--exclude", action="append", default=[], help="Relative file glob; repeat as needed")
    parser.add_argument("--dates", type=Path, help="JSON mapping from relative HTML path to known lastmod")
    args = parser.parse_args()
    try:
        dates = json.loads(args.dates.read_text(encoding="utf-8")) if args.dates else {}
        if not isinstance(dates, dict):
            raise ValueError("Dates must be a JSON object.")
        entries, issues = pages(args.root, args.base, args.exclude, args.clean, dates)
        if args.audit:
            issues.extend(audit_xml(args.audit, args.base, (url for url, _ in entries)))
            print(json.dumps({"pages": len(entries), "ok": not issues, "issues": issues}, indent=2))
        else:
            for issue in issues:
                print(issue, file=sys.stderr)
            xml = render(entries)
            if args.output:
                if not issues:
                    with args.output.open("x", encoding="utf-8") as file:
                        file.write(xml)
            else:
                print(xml, end="")
    except (OSError, ValueError, ET.ParseError) as exc:
        parser.error(str(exc))
    return 1 if issues else 0

if __name__ == "__main__":
    raise SystemExit(main())
