# Agent Skills for Static Sites

Six reusable Agent Skills for reviewing a static site before release. Each skill includes a `SKILL.md` playbook, a runnable Python script with no third-party dependencies, and reproducible examples in this repository.

| Skill | Use it to |
| --- | --- |
| [Clean URLs](skills/static-url-cleanup/SKILL.md) | Plan and apply a directory-index migration in a test copy; preserve supported relative links, asset paths, queries and fragments. |
| [XML sitemap](skills/static-sitemap/SKILL.md) | Audit coverage or create a canonical HTTPS sitemap with known content-change dates. |
| [Canonical HTTPS](skills/canonical-redirect-check/SKILL.md) | Check apex and www over HTTP and HTTPS against the chosen canonical host. |
| [Content word count](skills/content-word-count/SKILL.md) | Check for at least 300 words of main copy, excluding navigation, header and footer. |
| [Social preview metadata](skills/social-metadata-check/SKILL.md) | Audit Open Graph and X Card tags in built HTML, including supported fallbacks. |
| [Heading structure](skills/heading-structure/SKILL.md) | Require exactly one H1 per page and flag skipped levels, such as H3 without an H2. |

## Quick start

From the repository root, run these commands with Python 3.10 or newer. No packages, accounts or keys are required for the examples.

~~~text
python skills/static-url-cleanup/scripts/clean_urls.py examples/nested-site
python skills/static-sitemap/scripts/sitemap.py examples/nested-site --base https://example.test
python skills/canonical-redirect-check/scripts/check_redirects.py --fixture examples/redirect-fixture.json --canonical-host example.test
python skills/content-word-count/scripts/word_count.py examples/nested-site/about.html
python skills/social-metadata-check/scripts/check_social.py examples/seo-audits/trail-notes.html
python skills/heading-structure/scripts/check_headings.py examples/seo-audits/trail-notes.html
python -m unittest discover -s tests -v
~~~

The first command previews moves; the second prints XML; the third uses fictional responses. The short About fixture is expected to fail the 300-word check. The two SEO audits use a fictional page and do not fetch preview images. See the individual skill pages for apply, audit, and live usage. The HTTPS live check is for sites you have permission to test. These tools do not deploy changes or guarantee search rankings.

## Why the skills include scripts

The playbook tells the agent when to run its script and how to interpret the output. The scripts handle repeatable work: planning clean URL changes, auditing or generating sitemaps, checking HTTPS redirects, counting main-content words, auditing social metadata, and inspecting heading structure. For example, the word-count script excludes the header, navigation, and footer, so the agent can report whether the page meets the 300-word editorial threshold without counting words itself. Running the same script on the same input gives consistent results for local checks and can save tokens by returning a focused result instead of requiring the agent to read the full HTML.

## Use with an agent

The skills follow the [Agent Skills format](https://agentskills.io/specification), not a single agent's plugin API. Copy the entire folder for each skill you want into the appropriate location:

| Agent | Project or workspace location |
| --- | --- |
| [OpenAI Codex](https://developers.openai.com/api/reference/cli) | `.agents/skills/` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `.claude/skills/` |
| [OpenClaw](https://docs.openclaw.ai/tools/skills) | `<workspace>/skills/` |

Keep `SKILL.md` and `scripts/` together. Ask the agent to use the skill by name and provide the site path or hostname. The agent needs access to the files and permission to run Python in its own execution environment. You can also use the scripts directly or from CI without installing any agent.

## Repository map

- `skills/`: the six installable skill folders.
- `examples/`: fictional inputs for demos and checks.
- `tests/`: offline regression tests; the GitHub Actions workflow runs the same command.
- [CONTRIBUTING.md](CONTRIBUTING.md): report a problem or propose a change.
- [LICENSE](LICENSE): MIT.
