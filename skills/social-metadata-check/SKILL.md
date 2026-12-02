---
name: social-metadata-check
description: Audit local static HTML for Open Graph and X Card metadata, missing fields, invalid preview URLs, and explicit or fallback X fields.
---

# Audit Open Graph and X Card metadata

## Run the audit

Point the read-only script at a generated UTF-8 HTML page or the site's static output directory. Run from the installed skill directory or adjust the script path to match your workspace.

~~~sh
python scripts/check_social.py path/to/built-site
python scripts/check_social.py path/to/page.html --require-explicit-x
~~~

No network access, API credentials, or third-party Python packages are needed. Exit **0** means all pages passed, **1** means at least one page has findings, and **2** means input was invalid or not readable.

## Interpret findings

- Place Open Graph tags in the page's explicit `<head>` using `property=`: `og:title`, `og:type`, `og:image`, and `og:url`. This repository's audit also expects a non-empty `og:description`, which the [Open Graph protocol](https://ogp.me/) recommends rather than requires.
- Use the same explicit head for X tags. Keep the `twitter:` prefix and use `name=`, even though the platform is now called X. The audit expects an explicit `twitter:card` to make the intended card type clear. With the default audit policy, a valid Open Graph title, description, and image can supply the corresponding absent X fields. Use `--require-explicit-x` when the project requires separate X fields.
- Use absolute HTTP(S) image and page URLs. For production, prefer the final canonical HTTPS URL and publicly accessible images approved for sharing. A clean URL is fine. Multiple ordered `og:image` entries are allowed; the first is preferred.
- Review each reported page and line. Shared failures often point to the same build template; report them together. Do not invent the intended title, description, image, or canonical URL. If asked to fix findings, change the source template or page, rebuild, and rerun the audit.

This is a static markup check, not a platform emulator: it does not fetch URLs, render cards, execute JavaScript, verify image dimensions or reachability, or validate app- and player-specific tags. A pass is not proof that a crawler will display the card. For generated markup, run the audit after the build, not against template source.
