"""HTML parsing utilities for web scraping."""

from typing import List, Dict, Any, Optional, Union
from bs4 import BeautifulSoup, Tag
import re


class HTMLParser:
    """Utility class for parsing HTML content."""

    def __init__(self, html: str, parser: str = "lxml"):
        """
        Initialize parser with HTML content.

        Args:
            html: HTML string to parse
            parser: Parser to use (lxml, html.parser, html5lib)
        """
        self.soup = BeautifulSoup(html, parser)

    @staticmethod
    def from_url(html: str) -> "HTMLParser":
        """Create parser from HTML (static method for chaining)."""
        return HTMLParser(html)

    def find_all_text(self, selector: str, strip: bool = True) -> List[str]:
        """
        Find all text content matching CSS selector.

        Args:
            selector: CSS selector
            strip: Whether to strip whitespace

        Returns:
            List of text content
        """
        elements = self.soup.select(selector)
        return [el.get_text(strip=strip) for el in elements]

    def find_first_text(self, selector: str, default: str = "", strip: bool = True) -> str:
        """
        Find first element matching CSS selector and return its text.

        Args:
            selector: CSS selector
            default: Default value if not found
            strip: Whether to strip whitespace

        Returns:
            Text content or default
        """
        element = self.soup.select_one(selector)
        if element:
            return element.get_text(strip=strip)
        return default

    def extract_attributes(self, selector: str, attr: str) -> List[str]:
        """
        Extract attribute values from elements matching selector.

        Args:
            selector: CSS selector
            attr: Attribute name

        Returns:
            List of attribute values
        """
        elements = self.soup.select(selector)
        return [el.get(attr, "") for el in elements]

    def extract_links(self, base_url: Optional[str] = None) -> List[str]:
        """
        Extract all links from the page.

        Args:
            base_url: Base URL to resolve relative links

        Returns:
            List of absolute URLs
        """
        links = []
        for a in self.soup.find_all("a", href=True):
            href = a["href"]
            if base_url and not href.startswith(("http://", "https://", "//")):
                href = base_url.rstrip("/") + "/" + href.lstrip("/")
            links.append(href)
        return links

    def extract_images(self, selector: str = "img", base_url: Optional[str] = None) -> List[Dict[str, str]]:
        """
        Extract image information.

        Args:
            selector: CSS selector for image elements
            base_url: Base URL to resolve relative URLs

        Returns:
            List of dicts with src, alt, title
        """
        images = []
        for img in self.soup.select(selector):
            src = img.get("src", img.get("data-src", ""))
            if base_url and src and not src.startswith(("http://", "https://", "//")):
                src = base_url.rstrip("/") + "/" + src.lstrip("/")
            images.append({
                "src": src,
                "alt": img.get("alt", ""),
                "title": img.get("title", ""),
            })
        return images

    def extract_table(self, selector: str = "table") -> List[Dict[str, str]]:
        """
        Extract data from HTML table.

        Args:
            selector: CSS selector for table

        Returns:
            List of row dicts
        """
        table = self.soup.select_one(selector)
        if not table:
            return []

        headers = [th.get_text(strip=True) for th in table.select("thead th")]
        if not headers:
            # Use first row as headers
            first_row = table.select("tr")
            if first_row:
                headers = [td.get_text(strip=True) for td in first_row[0].select("td")]

        rows = []
        for tr in table.select("tbody tr"):
            cells = [td.get_text(strip=True) for td in tr.select("td")]
            if cells and len(cells) == len(headers):
                rows.append(dict(zip(headers, cells)))

        return rows

    def remove_tags(self, tags: List[str]) -> "HTMLParser":
        """
        Remove specified tags from the document.

        Args:
            tags: List of tag names to remove

        Returns:
            Self for chaining
        """
        for tag_name in tags:
            for tag in self.soup.find_all(tag_name):
                tag.decompose()
        return self

    def get_clean_text(self) -> str:
        """Get cleaned text content without extra whitespace."""
        return re.sub(r'\s+', ' ', self.soup.get_text()).strip()

    def to_dict(self) -> Dict[str, Any]:
        """Convert parsed HTML to dictionary."""
        return {
            "title": self.soup.title.string if self.soup.title else "",
            "headings": {
                f"h{i}": self.find_all_text(f"h{i}") for i in range(1, 7)
            },
            "links": self.extract_links(),
            "text": self.get_clean_text()[:1000],  # Limit text length
        }