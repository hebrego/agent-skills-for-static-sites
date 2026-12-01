---
name: static-url-cleanup
description: Audit extension-bearing page URLs and build clean directory-index routes for an authorized static site. Use when migrating static HTML or checking the impact on relative links.
---

# Clean URLs

1. Confirm the site root, hosting URL convention and any subdirectory prefix. Use the directory-index approach only on hosts that serve `route/index.html` as `route/`.
2. Run `python skills/static-url-cleanup/scripts/clean_urls.py SITE` for a read-only move plan. Inspect destination collisions and existing links. Use `--apply` only in a disposable copy or a clean branch after reviewing the plan.
3. The helper rewrites supported quoted relative links in HTML by comparing each page's old and new locations, including page links and common assets, while retaining queries and anchors. Review root-relative links, same-site absolute links, canonical tags, CSS, script-generated links, srcset and HTML using base href separately; the helper is not a framework-aware HTML parser.
4. Test the changed site using the actual host's directory-index behavior before accepting the changes. Verify representative nested links and assets. Existing .html addresses do not automatically redirect: handle the old-to-new mapping in the host configuration and test it before deployment.
