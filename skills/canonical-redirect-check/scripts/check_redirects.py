"""Check canonical redirects for a single authorized apex and www pair."""
import argparse
import json
import re
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

REDIRECTS = {301, 302, 303, 307, 308}

def hosts(canonical):
    canonical = canonical.lower()
    apex = canonical.removeprefix("www.")
    labels = apex.split(".")
    if len(labels) < 2 or not labels[-1].isalpha() or any(not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", part) for part in labels):
        raise ValueError("Provide a DNS hostname without scheme, port, or path.")
    return canonical, (apex, "www." + apex)

def request_once(url, timeout):
    class NoRedirect(HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            return None
    request = Request(url, headers={"User-Agent": "StaticSiteRedirectCheck/1.0"})
    try:
        with build_opener(NoRedirect()).open(request, timeout=timeout) as response:
            return response.status, response.headers.get("Location")
    except HTTPError as response:
        with response:
            return response.code, response.headers.get("Location")

def check(canonical, path="/", fetch=request_once, timeout=5):
    canonical, pair = hosts(canonical)
    requested = urlsplit(path)
    if not path.startswith("/") or path.startswith("//") or requested.fragment or any(c.isspace() or c == chr(92) for c in path):
        raise ValueError("Provide a site-relative path and optional query, without a fragment.")
    results = []
    for host in pair:
        for scheme in ("http", "https"):
            start = f"{scheme}://{host}{path}"
            url = start
            seen = set()
            hops, issues = [], []
            final = None
            for _ in range(6):
                try:
                    parsed = urlsplit(url)
                    if parsed.scheme not in {"http", "https"} or parsed.hostname not in pair or parsed.netloc.lower() not in pair or parsed.fragment or any(c.isspace() or c == chr(92) for c in url):
                        issues.append("Disallowed redirect target")
                        break
                    if url in seen:
                        issues.append("Redirect loop")
                        break
                    seen.add(url)
                    status, location = fetch(url, timeout)
                except (OSError, URLError, ValueError, KeyError) as exc:
                    issues.append(f"Request failed: {exc}")
                    break
                hops.append({"url": url, "status": status, "location": location})
                if status not in REDIRECTS:
                    final = status
                    if not (200 <= status < 300 and parsed.scheme == "https" and parsed.hostname == canonical):
                        issues.append("Final response is not a successful canonical HTTPS page")
                    if (parsed.path or "/", parsed.query) != (requested.path, requested.query):
                        issues.append("Path or query changed")
                    break
                if status not in {301, 308}:
                    issues.append("Temporary redirect")
                if not location:
                    issues.append("Missing Location")
                    break
                target = urljoin(url, location)
                if parsed.scheme == "https" and urlsplit(target).scheme != "https":
                    issues.append("HTTPS downgrade")
                    break
                url = target
            else:
                issues.append("Redirect hop limit exceeded")
            results.append({"start": start, "chain": hops, "final_status": final, "ok": not issues, "issues": issues})
    return results

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--fixture", type=Path)
    mode.add_argument("--live", action="store_true", help="Only for a site you are authorized to check")
    parser.add_argument("--canonical-host", required=True)
    parser.add_argument("--path", default="/")
    args = parser.parse_args()
    try:
        if args.live:
            results = check(args.canonical_host, args.path)
        else:
            rows = json.loads(args.fixture.read_text(encoding="utf-8"))
            results = check(args.canonical_host, args.path, lambda url, _: tuple(rows[url]))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(results, indent=2))
    return 0 if all(row["ok"] for row in results) else 1

if __name__ == "__main__":
    raise SystemExit(main())
