# Quora Extraction

Extracts Q&A pairs from a Quora HTML data export into Markdown.

## Setup

```bash
uv sync
```

Requires [uv](https://docs.astral.sh/uv/). Python 3.10+.

## Running

```bash
uv run extract-qa <input.html> <output.md>
uv run extract-qa <input.html> <output.md> --truncate 200
```

## Linting

```bash
uv run --group dev pylint extract_qa.py
```

Target: 10.00/10. No exceptions.

## Files

| File | Description |
|---|---|
| `extract_qa.py` | Main script (single-file module) |
| `pyproject.toml` | Project config, entry point, dev dependencies |

## Code conventions

- Strict type annotations throughout (`X | None` union syntax, Python 3.10+)
- All functions have docstrings
- No external dependencies — stdlib only
- Module-level constants for all HTML format strings (no magic strings inline)

## HTML format (Quora export)

Blocks are separated by `<hr />`. Each block contains:

```
<strong>Question: </strong><span class="rendered_qtext">...</span>
<strong>Content: </strong><span class="rendered_qtext">...</span>
```

`rendered_qtext` spans may contain nested spans. The parser tracks nesting depth — do not replace with a simple `.*?` regex.

Links are wrapped in Quora redirects (`https://www.quora.com/_/redirect?sig=...&url=...`) with truncated anchor text. The `resolve_url` function unwraps these to the real URL from the `url` query parameter.

## Architecture

- `resolve_url` / `resolve_links` — URL unwrapping layer
- `extract_span_content` — depth-tracking span extractor
- `html_to_text` — full HTML-to-plaintext pipeline
- `parse_blocks` — splits, extracts, deduplicates all pairs
- `write_markdown` — writes output file
- `extract_qa` — top-level coordinator
- `main` — CLI entry point (`extract-qa` console script)
