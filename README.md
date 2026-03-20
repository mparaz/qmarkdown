# quora-extraction

Extracts Q&A pairs from a Quora HTML data export into Markdown.

## Requirements

- [uv](https://docs.astral.sh/uv/) (package manager)

## Setup

```bash
uv sync
```

## Getting the Quora export

1. **Request the export** — In Quora, go to Settings → Privacy → "Request data export" and submit the request.
2. **Wait for the email** — Quora sends an email when the export is ready (may take minutes to hours).
3. **Download the archive** — Click the download link in the email to save a ZIP file.
4. **Find the right ZIP** — Quora may send multiple emails, each with a separate ZIP. Only some contain answers. Open each ZIP and look for one whose `index.html` contains blocks with `Question:` and `Content:` fields.
5. **Extract `index.html`** — The answers file inside the relevant ZIP is always named `index.html`.
6. **Pass it to `extract-qa`** — Use that `index.html` as the input file.

## Usage

### Q&A pairs (`extract-qa`)

```bash
uv run extract-qa <input.html> <output.md>
```

Optionally truncate answers to a fixed character length:

```bash
uv run extract-qa <input.html> <output.md> --truncate 200
```

### Comments and spaces items (`extract-content`)

```bash
uv run extract-content <input.html> <output.md>
```

Extracts Question Comments, Post Comments, and Spaces Items into a single Markdown file grouped by type. The input file is the content export HTML from the Quora data archive (filename may vary).

### Example

```bash
uv run extract-qa index.html answers.md
uv run extract-content content.html content.md
```

## Output format

Each Q&A pair is written as:

```markdown
**Q:** What is the question?

**A:** The answer text, with full URLs restored.

---
```

## Development

Run pylint:

```bash
uv run --group dev pylint extract_qa.py
```
