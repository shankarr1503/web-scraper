"""Base scraper class."""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
from pathlib import Path
import json
from datetime import datetime


class BaseScraper(ABC):
    """Abstract base class for all scrapers."""

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize base scraper.

        Args:
            config: Configuration dictionary
        """
        self.config = config or {}
        self.session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.results: List[Dict[str, Any]] = []
        self.errors: List[str] = []

    @abstractmethod
    def fetch(self, url: str, **kwargs) -> Any:
        """
        Fetch content from URL.

        Args:
            url: URL to fetch
            **kwargs: Additional arguments

        Returns:
            Raw content
        """
        pass

    @abstractmethod
    def parse(self, content: Any) -> Dict[str, Any]:
        """
        Parse fetched content.

        Args:
            content: Raw content from fetch

        Returns:
            Parsed data
        """
        pass

    def scrape(self, url: str, **kwargs) -> Dict[str, Any]:
        """
        Complete scrape workflow.

        Args:
            url: URL to scrape
            **kwargs: Additional arguments

        Returns:
            Scraped and parsed data
        """
        try:
            content = self.fetch(url, **kwargs)
            data = self.parse(content)
            self.results.append(data)
            return data
        except Exception as e:
            error_msg = f"Error scraping {url}: {str(e)}"
            self.errors.append(error_msg)
            raise

    def save_results(self, filepath: Optional[str] = None) -> str:
        """
        Save scraping results to file.

        Args:
            filepath: Output file path

        Returns:
            Path to saved file
        """
        if filepath is None:
            filepath = f"data/scraped_{self.session_id}.json"

        Path(filepath).parent.mkdir(parents=True, exist_ok=True)

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump({
                "session_id": self.session_id,
                "results": self.results,
                "errors": self.errors,
                "timestamp": datetime.now().isoformat(),
            }, f, indent=2, default=str)

        return filepath

    def get_stats(self) -> Dict[str, Any]:
        """Get scraping statistics."""
        return {
            "total_scraped": len(self.results),
            "total_errors": len(self.errors),
            "session_id": self.session_id,
        }