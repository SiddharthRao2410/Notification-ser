"""
HTML Utilities
==============

Utility functions for processing HTML content.
"""

import html as html_lib
import re


def html_to_text(html_content: str) -> str:
    """Convert HTML content into clean plain text for fallback email body."""
    if not html_content:
        return ""

    # Strip script and style tags
    text = re.sub(
        r'<(script|style)\b[^>]*>([\s\S]*?)</\1>',
        '',
        html_content,
        flags=re.IGNORECASE
    )
    # Replace block tags with newlines
    text = re.sub(
        r'</?(p|div|h[1-6]|tr|li|table|thead|tbody|tfoot|blockquote|dd|dl|dt|ol|ul|address|article|aside|footer|header|section|nav)\b[^>]*>',
        '\n',
        text,
        flags=re.IGNORECASE
    )
    # Replace <br> with newlines
    text = re.sub(r'<br\s*/?>', '\n', text, flags=re.IGNORECASE)
    # Strip remaining HTML tags
    text = re.sub(r'<[^>]+>', '', text)
    # Decode HTML entities
    text = html_lib.unescape(text)

    # Normalize spaces and newlines
    lines = [line.strip() for line in text.splitlines()]
    non_empty_lines = []
    for line in lines:
        if line:
            non_empty_lines.append(line)
        elif non_empty_lines and non_empty_lines[-1] != "":
            non_empty_lines.append("")

    # Clean leading/trailing blank lines
    while non_empty_lines and non_empty_lines[0] == "":
        non_empty_lines.pop(0)
    while non_empty_lines and non_empty_lines[-1] == "":
        non_empty_lines.pop()

    return "\n".join(non_empty_lines)
