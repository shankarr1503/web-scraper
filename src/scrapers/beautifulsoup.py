"""BeautifulSoup-based scraper implementation."""

from typing import Dict, Any, List, Optional
import requests
from bs4 import BeautifulSoup
from .base import BaseScraper
from ..utils import HTMLParser, RateLimiter, RetryHandler


class BeautifulSoupScraper(BaseScraper):
    """Scraper using requests and BeautifulSoup."""

    def __init__(
        self,
        config: Optional[Dict[str, Any]] = None,
        rate_limiter: Optional[RateLimiter] = None,
    ):
        """
        Initialize BeautifulSoup scraper.

        Args:
            config: Configuration dictionary
            rate_limiter: Optional rate limiter
        """
        super().__init__(config)
        self.rate_limiter = rate_limiter
        self.retry_handler = RetryHandler(
            max_retries=config.get("max_retries", 3) if config else 3
        )
        self.session = requests.Session()
        self._setup_session()

    def _setup_session(self):
        """Setup HTTP session with headers."""
        self.session.headers.update({
            "User-Agent": self.config.get(
                "user_agent",
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            ),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
            "Accept-Encoding": "gzip, deflate",
            "Connection": "keep-alive",
        })

    def fetch(self, url: str, **kwargs) -> str:
        """
        Fetch HTML content from URL.

        Args:
            url: URL to fetch
            **kwargs: Additional request parameters

        Returns:
            HTML content as string
        """
        if self.rate_limiter:
            self.rate_limiter.wait()

        timeout = kwargs.get("timeout", self.config.get("timeout", 30))

        def _fetch():
            response = self.session.get(url, timeout=timeout, **kwargs)
            response.raise_for_status()
            return response.text

        return self.retry_handler.execute(_fetch)

    def parse(self, content: str) -> Dict[str, Any]:
        """
        Parse HTML content.

        Args:
            content: HTML string

        Returns:
            Parsed data dictionary
        """
        parser = HTMLParser(content)
        return parser.to_dict()

    def scrape_links(self, url: str, selector: str = "a") -> List[str]:
        """
        Scrape all links from a page.

        Args:
            url: URL to scrape
            selector: CSS selector for links

        Returns:
            List of URLs
        """
        content = self.fetch(url)
        parser = HTMLParser(content)
        return parser.extract_links(base_url=url)

    def scrape_table(self, url: str, selector: str = "table") -> List[Dict[str, str]]:
        """
        Scrape HTML table from page.

        Args:
            url: URL to scrape
            selector: CSS selector for table

        Returns:
            List of row dictionaries
        """
        content = self.fetch(url)
        parser = HTMLParser(content)
        return parser.extract_table(selector)

    def scrape_multiple(self, urls: List[str], **kwargs) -> List[Dict[str, Any]]:
        """
        Scrape multiple URLs.

        Args:
            urls: List of URLs to scrape
            **kwargs: Additional arguments

        Returns:
            List of parsed data
        """
        results = []
        for url in urls:
            try:
                data = self.scrape(url, **kwargs)
                results.append(data)
            except Exception as e:
                self.errors.append(f"Error scraping {url}: {e}")
        return results