"""Summarization utilities for text."""

from typing import List, Dict, Any, Optional
from dataclasses import dataclass
import re
from collections import Counter


@dataclass
class Summary:
    """A text summary."""
    text: str
    sentences_included: int
    compression_ratio: float
    method: str


class Summarizer:
    """
    Text summarization using multiple methods.
    """

    def __init__(self):
        self.text_processor = None  # Will be imported to avoid circular imports

    def summarize(
        self,
        text: str,
        num_sentences: int = 5,
        method: str = "extractive",
    ) -> Summary:
        """
        Summarize text.

        Args:
            text: Input text
            num_sentences: Number of sentences in summary
            method: Summarization method

        Returns:
            Summary object
        """
        if method == "extractive":
            summary_text = self._extractive_summary(text, num_sentences)
        elif method == "keyword":
            summary_text = self._keyword_summary(text, num_sentences)
        else:
            summary_text = self._extractive_summary(text, num_sentences)

        # Calculate compression ratio
        original_len = len(text)
        summary_len = len(summary_text)
        compression = summary_len / original_len if original_len > 0 else 0

        # Count sentences
        sentences = self._split_sentences(summary_text)
        sentences_included = len(sentences)

        return Summary(
            text=summary_text,
            sentences_included=sentences_included,
            compression_ratio=compression,
            method=method,
        )

    def _extractive_summary(
        self,
        text: str,
        num_sentences: int,
    ) -> str:
        """Extract most important sentences based on word frequency."""
        # Split into sentences
        sentences = self._split_sentences(text)

        if len(sentences) <= num_sentences:
            return text

        # Calculate word frequencies
        words = re.findall(r'\b[a-zA-Z]+\b', text.lower())
        word_freq = Counter(words)

        # Score each sentence
        sentence_scores = []
        for i, sentence in enumerate(sentences):
            # Get words in this sentence
            sentence_words = re.findall(r'\b[a-zA-Z]+\b', sentence.lower())

            # Skip very short sentences
            if len(sentence_words) < 5:
                continue

            # Calculate score (sum of word frequencies / number of words)
            score = sum(word_freq.get(w.lower(), 0) for w in sentence_words)
            score = score / len(sentence_words)

            # Boost first sentence (often contains main idea)
            if i == 0:
                score *= 1.5

            sentence_scores.append((i, sentence, score))

        # Sort by score and take top N
        sentence_scores.sort(key=lambda x: x[2], reverse=True)
        top_sentences = sentence_scores[:num_sentences]

        # Restore original order
        top_sentences.sort(key=lambda x: x[0])

        # Combine
        return " ".join(s[1] for s in top_sentences)

    def _keyword_summary(
        self,
        text: str,
        num_sentences: int,
    ) -> str:
        """Summarize by extracting sentences containing keywords."""
        # Extract keywords
        words = re.findall(r'\b[a-zA-Z]+\b', text.lower())
        word_freq = Counter(words)

        # Remove stop words
        stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
                     'of', 'with', 'by', 'from', 'as', 'is', 'was', 'are', 'were'}
        word_freq = {w: f for w, f in word_freq.items() if w not in stop_words and len(w) > 3}

        if not word_freq:
            return self._extractive_summary(text, num_sentences)

        # Get top keywords
        top_keywords = set(w for w, _ in sorted(word_freq.items(), key=lambda x: x[1], reverse=True)[:20])

        # Score sentences by keyword presence
        sentences = self._split_sentences(text)
        sentence_scores = []

        for i, sentence in enumerate(sentences):
            sentence_lower = sentence.lower()
            keywords_found = sum(1 for kw in top_keywords if kw in sentence_lower)
            score = keywords_found / max(len(sentence.split()), 1)

            sentence_scores.append((i, sentence, score))

        # Sort and take top N
        sentence_scores.sort(key=lambda x: x[2], reverse=True)
        top_sentences = sentence_scores[:num_sentences]

        # Restore order
        top_sentences.sort(key=lambda x: x[0])

        return " ".join(s[1] for s in top_sentences)

    def _split_sentences(self, text: str) -> List[str]:
        """Split text into sentences."""
        # More robust sentence splitting
        sentences = re.split(r'(?<=[.!?])\s+', text)
        sentences = [s.strip() for s in sentences if s.strip() and len(s.strip()) > 10]
        return sentences

    def summarize_by_paragraphs(
        self,
        text: str,
        max_paragraphs: int = 3,
    ) -> str:
        """Summarize by selecting most important paragraphs."""
        # Split into paragraphs
        paragraphs = text.split('\n\n')

        if len(paragraphs) <= max_paragraphs:
            return text

        # Score each paragraph by length and position
        paragraph_scores = []
        for i, para in enumerate(paragraphs):
            words = len(para.split())

            # Boost first paragraph, penalize very short ones
            score = words
            if i == 0:
                score *= 1.3
            if words < 20:
                score *= 0.5

            paragraph_scores.append((i, para, score))

        # Sort and take top N
        paragraph_scores.sort(key=lambda x: x[2], reverse=True)
        top_paragraphs = paragraph_scores[:max_paragraphs]

        # Restore order
        top_paragraphs.sort(key=lambda x: x[0])

        return '\n\n'.join(p[1] for p in top_paragraphs)

    def generate_headline(self, text: str) -> str:
        """Generate a headline for the text."""
        # Get the most important sentence
        summary = self.summarize(text, num_sentences=1)

        # Clean up the sentence
        headline = summary.text.strip()

        # Make it concise
        if len(headline) > 100:
            # Try to cut at a natural boundary
            for delimiter in [', ', '; ', ' - ', ': ']:
                if delimiter in headline:
                    idx = headline.rfind(delimiter)
                    if idx < 80:
                        headline = headline[:idx]
                        break

        # Capitalize first letter
        if headline:
            headline = headline[0].upper() + headline[1:]

        return headline

    def bullet_summary(
        self,
        text: str,
        max_points: int = 7,
    ) -> List[str]:
        """Create a bullet-point summary."""
        sentences = self._split_sentences(text)

        if len(sentences) <= max_points:
            return sentences

        # Use extractive summary approach
        summary = self._extractive_summary(text, max_points)
        return self._split_sentences(summary)