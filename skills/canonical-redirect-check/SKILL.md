---
name: canonical-redirect-check
description: Check HTTP and HTTPS on apex and www against the canonical HTTPS host for an authorized static site. Use before or after a domain migration or redirect change.
---

# Canonical HTTPS redirects

Ask for the exact canonical hostname and one useful public path. Confirm the requester controls or is authorized to check both variants. Do not use credentials, private paths or sensitive query data.

- Offline example: run `python skills/canonical-redirect-check/scripts/check_redirects.py --fixture examples/redirect-fixture.json --canonical-host example.test` from the repository root.
- On an authorized site, use `--live --canonical-host example.test --path '/guide/?ref=demo'`, replacing the example host and path. Run the home page and a nested public URL separately when relevant.
- Review each hop and terminal status. A terminal page must be 2xx on the chosen HTTPS host. Flag temporary redirects, missing redirects, loops, changes to path/query, TLS or DNS errors, and external targets. Never follow off-host redirects and never disable certificate checks.
- Report results as one row per starting variant plus the next action. An offline pass verifies only the fixture.
