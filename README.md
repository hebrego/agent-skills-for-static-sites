# Agent Skills for Static Sites

Four reusable Agent Skills for reviewing a static site before release. Each skill includes a `SKILL.md` playbook, a runnable Python script with no third-party dependencies, and reproducible examples in this repository.

| Skill | Use it to |
| --- | --- |
| [Clean URLs](skills/static-url-cleanup/SKILL.md) | Plan and apply a directory-index migration in a test copy; preserve supported relative links, asset paths, queries and fragments. |
| [XML sitemap](skills/static-sitemap/SKILL.md) | Audit coverage or create a canonical HTTPS sitemap with known content-change dates. |
| [Canonical HTTPS](skills/canonical-redirect-check/SKILL.md) | Check apex and www over HTTP and HTTPS against the chosen canonical host. |
| [Content word count](skills/content-word-count/SKILL.md) | Check for at least 300 words of main copy, excluding navigation, header and footer. |

## Quick start

From the repository root, run these commands with Python 3.10 or newer. No packages, accounts or keys are required for the examples.

~~~text
python skills/static-url-cleanup/scripts/clean_urls.py examples/nested-site
python skills/static-sitemap/scripts/sitemap.py examples/nested-site --base https://example.test
python skills/canonical-redirect-check/scripts/check_redirects.py --fixture examples/redirect-fixture.json --canonical-host example.test
python skills/content-word-count/scripts/word_count.py examples/nested-site/about.html
python -m unittest discover -s tests -v
~~~

The first command previews moves; the second prints XML; the third uses fictional responses. The short About fixture is expected to fail the 300-word check. See the individual skill pages for apply, audit, and live usage. The HTTPS live check is for sites you have permission to test. These tools do not deploy changes or guarantee search rankings.

## Why the skills include scripts

The playbook tells the agent when to run its script and how to interpret the output. The scripts handle repeatable work: planning clean URL changes, auditing or generating sitemaps, checking HTTPS redirects, and counting words in the main content. For example, the word-count script excludes the header, navigation, and footer, so the agent can report whether the page meets the 300-word editorial threshold without counting words itself. Running the same script on the same input gives consistent results for local checks and can save tokens by returning a focused result instead of requiring the agent to read the full HTML.

## Use with an agent

Copy the entire desired folder from `skills/` into your agent's configured skills directory so its `SKILL.md` stays with its helper. Ask the agent to use that skill by name and give it the site path or canonical hostname. To try the workflows without changing a real site, point it at `examples/`.

## Repository map

- `skills/`: the four installable skill folders.
- `examples/`: fictional inputs for demos and checks.
- `tests/`: offline regression tests; the GitHub Actions workflow runs the same command.
- [CONTRIBUTING.md](CONTRIBUTING.md): report a problem or propose a change.
- [LICENSE](LICENSE): MIT.
