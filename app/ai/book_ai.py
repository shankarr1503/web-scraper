"""
All Gemini calls specific to book authoring.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional

from .gemini_client import GeminiClient, get_client
from app.domains.base_domain import DomainConfig


# ── Data models ────────────────────────────────────────────────────────────

@dataclass
class GlossaryEntry:
    term:       str
    definition: str


@dataclass
class BookSection:
    title:   str
    content: str
    figures: List[str] = field(default_factory=list)
    tables:  List[str] = field(default_factory=list)


@dataclass
class ChapterContent:
    number:       int
    title:        str
    introduction: str
    sections:     List[BookSection]
    key_terms:    List[str]
    summary:      str
    review_questions: List[str]
    references:   List[str]


@dataclass
class ChapterOutline:
    number:      int
    title:       str
    description: str
    key_topics:  List[str]


@dataclass
class BookOutline:
    title:          str
    subtitle:       str
    description:    str
    target_reader:  str
    preface:        str
    chapters:       List[ChapterOutline]
    total_chapters: int = 10


# ── BookAI ─────────────────────────────────────────────────────────────────

class BookAI:
    """Generates book structures and chapter content using Gemini."""

    def __init__(
        self,
        domain_config: DomainConfig,
        client: Optional[GeminiClient] = None,
    ) -> None:
        self._domain = domain_config
        self._client = client or get_client()

    # ── Outline ───────────────────────────────────────────────────────────

    def generate_book_outline(
        self,
        title:           str,
        target_reader:   str,
        num_chapters:    int,
        research_context: str = "",
    ) -> BookOutline:
        system = self._domain.ai_system_prompt
        research_block = ("Research context:\n" + research_context[:1500] + "\n\n") if research_context else ""
        prompt = (
            f"Create a comprehensive book outline for:\n"
            f"  Title: {title}\n"
            f"  Domain: {self._domain.display_name}\n"
            f"  Target reader: {target_reader}\n"
            f"  Number of chapters: {num_chapters}\n\n"
            f"{research_block}"
            f"Return JSON:\n"
            f"{{\n"
            f'  "title": "string",\n'
            f'  "subtitle": "string",\n'
            f'  "description": "2-3 sentence book overview",\n'
            f'  "target_reader": "string",\n'
            f'  "preface": "2-3 paragraph preface text",\n'
            f'  "chapters": [{{"number":1,"title":"str","description":"str","key_topics":["str"]}}]\n'
            f"}}"
        )
        raw  = self._client.generate_json(prompt, system)
        return self._parse_outline(raw, title, target_reader, num_chapters)

    def _parse_outline(self, raw: dict, title: str, reader: str, n: int) -> BookOutline:
        if not isinstance(raw, dict):
            raw = {}
        chapters = []
        for c in raw.get("chapters", []):
            chapters.append(ChapterOutline(
                number=int(c.get("number", len(chapters) + 1)),
                title=c.get("title", "Chapter"),
                description=c.get("description", ""),
                key_topics=c.get("key_topics", []),
            ))
        while len(chapters) < n:
            i = len(chapters) + 1
            chapters.append(ChapterOutline(number=i, title=f"Chapter {i}", description="", key_topics=[]))
        return BookOutline(
            title=raw.get("title", title),
            subtitle=raw.get("subtitle", ""),
            description=raw.get("description", ""),
            target_reader=raw.get("target_reader", reader),
            preface=raw.get("preface", ""),
            chapters=chapters[:n],
            total_chapters=n,
        )

    # ── Chapter content ───────────────────────────────────────────────────

    def generate_chapter_content(
        self,
        outline:          ChapterOutline,
        book_title:       str,
        research_context: str = "",
    ) -> ChapterContent:
        system = self._domain.ai_system_prompt
        research_block = ("Research context:\n" + research_context[:1000] + "\n\n") if research_context else ""
        prompt = (
            f"Write the full content for:\n"
            f"  Book: {book_title}\n"
            f"  Chapter {outline.number}: {outline.title}\n"
            f"  Domain: {self._domain.display_name}\n"
            f"  Key topics: {', '.join(outline.key_topics)}\n\n"
            f"{research_block}"
            f"Return JSON:\n"
            f"{{\n"
            f'  "title": "string",\n'
            f'  "introduction": "opening paragraphs",\n'
            f'  "sections": [{{"title":"str","content":"full markdown text","figures":["fig description"],"tables":["table description"]}}],\n'
            f'  "key_terms": ["term"],\n'
            f'  "summary": "end-of-chapter summary",\n'
            f'  "review_questions": ["question?"],\n'
            f'  "references": ["Author, Title, Year"]\n'
            f"}}"
        )
        raw = self._client.generate_json(prompt, system)
        return self._parse_chapter(raw, outline)

    def _parse_chapter(self, raw: dict, outline: ChapterOutline) -> ChapterContent:
        if not isinstance(raw, dict):
            raw = {}
        sections = [
            BookSection(
                title=s.get("title", ""),
                content=s.get("content", ""),
                figures=s.get("figures", []),
                tables=s.get("tables", []),
            )
            for s in raw.get("sections", [])
        ]
        return ChapterContent(
            number=outline.number,
            title=raw.get("title", outline.title),
            introduction=raw.get("introduction", ""),
            sections=sections,
            key_terms=raw.get("key_terms", []),
            summary=raw.get("summary", ""),
            review_questions=raw.get("review_questions", []),
            references=raw.get("references", []),
        )

    # ── Extras ────────────────────────────────────────────────────────────

    def generate_glossary(self, all_key_terms: List[str]) -> List[GlossaryEntry]:
        if not all_key_terms:
            return []
        unique_terms = list(dict.fromkeys(all_key_terms))[:50]
        prompt = (
            f"Define these {self._domain.display_name} terms for a glossary. "
            f"Terms: {', '.join(unique_terms)}. "
            f"Return a JSON array: [{{\"term\":\"str\",\"definition\":\"1-2 sentences\"}}]"
        )
        raw = self._client.generate_json(prompt, self._domain.ai_system_prompt)
        if isinstance(raw, list):
            return [GlossaryEntry(term=e.get("term",""), definition=e.get("definition","")) for e in raw]
        return []

    def generate_preface(self, outline: BookOutline, author: str) -> str:
        prompt = (
            f"Write a professional preface (3 paragraphs) for the book '{outline.title}' "
            f"by {author}. Target reader: {outline.target_reader}. Domain: {self._domain.display_name}. "
            f"Chapters covered: {', '.join(c.title for c in outline.chapters[:5])}..."
        )
        return self._client.generate(prompt, self._domain.ai_system_prompt)
