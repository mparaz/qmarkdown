---
date: 2026-03-20
topic: extract-content
---

# Extract Comments and Spaces Items from Quora Export

## Problem Frame

The existing `extract-qa` tool handles the Q&A answers export. The Quora data export also includes a file containing comments left on questions and posts, as well as Spaces Items (the file may be named anything — e.g. `content.html`). There is no tool to extract these to Markdown.

## Requirements

- R1. Parse the input HTML file, which uses the same `<hr />`-separated block format as the answers export, with `<h2>` type headers and `<strong>Field: </strong><span>value</span>` field layout.
- R2. Extract **Question Comments** and **Post Comments** blocks. For each: render content via `html_to_text` (resolving Quora redirect URLs), and include the question/post URL and creation date.
- R3. Extract **Spaces Items** blocks where `Deleted` is `no`. For each: render post content, and include the space name and creation date.
- R4. Write a single Markdown output file grouped into sections: `## Question Comments`, `## Post Comments`, `## Spaces Items`. Items within each section are in file order (no sorting required). Each item ends with `---`.
- R5. Expose a new `extract-content` console script entry point in `pyproject.toml` with the same `<input.html> <output.md>` CLI signature as `extract-qa`. The script module is named `extract_content.py`.
- R6. Follow all existing code conventions: strict type annotations, docstrings on all functions, stdlib only, module-level constants for HTML format strings.

## Success Criteria

- Running `uv run extract-content <input.html> <output.md>` produces a valid Markdown file containing Question Comments, Post Comments, and non-deleted Spaces Items.
- Pylint score 10.00/10.

## Scope Boundaries

- Inbox Messages and Answer Drafts are out of scope.
- Deleted Spaces Items are skipped entirely (not marked, not included).
- No cross-script shared module; new script is self-contained (stdlib only).
- No `--truncate` option required (can be added later).
- Input filename is user-supplied and not assumed to be a fixed name.

## Key Decisions

- **Single output file grouped by type**: simplest structure for a personal archive use case.
- **New script `extract_content.py`** with `extract-content` CLI entry point: parallel to `extract_qa.py`, not an extension of it, to keep each script self-contained.
- **Deleted items skipped**: user does not want deleted Spaces Items surfaced.

## Next Steps

→ `/ce:plan` for structured implementation planning
