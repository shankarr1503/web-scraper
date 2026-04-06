"""Main entry point for the web scraper."""

import argparse
import asyncio
import sys
from pathlib import Path
from typing import Optional
from ..scrapers import BeautifulSoupScraper, SeleniumScraper, PlaywrightScraper
from ..utils import RateLimiter, DataExporter
from ..config import Config


def create_scraper(
    scraper_type: str,
    config: Optional[Config] = None,
    **kwargs
):
    """
    Factory function to create a scraper instance.

    Args:
        scraper_type: Type of scraper (beautifulsoup, selenium, playwright)
        config: Configuration object
        **kwargs: Additional scraper-specific arguments

    Returns:
        Scraper instance
    """
    config_dict = config.to_dict() if config else {}

    if scraper_type == "beautifulsoup":
        rate_limiter = RateLimiter(requests_per_minute=config.requests_per_minute)
        return BeautifulSoupScraper(config_dict, rate_limiter)

    elif scraper_type == "selenium":
        return SeleniumScraper(config_dict, **kwargs)

    elif scraper_type == "playwright":
        return PlaywrightScraper(config_dict, **kwargs)

    else:
        raise ValueError(f"Unknown scraper type: {scraper_type}")


async def scrape_url(
    url: str,
    scraper_type: str = "beautifulsoup",
    config: Optional[Config] = None,
    **kwargs
) -> dict:
    """Scrape a single URL."""
    scraper = create_scraper(scraper_type, config, **kwargs)

    if scraper_type == "playwright":
        async with scraper:
            content = await scraper.fetch(url, wait_for=kwargs.get("wait_for"))
            data = await scraper.parse(content)
    else:
        content = scraper.fetch(url)
        data = scraper.parse(content)

    return data


async def scrape_multiple(
    urls: list,
    scraper_type: str = "beautifulsoup",
    config: Optional[Config] = None,
    export: bool = True,
    **kwargs
) -> list:
    """Scrape multiple URLs."""
    scraper = create_scraper(scraper_type, config, **kwargs)

    results = []

    if scraper_type == "playwright":
        async with scraper:
            for url in urls:
                try:
                    content = await scraper.fetch(url, wait_for=kwargs.get("wait_for"))
                    data = await scraper.parse(content)
                    results.append(data)
                except Exception as e:
                    print(f"Error scraping {url}: {e}")
    else:
        for url in urls:
            try:
                content = scraper.fetch(url)
                data = scraper.parse(content)
                results.append(data)
            except Exception as e:
                print(f"Error scraping {url}: {e}")

    if export and results:
        exporter = DataExporter()
        filepath = exporter.export_json(results)
        print(f"Results exported to: {filepath}")

    return results


def main():
    """CLI entry point."""
    parser = argparse.ArgumentParser(description="Web Scraper CLI")
    parser.add_argument("url", help="URL to scrape")
    parser.add_argument(
        "--scraper",
        choices=["beautifulsoup", "selenium", "playwright"],
        default="beautifulsoup",
        help="Scraper type"
    )
    parser.add_argument(
        "--output",
        "-o",
        help="Output file path"
    )
    parser.add_argument(
        "--format",
        choices=["json", "csv", "excel"],
        default="json",
        help="Output format"
    )
    parser.add_argument(
        "--wait-for",
        help="CSS selector to wait for (Selenium/Playwright)"
    )
    parser.add_argument(
        "--headless",
        action="store_true",
        default=True,
        help="Run browser in headless mode"
    )

    args = parser.parse_args()

    config = Config.from_env()
    results = []

    try:
        if args.scraper == "playwright":
            results = asyncio.run(scrape_multiple(
                [args.url],
                args.scraper,
                config,
                wait_for=args.wait_for
            ))
        else:
            scraper = create_scraper(args.scraper, config, headless=args.headless)
            content = scraper.fetch(args.url)
            results = [scraper.parse(content)]

        if args.output:
            exporter = DataExporter()
            if args.format == "json":
                exporter.export_json(results, args.output)
            elif args.format == "csv":
                exporter.export_csv(results, args.output)
            elif args.format == "excel":
                exporter.export_excel(results, args.output)
            print(f"Exported to {args.output}")
        else:
            import json
            print(json.dumps(results, indent=2))

    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()