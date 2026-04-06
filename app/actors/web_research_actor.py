"""
Apify-style Web Research Actor.
Scrapes domain-appropriate seed URLs + any user-provided URLs,
synthesizes content via the existing SME engine, and stores results.
"""
from __future__ import annotations

import sys
import os
from pathlib import Path
from typing import Any, List, Optional

from .base_actor import BaseActor

# Ensure src/ is importable
_ROOT = Path(__file__).resolve().parents[2]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))


class WebResearchActor(BaseActor):
    """
    Scrapes web content and synthesises it using the existing SME engine.

    result: dict with keys 'synthesis', 'expert_response', 'sources', 'raw_texts'
    """

    def __init__(
        self,
        topic:       str,
        domain:      str,
        extra_urls:  Optional[List[str]] = None,
        depth:       str = "graduate",   # undergraduate | graduate | doctoral
        max_sources: int = 5,
    ) -> None:
        super().__init__(name=f"Research: {topic[:30]}")
        self.topic       = topic
        self.domain      = domain
        self.extra_urls  = extra_urls or []
        self.depth       = depth
        self.max_sources = max_sources

    def run(self) -> None:
        from app.domains import get_domain
        domain_obj = get_domain(self.domain)

        # Build URL list: seed URLs + user-supplied
        seed_urls   = domain_obj.get_seed_urls()[:3]
        urls_to_scrape = (self.extra_urls + seed_urls)[:self.max_sources]

        self._report_progress(0.05, "Starting research…")

        raw_texts: List[str] = []
        sources:   List[str] = []

        for i, url in enumerate(urls_to_scrape):
            if self.is_cancelled:
                return
            content = self._scrape_url(url)
            if content:
                raw_texts.append(content)
                sources.append(url)
            self._report_progress(0.1 + 0.5 * (i + 1) / len(urls_to_scrape),
                                   f"Scraped {i+1}/{len(urls_to_scrape)}")

        if self.is_cancelled:
            return

        self._report_progress(0.65, "Synthesising research…")
        synthesis = self._synthesise(raw_texts, sources)

        self._report_progress(0.85, "Generating expert overview…")
        expert_response = self._expert_overview(synthesis)

        self.result = {
            "topic":          self.topic,
            "domain":         self.domain,
            "sources":        sources,
            "raw_texts":      raw_texts,
            "synthesis":      synthesis,
            "expert_response": expert_response,
            "context_text":   self._build_context(synthesis, expert_response),
        }

    # ── Scraping ──────────────────────────────────────────────────────────

    def _scrape_url(self, url: str) -> str:
        from app.storage.content_cache import cache

        cached = cache.get_scraped(url)
        if cached:
            return cached

        try:
            from src.scrapers.beautifulsoup import BeautifulSoupScraper  # type: ignore
            scraper = BeautifulSoupScraper()
            result  = scraper.scrape(url)
            text    = result.get("text", "") if isinstance(result, dict) else str(result)
            text    = text[:8000]   # cap per source
            cache.set_scraped(url, text, domain=self.domain)
            return text
        except Exception:
            pass

        # Fallback: requests + basic text extraction
        try:
            import requests
            from bs4 import BeautifulSoup
            resp = requests.get(url, timeout=10, headers={"User-Agent": "EdTechBot/1.0"})
            soup = BeautifulSoup(resp.text, "html.parser")
            for tag in soup(["script", "style", "nav", "footer"]):
                tag.decompose()
            text = soup.get_text(separator=" ", strip=True)[:8000]
            cache.set_scraped(url, text, domain=self.domain)
            return text
        except Exception as exc:
            print(f"[WebResearchActor] Failed to scrape {url}: {exc}")
            return ""

    # ── Synthesis ─────────────────────────────────────────────────────────

    def _synthesise(self, texts: List[str], sources: List[str]) -> str:
        if not texts:
            return f"No web content retrieved for topic: {self.topic}"
        try:
            from src.ai.research_synthesizer import ResearchSynthesizer  # type: ignore
            synthesizer = ResearchSynthesizer()
            combined    = [{"url": s, "text": t, "title": s} for s, t in zip(sources, texts)]
            result      = synthesizer.synthesize(combined, self.topic)
            if hasattr(result, "full_synthesis"):
                return result.full_synthesis
            if isinstance(result, dict):
                return result.get("synthesis", str(result))
            return str(result)
        except Exception:
            return "\n\n".join(texts[:3])[:5000]

    def _expert_overview(self, synthesis: str) -> str:
        if not synthesis:
            return ""
        try:
            from src.ai.expert_engine import ExpertEngine, ExpertiseLevel  # type: ignore
            engine = ExpertEngine()
            level_map = {
                "undergraduate": ExpertiseLevel.UNDERGRADUATE,
                "graduate":      ExpertiseLevel.GRADUATE,
                "doctoral":      ExpertiseLevel.DOCTORAL,
            }
            level    = level_map.get(self.depth, ExpertiseLevel.GRADUATE)
            response = engine.generate_response(
                question=f"Explain {self.topic} comprehensively.",
                context=synthesis[:3000],
                expertise_level=level,
            )
            return response.content if hasattr(response, "content") else str(response)
        except Exception:
            return synthesis[:2000]

    def _build_context(self, synthesis: str, expert: str) -> str:
        """Short context string passed to Course/BookAI actors."""
        parts = []
        if synthesis:
            parts.append(f"Research synthesis:\n{synthesis[:1500]}")
        if expert:
            parts.append(f"Expert overview:\n{expert[:1000]}")
        return "\n\n".join(parts)
