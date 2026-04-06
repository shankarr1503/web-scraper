"""
Citation Manager - Handles academic citations and references.
"""

from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import re


class CitationStyle(Enum):
    """Citation formatting styles."""
    APA = "apa"
    MLA = "mla"
    CHICAGO = "chicago"
    HARVARD = "harvard"
    IEEE = "ieee"


@dataclass
class Citation:
    """A single citation."""
    source_type: str  # web, book, journal, etc.
    url: Optional[str] = None
    title: Optional[str] = None
    authors: List[str] = field(default_factory=list)
    publication_date: Optional[str] = None
    access_date: Optional[str] = None
    publisher: Optional[str] = None
    volume: Optional[str] = None
    issue: Optional[str] = None
    pages: Optional[str] = None
    doi: Optional[str] = None
    retrieved_from: Optional[str] = None


class CitationManager:
    """
    Manages citations in multiple academic formats.
    """

    def __init__(self):
        self.citations: List[Citation] = []

    def add_source(
        self,
        url: str,
        title: str,
        authors: Optional[List[str]] = None,
        date: Optional[str] = None,
        source_type: str = "web",
        **kwargs,
    ) -> Citation:
        """Add a source to be cited."""
        citation = Citation(
            source_type=source_type,
            url=url,
            title=title,
            authors=authors or [],
            publication_date=date,
            **kwargs,
        )
        self.citations.append(citation)
        return citation

    def format_citation(self, citation: Citation, style: CitationStyle) -> str:
        """Format a single citation according to style."""
        if style == CitationStyle.APA:
            return self._format_apa(citation)
        elif style == CitationStyle.MLA:
            return self._format_mla(citation)
        elif style == CitationStyle.CHICAGO:
            return self._format_chicago(citation)
        elif style == CitationStyle.HARVARD:
            return self._format_harvard(citation)
        elif style == CitationStyle.IEEE:
            return self._format_ieee(citation)
        else:
            return self._format_apa(citation)

    def _format_apa(self, c: Citation) -> str:
        """Format in APA style."""
        parts = []

        # Authors
        if c.authors:
            formatted_authors = self._format_authors_apa(c.authors)
            parts.append(formatted_authors)

        # Date
        if c.publication_date:
            parts.append(f"({c.publication_date})")
        else:
            parts.append("(n.d.)")

        # Title
        if c.title:
            title = c.title
            if c.source_type == "journal":
                title = title.title()  # Journals use title case
            else:
                title = title.capitalize()  # Others use sentence case
            parts.append(f"{title}.")

        # Source type specific
        if c.source_type == "web":
            if c.url:
                parts.append(f"Retrieved from {c.url}")
        elif c.source_type == "journal":
            if c.publisher:
                parts.append(c.publisher)
            if c.volume:
                parts.append(f"{c.volume}")
            if c.issue:
                parts.append(f"({c.issue})")
            if c.pages:
                parts.append(f", {c.pages}")
            parts.append(".")

        return " ".join(parts)

    def _format_mla(self, c: Citation) -> str:
        """Format in MLA style."""
        parts = []

        # Authors
        if c.authors:
            if len(c.authors) == 1:
                parts.append(f"{c.authors[0]}.")
            elif len(c.authors) == 2:
                parts.append(f"{c.authors[0]}, and {c.authors[1]}.")
            else:
                parts.append(f"{c.authors[0]}, et al.")

        # Title
        if c.title:
            if c.source_type == "journal":
                parts.append(f'"{c.title}."')
            else:
                parts.append(f"*{c.title}*.")

        # Container (journal name)
        if c.source_type == "journal" and c.publisher:
            parts.append(f"*{c.publisher}*")

        # Volume/Issue
        if c.volume:
            vol = f"vol. {c.volume}"
            if c.issue:
                vol += f", no. {c.issue}"
            parts.append(vol)

        # Date
        if c.publication_date:
            parts.append(f"({c.publication_date})")

        # Pages
        if c.pages:
            parts.append(f"pp. {c.pages}")

        # URL
        if c.url:
            parts.append(f"Accessed {datetime.now().strftime('%d %b. %Y')}")
            parts.append(f"at {c.url}.")

        return ", ".join(parts)

    def _format_chicago(self, c: Citation) -> str:
        """Format in Chicago style."""
        parts = []

        # Authors
        if c.authors:
            parts.append(", ".join(c.authors) + ".")

        # Title
        if c.title:
            if c.source_type == "journal":
                parts.append(f'"{c.title}."')
            else:
                parts.append(f'*{c.title}*.')

        # Journal name
        if c.source_type == "journal" and c.publisher:
            parts.append(f"*{c.publisher}*")

        # Volume/Issue
        if c.volume:
            vol = c.volume
            if c.issue:
                vol += f", no. {c.issue}"
            parts.append(vol)

        # Date
        if c.publication_date:
            parts.append(f"({c.publication_date})")

        # Pages
        if c.pages:
            parts.append(f": {c.pages}")

        # URL
        if c.url:
            parts.append(f"Accessed {datetime.now().strftime('%B %d, %Y')}. {c.url}.")

        return " ".join(parts)

    def _format_harvard(self, c: Citation) -> str:
        """Format in Harvard style."""
        parts = []

        # Authors
        if c.authors:
            parts.append(self._format_authors_harvard(c.authors))

        # Date
        if c.publication_date:
            parts.append(f"({c.publication_date})")
        else:
            parts.append("(n.d.)")

        # Title
        if c.title:
            parts.append(f"'{c.title}',")

        # Source type specific
        if c.source_type == "journal":
            if c.publisher:
                parts.append(f"*{c.publisher}*")
            if c.volume:
                parts.append(f"vol. {c.volume}")
            if c.issue:
                parts.append(f"no. {c.issue}")
            if c.pages:
                parts.append(f"pp. {c.pages}")
        elif c.url:
            parts.append(f"Available at: {c.url}")

        parts.append(f"(Accessed: {datetime.now().strftime('%d %B %Y')})")

        return " ".join(parts) + "."

    def _format_ieee(self, c: Citation) -> str:
        """Format in IEEE style."""
        parts = []

        # Authors
        if c.authors:
            authors_str = ", ".join(c.authors[:3])
            if len(c.authors) > 3:
                authors_str += ", et al"
            parts.append(authors_str + ",")

        # Title
        if c.title:
            parts.append(f'"{c.title},"')

        # Journal
        if c.source_type == "journal" and c.publisher:
            parts.append(f"*{c.publisher}*")

        # Volume/Issue/Pages
        if c.volume:
            vol = f"vol. {c.volume}"
            if c.issue:
                vol += f", no. {c.issue}"
            if c.pages:
                vol += f", pp. {c.pages}"
            parts.append(vol)

        # Date
        if c.publication_date:
            parts.append(f"({c.publication_date})")

        # URL
        if c.url:
            parts.append(f"[Online]. Available: {c.url}")

        return " ".join(parts) + "."

    def _format_authors_apa(self, authors: List[str]) -> str:
        """Format authors in APA style."""
        if not authors:
            return ""

        if len(authors) == 1:
            return self._format_last_first(authors[0])
        elif len(authors) == 2:
            return f"{self._format_last_first(authors[0])} & {self._format_last_first(authors[1])}"
        else:
            formatted = ", ".join(self._format_last_first(a) for a in authors[:-1])
            formatted += f", & {self._format_last_first(authors[-1])}"
            return formatted

    def _format_authors_harvard(self, authors: List[str]) -> str:
        """Format authors in Harvard style."""
        if not authors:
            return ""

        if len(authors) == 1:
            return self._format_last_first(authors[0])
        elif len(authors) == 2:
            return f"{self._format_last_first(authors[0])} and {self._format_last_first(authors[1])}"
        else:
            formatted = ", ".join(self._format_last_first(a) for a in authors[:2])
            formatted += f" et al."
            return formatted

    def _format_last_first(self, name: str) -> str:
        """Format name as Last, First."""
        parts = name.split()
        if len(parts) > 1:
            return f"{parts[-1]}, {' '.join(parts[:-1])}"
        return name

    def format_bibliography(
        self,
        style: CitationStyle = CitationStyle.APA,
        sort: bool = True,
    ) -> str:
        """Format entire bibliography."""
        citations = self.citations.copy()

        if sort:
            # Sort by first author's last name
            citations.sort(key=lambda c: c.authors[0].split()[-1] if c.authors else "zzzzz")

        lines = []
        for citation in citations:
            lines.append(self.format_citation(citation, style))

        return "\n\n".join(lines)

    def generate_in_text_citation(
        self,
        citation: Citation,
        style: CitationStyle,
        page_number: Optional[str] = None,
    ) -> str:
        """Generate in-text citation."""
        if style == CitationStyle.APA:
            if citation.authors:
                last_name = citation.authors[0].split()[-1]
                if citation.publication_date:
                    return f"({last_name}, {citation.publication_date})"
                return f"({last_name}, n.d.)"
            return "(Anonymous, n.d.)"

        elif style == CitationStyle.MLA:
            if citation.authors:
                last_name = citation.authors[0].split()[-1]
                if page_number:
                    return f'({last_name} {page_number})'
                return f'({last_name})'
            return "(Title)"

        elif style == CitationStyle.IEEE:
            # Use numbered citation
            return "[1]"

        return "(Citation)"


