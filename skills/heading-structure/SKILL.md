---
name: heading-structure
description: Audit static HTML heading structure for exactly one H1 per page and skipped heading levels. Use before publishing a static site or reviewing a page's accessibility and content hierarchy.
---

# Check heading structure

1. Choose an HTML file or the generated site directory. Audit the published output, not layout fragments or source templates.
2. From the skill directory, run (or use the full script path):

   ```text
   python scripts/check_headings.py path/to/site
   ```

3. Report each failing page, the line of each offending heading, and the smallest markup change that restores a logical outline. A single page-level heading should use `<h1>`; use `<h2>` for sections and `<h3>` for their subsections. Do not select heading ranks for their visual sizes. Ask before editing unless the user has already requested fixes.
4. If you make an authorized change, rebuild the site and run the same audit again.

A page must have exactly one `<h1>`. Its first heading should be that H1. Deeper headings must not skip ranks: `H1 → H3` and `H2 → H4` fail; returning to a shallower heading, such as `H4 → H2`, is allowed. The current outline resets on an H1. The checker scans UTF-8 `.html` and `.htm` files. It ignores comments and inert template and text content. Exit codes: 0 for a clean audit, 1 for violations, 2 for invalid input or a read error.

This is a source audit, not a full accessibility test. It does not execute JavaScript, resolve CSS visibility, interpret ARIA headings, or emulate a browser's recovery of invalid markup. For dynamic headings or visually hidden duplicate markup, confirm in the rendered page.
