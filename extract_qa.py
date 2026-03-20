#!/usr/bin/env python3
"""Extract Quora Q&A pairs from a Quora HTML export file into Markdown."""

import argparse
import re
from urllib.parse import parse_qs, unquote, urlparse

QUESTION_MARKER = '<strong>Question: </strong>'
CONTENT_MARKER = '<strong>Content: </strong>'
RENDERED_QTEXT = '<span class="rendered_qtext">'
BLOCK_SEPARATOR = '<hr />'


def resolve_url(href: str) -> str:
    """Return the real URL, unwrapping Quora's redirect wrapper if present."""
    href = href.replace('&amp;', '&')
    parsed = urlparse(href)
    if parsed.netloc == 'www.quora.com' and parsed.path == '/_/redirect':
        params = parse_qs(parsed.query)
        if 'url' in params:
            return unquote(params['url'][0])
    return href


def resolve_links(html: str) -> str:
    """Replace each <a href="...">...</a> with its real destination URL."""
    return re.sub(
        r'<a\s[^>]*href="([^"]*)"[^>]*>.*?</a>',
        lambda m: resolve_url(m.group(1)),
        html,
        flags=re.DOTALL,
    )


def extract_span_content(html: str, marker: str) -> str | None:
    """Return the inner HTML of the rendered_qtext span that follows marker.

    Tracks nesting depth to correctly handle spans nested inside the content.
    Returns None if the marker or its matching closing tag is not found.
    """
    prefix = marker + RENDERED_QTEXT
    start = html.find(prefix)
    if start == -1:
        return None
    pos = start + len(prefix)

    depth = 1
    while pos < len(html) and depth > 0:
        open_tag = html.find('<span', pos)
        close_tag = html.find('</span>', pos)
        if close_tag == -1:
            return None
        if open_tag != -1 and open_tag < close_tag:
            depth += 1
            pos = open_tag + 5
        else:
            depth -= 1
            if depth == 0:
                return html[start + len(prefix):close_tag]
            pos = close_tag + 7

    return None


def html_to_text(html: str) -> str:
    """Convert an HTML fragment to plain text.

    Resolves link hrefs to real URLs, converts <br> to newlines, strips
    remaining tags, and decodes HTML entities.
    """
    html = resolve_links(html)
    text = re.sub(r'<br\s*/?>', '\n', html)
    text = re.sub(r'<[^>]+>', '', text)
    text = (text
            .replace('&lt;', '<')
            .replace('&gt;', '>')
            .replace('&amp;', '&')
            .replace('&quot;', '"')
            .replace('&#39;', "'"))
    return text.strip()


def parse_blocks(content: str) -> list[tuple[str, str]]:
    """Parse HTML content into a deduplicated list of (question, answer) pairs."""
    seen: set[str] = set()
    pairs: list[tuple[str, str]] = []

    for block in content.split(BLOCK_SEPARATOR):
        q_html = extract_span_content(block, QUESTION_MARKER)
        a_html = extract_span_content(block, CONTENT_MARKER)

        if q_html is None or a_html is None:
            continue

        question = html_to_text(q_html)
        answer = html_to_text(a_html)

        if not question or not answer or question in seen:
            continue

        seen.add(question)
        pairs.append((question, answer))

    return pairs


def write_markdown(
    pairs: list[tuple[str, str]],
    output_path: str,
    truncate: int | None,
) -> None:
    """Write Q&A pairs to a Markdown file, optionally truncating each answer."""
    with open(output_path, 'w', encoding='utf-8') as f:
        for question, answer in pairs:
            if truncate is not None:
                answer = answer[:truncate]
            f.write(f'**Q:** {question}\n\n')
            f.write(f'**A:** {answer}\n\n')
            f.write('---\n\n')


def extract_qa(
    input_path: str,
    output_path: str,
    truncate: int | None = None,
) -> None:
    """Read a Quora HTML export, extract Q&A pairs, and write them as Markdown."""
    with open(input_path, encoding='utf-8') as f:
        content = f.read()

    pairs = parse_blocks(content)
    write_markdown(pairs, output_path, truncate)
    print(f'Extracted {len(pairs)} Q&A pairs to {output_path}')


def main() -> None:
    """Parse arguments and run the extraction."""
    parser = argparse.ArgumentParser(
        description='Extract Quora Q&A pairs from HTML export to Markdown.',
    )
    parser.add_argument('input', help='Input HTML file')
    parser.add_argument('output', help='Output Markdown file')
    parser.add_argument(
        '--truncate', type=int, metavar='CHARS',
        help='Truncate answers to this many characters',
    )
    args = parser.parse_args()
    extract_qa(args.input, args.output, truncate=args.truncate)


if __name__ == '__main__':
    main()
