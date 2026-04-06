"""Playwright-based scraper for modern web applications."""

from typing import Dict, Any, List, Optional, Callable
import asyncio
from playwright.async_api import async_playwright, Browser, Page, TimeoutError as PlaywrightTimeout
from .base import BaseScraper


class PlaywrightScraper(BaseScraper):
    """Scraper using Playwright for modern JavaScript applications."""

    def __init__(
        self,
        config: Optional[Dict[str, Any]] = None,
        headless: bool = True,
    ):
        """
        Initialize Playwright scraper.

        Args:
            config: Configuration dictionary
            headless: Run browser in headless mode
        """
        super().__init__(config)
        self.headless = headless
        self.playwright = None
        self.browser: Optional[Browser] = None
        self.page: Optional[Page] = None

    async def _init_browser(self):
        """Initialize Playwright browser."""
        if self.browser:
            return

        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(headless=self.headless)
        self.context = await self.browser.new_context(
            user_agent=self.config.get(
                "user_agent",
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            )
        )

    async def _get_page(self) -> Page:
        """Get or create a new page."""
        if not self.browser:
            await self._init_browser()
        if not self.page or self.page.is_closed():
            self.page = await self.context.new_page()
        return self.page

    async def fetch(
        self,
        url: str,
        wait_for: Optional[str] = None,
        timeout: int = 30000,
        wait_until: str = "domcontentloaded",
    ) -> str:
        """
        Fetch page with JavaScript rendering.

        Args:
            url: URL to fetch
            wait_for: Optional selector to wait for
            timeout: Timeout in milliseconds
            wait_until: When to consider done (load, domcontentloaded, networkidle)

        Returns:
            Page HTML content
        """
        page = await self._get_page()

        try:
            response = await page.goto(url, timeout=timeout, wait_until=wait_until)

            if wait_for:
                await page.wait_for_selector(wait_for, timeout=timeout)

            return await page.content()

        except PlaywrightTimeout as e:
            self.errors.append(f"Timeout fetching {url}: {e}")
            return await page.content()  # Return partial content

    async def parse(self, content: str) -> Dict[str, Any]:
        """
        Parse HTML content.

        Args:
            content: HTML string

        Returns:
            Parsed data dictionary
        """
        from ..utils import HTMLParser
        parser = HTMLParser(content)
        return parser.to_dict()

    async def evaluate(self, script: str) -> Any:
        """Execute JavaScript in page context."""
        if not self.page:
            raise RuntimeError("No active page")
        return await self.page.evaluate(script)

    async def click(self, selector: str):
        """Click element."""
        await self.page.click(selector)

    async def type_text(self, selector: str, text: str, delay: int = 0):
        """Type text into input."""
        await self.page.type(selector, text, delay=delay)

    async def select_option(self, selector: str, value: str):
        """Select option from dropdown."""
        await self.page.select_option(selector, value)

    async def screenshot(self, path: str, full_page: bool = False):
        """Take screenshot of page."""
        await self.page.screenshot(path=path, full_page=full_page)

    async def scroll_to_bottom(self, step: int = 500):
        """Scroll to bottom of page gradually."""
        await self.page.evaluate(f"""
            async () => {{
                const delay = ms => new Promise(r => setTimeout(r, ms));
                const scrollStep = {step};
                const scrollHeight = document.body.scrollHeight;

                for (let i = 0; i < scrollHeight; i += scrollStep) {{
                    window.scrollTo(0, i);
                    await delay(100);
                }}
                window.scrollTo(0, scrollHeight);
            }}
        """)

    async def wait_for_network_idle(self, timeout: int = 30000):
        """Wait for network to be idle."""
        await self.page.wait_for_load_state("networkidle", timeout=timeout)

    async def close(self):
        """Close browser and cleanup."""
        if self.page:
            await self.page.close()
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()

    # Synchronous wrappers for convenience
    def fetch_sync(self, url: str, **kwargs) -> str:
        """Synchronous wrapper for fetch."""
        return asyncio.run(self.fetch(url, **kwargs))

    def scrape_sync(self, url: str, **kwargs) -> Dict[str, Any]:
        """Synchronous wrapper for scrape."""
        content = self.fetch_sync(url, **kwargs)
        return asyncio.run(self.parse(content))

    async def __aenter__(self):
        await self._init_browser()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()