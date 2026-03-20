#!/usr/bin/env python3
"""Extract comments and spaces items from a Quora HTML export file into Markdown."""

import argparse
import re
from urllib.parse import parse_qs, unquote, urlparse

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


def parse_question_comments(blocks: list[str]) -> list[dict[str, str]]:
    """Parse question comment blocks and return a list of comment dicts."""
    comments: list[dict[str, str]] = []
    for block in blocks:
        if QUESTION_COMMENT_MARKER not in block:
            continue
        content_html = extract_span_content(block, CONTENT_FIELD)
        if content_html is None:
            continue
        content = html_to_text(content_html)
        if not content:
            continue
        question_url = extract_plain_field(block, QUESTION_FIELD) or ''
        date = extract_plain_field(block, CREATION_TIME_FIELD) or ''
        comments.append({'content': content, 'question_url': question_url, 'date': date})
    return comments


def parse_post_comments(blocks: list[str]) -> list[dict[str, str]]:
    """Parse post comment blocks and return a list of comment dicts."""
    comments: list[dict[str, str]] = []
    for block in blocks:
        if POST_COMMENT_MARKER not in block:
            continue
        content_html = extract_span_content(block, CONTENT_FIELD)
        if content_html is None:
            continue
        content = html_to_text(content_html)
        if not content:
            continue
        post_url = extract_plain_field(block, POST_FIELD) or ''
        date = extract_plain_field(block, CREATION_TIME_FIELD) or ''
        comments.append({'content': content, 'post_url': post_url, 'date': date})
    return comments


def parse_spaces_items(blocks: list[str]) -> list[dict[str, str]]:
    """Parse spaces item blocks and return a list of non-deleted item dicts."""
    items: list[dict[str, str]] = []
    for block in blocks:
        if SPACES_ITEM_MARKER not in block:
            continue
        if extract_plain_field(block, DELETED_FIELD) == 'yes':
            continue
        content_html = extract_span_content(block, POST_CONTENT_FIELD)
        if content_html is None:
            continue
        content = html_to_text(content_html)
        if not content:
            continue
        space_name = extract_plain_field(block, SPACE_NAME_FIELD) or ''
        date = extract_plain_field(block, CREATION_TIME_FIELD) or ''
        items.append({'space_name': space_name, 'content': content, 'date': date})
    return items


def write_markdown(
    q_comments: list[dict[str, str]],
    p_comments: list[dict[str, str]],
    spaces: list[dict[str, str]],
    output_path: str,
) -> None:
    """Write grouped Markdown output for comments and spaces items."""
    with open(output_path, 'w', encoding='utf-8') as f:
        if q_comments:
            f.write('## Question Comments\n\n')
            for item in q_comments:
                f.write(f'**Q:** {item["question_url"]}\n')
                f.write(f'**Date:** {item["date"]}\n\n')
                f.write(f'{item["content"]}\n\n')
                f.write('---\n\n')
        if p_comments:
            f.write('## Post Comments\n\n')
            for item in p_comments:
                f.write(f'**Post:** {item["post_url"]}\n')
                f.write(f'**Date:** {item["date"]}\n\n')
                f.write(f'{item["content"]}\n\n')
                f.write('---\n\n')
        if spaces:
            f.write('## Spaces Items\n\n')
            for item in spaces:
                f.write(f'**Space:** {item["space_name"]}\n')
                f.write(f'**Date:** {item["date"]}\n\n')
                f.write(f'{item["content"]}\n\n')
                f.write('---\n\n')


def extract_content(input_path: str, output_path: str) -> None:
    """Read a Quora HTML export, extract comments and spaces items, and write Markdown."""
    with open(input_path, encoding='utf-8') as f:
        content = f.read()

    blocks = content.split(BLOCK_SEPARATOR)
    q_comments = parse_question_comments(blocks)
    p_comments = parse_post_comments(blocks)
    spaces = parse_spaces_items(blocks)
    write_markdown(q_comments, p_comments, spaces, output_path)
    total = len(q_comments) + len(p_comments) + len(spaces)
    print(
        f'Extracted {len(q_comments)} question comments, '
        f'{len(p_comments)} post comments, '
        f'{len(spaces)} spaces items ({total} total) to {output_path}'
    )


def main() -> None:
    """Parse arguments and run the extraction."""
    parser = argparse.ArgumentParser(
        description='Extract comments and spaces items from a Quora HTML export to Markdown.',
    )
    parser.add_argument('input', help='Input HTML file')
    parser.add_argument('output', help='Output Markdown file')
    args = parser.parse_args()
    extract_content(args.input, args.output)


if __name__ == '__main__':
    main()
