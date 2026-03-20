---
title: "feat: Add extract-content script for comments and spaces items"
type: feat
status: active
date: 2026-03-20
origin: docs/brainstorms/2026-03-20-extract-content-requirements.md
---

# feat: Add extract-content script for comments and spaces items

## Overview

Add a new `extract_content.py` script (with `extract-content` CLI entry point) that parses a Quora HTML content export and writes Question Comments, Post Comments, and non-deleted Spaces Items to a single grouped Markdown file.

## Problem Statement / Motivation

The existing `extract-qa` tool handles the Q&A answers export. The Quora data export also delivers a separate HTML file containing comments and spaces activity. Users currently have no way to extract this content into a readable format. (see origin: docs/brainstorms/2026-03-20-extract-content-requirements.md)

## HTML Structure (Confirmed by Inspection)

The input file uses the same `<hr />`-separated block format as the answers export. Each block begins with `<h2>Type</h2>` followed by `<div><strong>Field: </strong><span ...>value</span></div>` entries.

**Question Comment** block fields:
- `Content:` → `<span class="rendered_qtext">` (nested HTML, use depth-tracking extractor)
- `Question:` → `<span>` plain URL
- `Creation time:` → `<span>` plain text

**Post Comment** block fields:
- `Content:` → `<span class="rendered_qtext">` (nested HTML)
- `Post:` → `<span>` plain URL
- `Creation time:` → `<span>` plain text

**Spaces Item** block fields:
- `Space name:` → `<span>` plain text
- `Post content:` → `<span class="rendered_qtext">` (may be absent in ~37 of 1,506 items)
- `Creation time:` → `<span>` plain text
- `Deleted:` → `<span>` plain text (`yes` or `no`)

## Proposed Solution

Create `extract_content.py` as a flat peer of `extract_qa.py`. Mirror its full function stack with new constants and parsing logic for the three block types. Register `extract-content` in `pyproject.toml`. No shared module; each script is self-contained.

## Technical Considerations

### New constants (module-level, no inline strings)

```python
BLOCK_SEPARATOR = '<hr />'
RENDERED_QTEXT = '<span class="rendered_qtext">'
QUESTION_COMMENT_MARKER = '<h2>Question Comment</h2>'
POST_COMMENT_MARKER = '<h2>Post Comment</h2>'
SPACES_ITEM_MARKER = '<h2>Spaces Item</h2>'
CONTENT_FIELD = '<strong>Content: </strong>'
POST_CONTENT_FIELD = '<strong>Post content: </strong>'
QUESTION_FIELD = '<strong>Question: </strong>'
POST_FIELD = '<strong>Post: </strong>'
SPACE_NAME_FIELD = '<strong>Space name: </strong>'
CREATION_TIME_FIELD = '<strong>Creation time: </strong>'
DELETED_FIELD = '<strong>Deleted: </strong>'
```

### Functions to implement

| Function | Signature | Purpose |
|---|---|---|
| `resolve_url` | `(href: str) -> str` | Unwrap Quora redirect URLs (identical logic to `extract_qa.py:14`) |
| `resolve_links` | `(html: str) -> str` | Regex-replace all `<a>` hrefs via `resolve_url` |
| `extract_span_content` | `(html: str, marker: str) -> str \| None` | Depth-tracking span extractor for `rendered_qtext` (identical logic to `extract_qa.py:35`) |
| `extract_plain_field` | `(block: str, marker: str) -> str \| None` | Extract value from a plain `<span>` (no class), used for URL/date/name fields |
| `html_to_text` | `(html: str) -> str` | Full HTML→plaintext pipeline: resolve links, br→newline, strip tags, decode entities |
| `parse_question_comments` | `(blocks: list[str]) -> list[dict[str, str]]` | Return list of `{content, question_url, date}` dicts |
| `parse_post_comments` | `(blocks: list[str]) -> list[dict[str, str]]` | Return list of `{content, post_url, date}` dicts |
| `parse_spaces_items` | `(blocks: list[str]) -> list[dict[str, str]]` | Return list of `{space_name, content, date}` dicts; skip `deleted == 'yes'`; skip if `post_content` absent |
| `write_markdown` | `(q_comments, p_comments, spaces, output_path: str) -> None` | Write grouped Markdown output |
| `extract_content` | `(input_path: str, output_path: str) -> None` | Top-level coordinator: read file, split blocks, parse all three types, write |
| `main` | `() -> None` | CLI entry point via `argparse` |

