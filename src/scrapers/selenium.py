"""Selenium-based scraper for JavaScript-heavy pages."""

from typing import Dict, Any, List, Optional
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.firefox.options import Options as FirefoxOptions
from .base import BaseScraper


class SeleniumScraper(BaseScraper):
    """Scraper using Selenium WebDriver for JavaScript-rendered content."""

    def __init__(
        self,
        config: Optional[Dict[str, Any]] = None,
        browser: str = "chrome",
        headless: bool = True,
    ):
        """
        Initialize Selenium scraper.

        Args:
            config: Configuration dictionary
            browser: Browser to use (chrome, firefox)
            headless: Run browser in headless mode
        """
        super().__init__(config)
        self.browser = browser
        self.headless = headless
        self.driver: Optional[webdriver.Chrome] = None
        self._setup_driver()

    def _setup_driver(self):
        """Setup Selenium WebDriver."""
        if self.browser == "chrome":
            options = ChromeOptions()
            if self.headless:
                options.add_argument("--headless=new")
            options.add_argument("--no-sandbox")
            options.add_argument("--disable-dev-shm-usage")
            options.add_argument("--disable-gpu")
            options.add_argument("--window-size=1920,1080")
            options.add_argument(
                "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            )
            self.driver = webdriver.Chrome(options=options)
        elif self.browser == "firefox":
            options = FirefoxOptions()
            if self.headless:
                options.add_argument("--headless")
            self.driver = webdriver.Firefox(options=options)
        else:
            raise ValueError(f"Unsupported browser: {self.browser}")

    def fetch(self, url: str, wait_for: Optional[str] = None, timeout: int = 30) -> str:
        """
        Fetch page with JavaScript execution.

        Args:
            url: URL to fetch
            wait_for: Optional CSS selector to wait for
            timeout: Wait timeout in seconds

        Returns:
            Page source HTML
        """
        if not self.driver:
            raise RuntimeError("WebDriver not initialized")

        self.driver.get(url)

        if wait_for:
            try:
                WebDriverWait(self.driver, timeout).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, wait_for))
                )
            except TimeoutException:
                self.errors.append(f"Timeout waiting for {wait_for} on {url}")

        return self.driver.page_source

    def parse(self, content: str) -> Dict[str, Any]:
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

    def find_elements(self, selector: str) -> List[Any]:
        """
        Find elements using CSS selector.

        Args:
            selector: CSS selector

        Returns:
            List of WebElement objects
        """
        if not self.driver:
            raise RuntimeError("WebDriver not initialized")
        return self.driver.find_elements(By.CSS_SELECTOR, selector)

    def click_element(self, selector: str):
        """Click an element."""
        element = self.driver.find_element(By.CSS_SELECTOR, selector)
        element.click()

    def scroll_to_element(self, selector: str):
        """Scroll to element."""
        element = self.driver.find_element(By.CSS_SELECTOR, selector)
        self.driver.execute_script("arguments[0].scrollIntoView(true);", element)

    def execute_script(self, script: str, *args):
        """Execute custom JavaScript."""
        return self.driver.execute_script(script, *args)

    def close(self):
        """Close the WebDriver."""
        if self.driver:
            self.driver.quit()
            self.driver = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()