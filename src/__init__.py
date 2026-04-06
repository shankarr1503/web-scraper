"""
Web Scraper Project
A comprehensive, production-ready web scraping framework.
"""

__version__ = "1.0.0"
__author__ = "Web Scraper Team"

from .config import Config
from .utils import Logger, RateLimiter, RetryHandler
from .scrapers import BaseScraper, BeautifulSoupScraper, SeleniumScraper, PlaywrightScraper

__all__ = [
    "Config",
    "Logger",
    "RateLimiter",
    "RetryHandler",
    "BaseScraper",
    "BeautifulSoupScraper",
    "SeleniumScraper",
    "PlaywrightScraper",
]