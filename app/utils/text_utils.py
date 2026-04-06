"""Text manipulation helpers."""
from __future__ import annotations

import re


def word_count(text: str) -> int:
    return len(re.findall(r'\b\w+\b', text))


def estimate_reading_time(text: str) -> str:
    wc  = word_count(text)
    mins = max(1, wc // 200)
    return f"{mins} min read"


def extract_headings(text: str) -> list[str]:
    """Extract Markdown-style headings for TOC generation."""
    return re.findall(r'^#{1,4}\s+(.+)$', text, re.MULTILINE)


def sanitize_filename(title: str) -> str:
    """Remove characters illegal in Windows filenames."""
    illegal = r'[<>:"/\\|?*\x00-\x1f]'
    return re.sub(illegal, '', title).strip()[:80]


def truncate(text: str, max_chars: int = 200, suffix: str = "…") -> str:
    if len(text) <= max_chars:
        return text
    return text[:max_chars - len(suffix)] + suffix
