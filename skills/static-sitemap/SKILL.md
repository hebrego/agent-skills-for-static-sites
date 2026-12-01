---
name: static-sitemap
description: Audit or create an XML sitemap for an authorized static site, with canonical HTTPS URLs and accurate lastmod dates when available.
---

# Static sitemap

1. Confirm the canonical HTTPS base including any deployment prefix. The helper uses existing filenames and directory indexes by default; use `--clean` only when the server actually serves slash URLs for flat HTML files.
2. Run `python skills/static-sitemap/scripts/sitemap.py SITE --base https://example.test/` for a preview. Add `--audit SITE/sitemap.xml` to compare an existing URL set, or `--output SITE/sitemap.new.xml` to write a new file without overwriting.
3. Exclude private, utility and non-indexable pages with `--exclude` globs. Supply known material content-change dates through `--dates` with a JSON object such as `{"guide/index.html":"2026-12-01"}`, or verified HTML metadata. Omit unknown dates; do not use the scan date.
4. Report missing/unexpected URLs, duplicates, canonical conflicts and invalid dates. Local checks cannot confirm live status codes, robots.txt or indexing.