### `extract_plain_field` approach

Plain fields are `<strong>Field: </strong><span>value</span>` with no class on the span. A simple regex is safe here because values are never nested:

```python
def extract_plain_field(block: str, marker: str) -> str | None:
    """Extract the text value of a plain (non-rendered_qtext) span field."""
    idx = block.find(marker)
    if idx == -1:
        return None
    start = block.find('<span>', idx + len(marker))
    if start == -1:
        return None
    end = block.find('</span>', start)
    if end == -1:
        return None
    return block[start + 6:end].strip()
```

### Output Markdown format

```markdown
## Question Comments

**Q:** https://www.quora.com/...
**Date:** Sep 26, 2024 07:34 AM PDT

Comment text here.

---

## Post Comments

**Post:** https://kawoqgknjhahsyac.quora.com/...
**Date:** Aug 30, 2011 05:56 PM PDT

Comment text here.

---

## Spaces Items

**Space:** Philippines and Filipinos
**Date:** Mar 11, 2012 06:18 AM PDT

Post content here.

---
```

Sections with zero items are omitted from the output.

### pyproject.toml changes

```toml
[project.scripts]
extract-qa = "extract_qa:main"
extract-content = "extract_content:main"    # add this

[tool.hatch.build.targets.wheel]
include = ["extract_qa.py", "extract_content.py"]   # add extract_content.py
```

### README.md

Add a `extract-content` usage example under or alongside the existing `Usage` section.

## Acceptance Criteria

- [ ] `uv run extract-content <input.html> <output.md>` runs without error on `content.html`
- [ ] Output file has `## Question Comments` section with 225 items
- [ ] Output file has `## Post Comments` section with 692 items
- [ ] Output file has `## Spaces Items` section containing only non-deleted items
- [ ] Quora redirect URLs are unwrapped in rendered content
- [ ] Sections with zero items are omitted (not written as empty headings)
- [ ] `uv run --group dev pylint extract_content.py` → **10.00/10**
- [ ] All functions have docstrings; all type annotations use `X | None` union syntax

## Edge Cases

- Spaces Items with no `Post content:` field (~37 of 1,506) — skip entirely
- Blocks with missing `Content:` field — skip that block
- Empty `rendered_qtext` after html_to_text — skip that block
- `Deleted: yes` Spaces Items — skip entirely (see origin: docs/brainstorms/2026-03-20-extract-content-requirements.md)

## Dependencies & Risks

- No external dependencies required; stdlib `argparse`, `re`, `urllib.parse` only
- `extract_plain_field` is new (not in `extract_qa.py`) — validate against a few real blocks before finalizing
- pylint may flag identical code across `extract_qa.py` and `extract_content.py` (duplication) — acceptable per AGENTS.md convention of no shared module; use `# pylint: disable=duplicate-code` only if needed

## Files to Create / Modify

| File | Action |
|---|---|
| `extract_content.py` | **Create** — new script |
| `pyproject.toml` | **Modify** — add entry point + wheel include |
| `README.md` | **Modify** — add `extract-content` usage |

## Sources & References

- **Origin document:** [docs/brainstorms/2026-03-20-extract-content-requirements.md](docs/brainstorms/2026-03-20-extract-content-requirements.md) — Key decisions carried forward: (1) extract only Question Comments, Post Comments, Spaces Items; (2) single grouped output file; (3) skip deleted Spaces Items
- Existing pattern: `extract_qa.py` (full function reference above)
- `pyproject.toml:8-9` — entry point registration pattern
- `pyproject.toml:16-18` — wheel include pattern
