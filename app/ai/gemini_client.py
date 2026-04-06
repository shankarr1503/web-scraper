"""
Thin wrapper around the google-genai SDK (replaces deprecated google-generativeai).
Falls back to a template-based stub when no API key is configured.
"""
from __future__ import annotations

import json
import time
from typing import Any, Optional

from app.core.settings import settings
from app.storage.content_cache import cache


class GeminiClient:
    """Call Gemini; use cache when possible; fall back gracefully."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model:   Optional[str] = None,
    ) -> None:
        self._key    = api_key or settings.get("gemini_api_key")
        self._model  = model or settings.get("gemini_model") or "gemini-1.5-flash"
        self._client = None
        self._available = False
        self._init_client()

    # ── initialisation ────────────────────────────────────────────────────

    def _init_client(self) -> None:
        if not self._key:
            return
        try:
            from google import genai  # type: ignore
            self._client = genai.Client(api_key=self._key)
            self._available = True
        except Exception as exc:
            print(f"[GeminiClient] Init failed: {exc}")

    @property
    def is_available(self) -> bool:
        return self._available

    # ── primary API ───────────────────────────────────────────────────────

    def generate(
        self,
        prompt:             str,
        system_instruction: str = "",
        temperature:        float = 0.7,
        use_cache:          bool  = True,
    ) -> str:
        cache_key = f"{system_instruction}|||{prompt}"
        if use_cache:
            cached = cache.get_ai(cache_key)
            if cached:
                return cached

        if not self._available:
            result = self._fallback(prompt)
            if use_cache:
                cache.set_ai(cache_key, result, model="fallback")
            return result

        full_prompt = f"{system_instruction}\n\n{prompt}" if system_instruction else prompt
        result = self._call_with_retry(full_prompt, temperature)
        if use_cache:
            cache.set_ai(cache_key, result, model=self._model)
        return result

    def generate_json(
        self,
        prompt:             str,
        system_instruction: str = "",
        temperature:        float = 0.5,
    ) -> dict | list:
        """Request structured JSON output. Raises RuntimeError on quota/API failure."""
        json_prompt = (
            f"{system_instruction}\n\n"
            f"IMPORTANT: Respond with valid JSON only. No markdown, no prose.\n\n"
            f"{prompt}"
        )
        raw = self.generate(json_prompt, temperature=temperature, use_cache=True)
        raw = raw.strip()

        # Surface quota / availability errors immediately — don't silently return {}
        if raw.startswith("[QUOTA EXHAUSTED]"):
            raise RuntimeError(
                "Gemini API daily quota exhausted (free tier: 20 req/day).\n\n"
                "Options:\n"
                "  1. Wait until tomorrow (quota resets at midnight UTC)\n"
                "  2. Switch to gemini-1.5-flash in Settings (higher free quota)\n"
                "  3. Upgrade to Pay-as-you-go at aistudio.google.com"
            )
        if raw.startswith("[AI content generation is unavailable"):
            raise RuntimeError(
                "Gemini API key not configured or invalid.\n"
                "Go to Settings → paste your API key → Test Connection."
            )

        if raw.startswith("```"):
            raw = raw.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            # Try to extract JSON object from response (model sometimes adds preamble)
            import re
            m = re.search(r"\{.*\}", raw, re.DOTALL)
            if m:
                try:
                    return json.loads(m.group())
                except json.JSONDecodeError:
                    pass
            raise RuntimeError(
                f"Gemini returned invalid JSON (response truncated or malformed).\n"
                f"Try switching to gemini-1.5-flash in Settings for more reliable responses.\n"
                f"Raw preview: {raw[:200]}"
            )

    # ── internal ──────────────────────────────────────────────────────────

    def _call_with_retry(self, prompt: str, temperature: float, max_retries: int = 3) -> str:
        delay = 2.0
        for attempt in range(max_retries):
            try:
                from google import genai         # type: ignore
                from google.genai import types   # type: ignore
                response = self._client.models.generate_content(
                    model=self._model,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        temperature=temperature,
                    ),
                )
                return response.text or ""
            except Exception as exc:
                exc_str = str(exc)
                # ── 429 quota exhausted — honour the retryDelay from the API ──
                if "429" in exc_str or "RESOURCE_EXHAUSTED" in exc_str:
                    retry_delay = self._parse_retry_delay(exc_str)
                    if retry_delay and retry_delay > 120:
                        # Quota is a hard daily limit — no point retrying now
                        print(f"[GeminiClient] Daily quota exhausted. "
                              f"Retry in {retry_delay:.0f}s (~{retry_delay/60:.1f} min). "
                              f"Consider upgrading your Gemini API plan.")
                        return self._quota_fallback()
                    actual_delay = max(retry_delay or delay, delay)
                    if attempt < max_retries - 1:
                        print(f"[GeminiClient] 429 rate-limit — waiting {actual_delay:.0f}s "
                              f"(attempt {attempt+1}/{max_retries})")
                        time.sleep(actual_delay)
                        delay = actual_delay * 2
                        continue
                    else:
                        print(f"[GeminiClient] 429 quota exhausted after {max_retries} attempts.")
                        return self._quota_fallback()
                # ── Other errors — exponential back-off ───────────────────────
                if attempt < max_retries - 1:
                    time.sleep(delay)
                    delay *= 2
                else:
                    print(f"[GeminiClient] Generation failed after {max_retries} attempts: {exc}")
                    return self._fallback(prompt)
        return ""

    @staticmethod
    def _parse_retry_delay(error_str: str) -> float | None:
        """Extract retryDelay seconds from a 429 error string."""
        import re
        # Format 1: 'retryDelay': '57s'
        m = re.search(r"retryDelay['\"\s:]+(\d+(?:\.\d+)?)", error_str)
        if m:
            return float(m.group(1))
        # Format 2: "retry in 57.27s"
        m = re.search(r"retry.*?(\d+(?:\.\d+)?)\s*s", error_str, re.IGNORECASE)
        if m:
            return float(m.group(1))
        return None

    @staticmethod
    def _quota_fallback() -> str:
        return (
            "[QUOTA EXHAUSTED] Your Gemini API free tier limit (20 requests/day) has been reached.\n\n"
            "Options:\n"
            "  1. Wait until tomorrow (quota resets at midnight UTC)\n"
            "  2. Upgrade to Gemini API Pay-as-you-go plan\n"
            "  3. Use a different API key\n\n"
            "Go to: https://aistudio.google.com/ → Settings → API Keys"
        )

    @staticmethod
    def _fallback(prompt: str) -> str:
        """Return a templated response when Gemini is unavailable."""
        return (
            "[AI content generation is unavailable — Gemini API key not configured "
            "or quota exceeded.]\n\n"
            f"Topic: {prompt[:200]}...\n\n"
            "Please set your Gemini API key in Settings to enable AI-assisted writing."
        )

    # ── ping ─────────────────────────────────────────────────────────────

    def test_connection(self) -> tuple[bool, str]:
        """Returns (ok, message). Used by Settings view."""
        if not self._key:
            return False, "No API key configured."
        try:
            t0     = time.time()
            result = self.generate("Say OK in one word.", use_cache=False)
            ms     = int((time.time() - t0) * 1000)
            if result.startswith("[QUOTA EXHAUSTED]"):
                return False, "Daily quota exhausted (20 req/day free tier). Wait or upgrade plan."
            if result.startswith("[AI content"):
                return False, "API key set but generation failed. Check quota or model name."
            return True, f"Connected ({ms} ms). Response: {result[:30]}"
        except Exception as exc:
            return False, str(exc)


# Module-level default client
_default_client: Optional[GeminiClient] = None


def get_client() -> GeminiClient:
    global _default_client
    if _default_client is None:
        _default_client = GeminiClient()
    return _default_client


def refresh_client() -> None:
    """Call after API key / model change in settings."""
    global _default_client
    _default_client = GeminiClient()