class BibliographyGenerator:
    """Generate complete bibliographies from sources."""

    def __init__(self):
        self.citation_manager = CitationManager()

    def generate_from_scraped(
        self,
        scraped_data: List[Dict],
        style: CitationStyle = CitationStyle.APA,
    ) -> str:
        """Generate bibliography from scraped data."""
        for item in scraped_data:
            url = item.get("url", "")
            title = item.get("title", "Untitled")

            # Try to extract date from content
            date = None
            dates = re.findall(r'(?:19|20)\d{2}', item.get("content", "")[:200])
            if dates:
                date = dates[0]

            # Determine source type
            source_type = "web"
            if any(d in url.lower() for d in [".edu", ".gov", "scholar"]):
                source_type = "academic"
            elif "journal" in url.lower():
                source_type = "journal"

            self.citation_manager.add_source(
                url=url,
                title=title,
                date=date,
                source_type=source_type,
            )

        return self.citation_manager.format_bibliography(style=style)

    def create_works_cited(self, sources: List[Dict]) -> List[Dict]:
        """Create works cited entries."""
        works = []

        for source in sources:
            entry = {
                "authors": source.get("authors", []),
                "title": source.get("title", "Untitled"),
                "container": source.get("site_name", ""),
                "date": source.get("published", ""),
                "url": source.get("url", ""),
                "access_date": datetime.now().strftime("%Y-%m-%d"),
            }
            works.append(entry)

        return works