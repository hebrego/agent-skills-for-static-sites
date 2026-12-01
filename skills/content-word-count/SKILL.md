---
name: content-word-count
description: Count meaningful Unicode-aware body copy in authorized HTML while excluding navigation, boilerplate, hidden elements, and scripts.
---

# Content word count

Use `scripts/word_count.py` to prefer main/article, otherwise document body fallback. Exclude header, footer, nav, script, style, template, hidden, and aria-hidden content. Report count, pass/fail at 300, and shortfall using deterministic Unicode word runs. This is not a search-ranking rule.
