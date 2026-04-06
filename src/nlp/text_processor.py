"""Text processing utilities for scraped content."""

from typing import List, Dict, Any, Set, Tuple, Optional
from dataclasses import dataclass
import re
from collections import Counter
import hashlib


@dataclass
class ProcessedText:
    """Container for processed text."""
    original: str
    cleaned: str
    sentences: List[str]
    tokens: List[str]
    word_count: int
    sentence_count: int
    reading_time_minutes: float
    language: Optional[str] = None


class TextProcessor:
    """
    Comprehensive text processing for web content.
    """

    # Common English stop words
    STOP_WORDS = {
        'i', 'me', 'my', 'myself', 'we', 'our', 'ours', 'ourselves', 'you', "you're",
        "you've", "you'll", "you'd", 'your', 'yours', 'yourself', 'yourselves', 'he',
        'him', 'his', 'himself', 'she', "she's", 'her', 'hers', 'herself', 'it', "it's",
        'its', 'itself', 'they', 'them', 'their', 'theirs', 'themselves', 'what', 'which',
        'who', 'whom', 'this', 'that', "that'll", 'these', 'those', 'am', 'is', 'are',
        'was', 'were', 'be', 'been', 'being', 'have', 'has', 'had', 'having', 'do',
        'does', 'did', 'doing', 'a', 'an', 'the', 'and', 'but', 'if', 'or', 'because',
        'as', 'until', 'while', 'of', 'at', 'by', 'for', 'with', 'about', 'against',
        'between', 'into', 'through', 'during', 'before', 'after', 'above', 'below',
        'to', 'from', 'up', 'down', 'in', 'out', 'on', 'off', 'over', 'under', 'again',
        'further', 'then', 'once', 'here', 'there', 'when', 'where', 'why', 'how', 'all',
        'each', 'few', 'more', 'most', 'other', 'some', 'such', 'no', 'nor', 'not',
        'only', 'own', 'same', 'so', 'than', 'too', 'very', 's', 't', 'can', 'will',
        'just', 'don', "don't", 'should', "should've", 'now', 'd', 'll', 'm', 'o', 're',
        've', 'y', 'ain', 'aren', "aren't", 'couldn', "couldn't", 'didn', "didn't",
        'doesn', "doesn't", 'hadn', "hadn't", 'hasn', "hasn't", 'haven', "haven't",
        'isn', "isn't", 'ma', 'mightn', "mightn't", 'mustn', "mustn't", 'needn',
        "needn't", 'shan', "shan't", 'shouldn', "shouldn't", 'wasn', "wasn't", 'weren',
        "weren't", 'won', "won't", 'wouldn', "wouldn't"
    }

    def __init__(self):
        self.custom_stop_words: Set[str] = set()

    def process(self, text: str) -> ProcessedText:
        """
        Process text through the complete pipeline.

        Args:
            text: Raw input text

        Returns:
            ProcessedText with all analysis
        """
        # Clean the text
        cleaned = self.clean(text)

        # Tokenize
        tokens = self.tokenize(cleaned)

        # Split into sentences
        sentences = self.split_sentences(cleaned)

        # Calculate metrics
        word_count = len(tokens)
        sentence_count = len(sentences)

        # Estimate reading time (average 200 words per minute)
        reading_time = word_count / 200

        # Detect language (simple heuristic)
        language = self.detect_language(cleaned)

        return ProcessedText(
            original=text,
            cleaned=cleaned,
            sentences=sentences,
            tokens=tokens,
            word_count=word_count,
            sentence_count=sentence_count,
            reading_time_minutes=reading_time,
            language=language,
        )

    def clean(self, text: str) -> str:
        """Clean and normalize text."""
        # Remove HTML tags
        text = re.sub(r'<[^>]+>', ' ', text)

        # Remove URLs
        text = re.sub(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+', '', text)

        # Remove email addresses
        text = re.sub(r'\S+@\S+', ' ', text)

        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)

        # Remove special characters but keep sentence punctuation
        text = re.sub(r'[^\w\s.,!?;:\'"-]', ' ', text)

        return text.strip()

    def tokenize(self, text: str) -> List[str]:
        """Tokenize text into words."""
        # Convert to lowercase and split
        words = re.findall(r'\b[a-zA-Z]+\b', text.lower())

        # Remove stop words
        stop_words = self.STOP_WORDS | self.custom_stop_words
        words = [w for w in words if w not in stop_words and len(w) > 2]

        return words

    def split_sentences(self, text: str) -> List[str]:
        """Split text into sentences."""
        # Simple sentence splitting
        sentences = re.split(r'[.!?]+', text)
        sentences = [s.strip() for s in sentences if s.strip() and len(s.strip()) > 10]
        return sentences

    def extract_keywords(
        self,
        text: str,
        top_n: int = 10,
        min_length: int = 3,
    ) -> List[Tuple[str, int]]:
        """
        Extract top keywords from text.

        Returns:
            List of (keyword, frequency) tuples
        """
        tokens = self.tokenize(text)

        # Filter by minimum length
        tokens = [t for t in tokens if len(t) >= min_length]

        # Count frequencies
        counter = Counter(tokens)

        return counter.most_common(top_n)

    def extract_ngrams(
        self,
        text: str,
        n: int = 2,
        top_n: int = 10,
    ) -> List[Tuple[str, int]]:
        """Extract n-grams (bigrams, trigrams, etc.)."""
        words = re.findall(r'\b[a-zA-Z]+\b', text.lower())

        # Create n-grams
        ngrams = []
        for i in range(len(words) - n + 1):
            ngram = ' '.join(words[i:i+n])
            ngrams.append(ngram)

        # Count and return top
        counter = Counter(ngrams)
        return counter.most_common(top_n)

    def detect_language(self, text: str) -> Optional[str]:
        """Simple language detection based on common words."""
        if not text:
            return None

        text_lower = text.lower()

        # Language indicators
        languages = {
            'en': ['the', 'is', 'are', 'was', 'were', 'and', 'of', 'to', 'a', 'in'],
            'es': ['el', 'la', 'los', 'las', 'es', 'son', 'de', 'en', 'que', 'y'],
            'fr': ['le', 'la', 'les', 'est', 'sont', 'de', 'en', 'que', 'et', 'un'],
            'de': ['der', 'die', 'das', 'ist', 'sind', 'von', 'und', 'in', 'zu', 'den'],
        }

        scores = {}
        for lang, indicators in languages.items():
            score = sum(1 for ind in indicators if ind in text_lower)
            scores[lang] = score

        max_score = max(scores.values())
        if max_score > 2:
            return max(scores, key=scores.get)

        return 'en'  # Default to English

    def calculate_readability(
        self,
        text: str,
    ) -> Dict[str, float]:
        """Calculate various readability metrics."""
        words = re.findall(r'\b[a-zA-Z]+\b', text)
        sentences = self.split_sentences(text)

        if not words or not sentences:
            return {
                "flesch_reading_ease": 0,
                "flesch_kincaid_grade": 0,
                "avg_sentence_length": 0,
                "avg_word_length": 0,
            }

        # Average sentence length
        avg_sentence_length = len(words) / len(sentences)

        # Average word length
        avg_word_length = sum(len(w) for w in words) / len(words)

        # Simplified Flesch Reading Ease
        # (approximate formula)
        syllable_count = sum(self._count_syllables(w) for w in words)

        if len(words) > 0 and len(sentences) > 0:
            words_per_sentence = len(words) / len(sentences)
            syllables_per_word = syllable_count / len(words)

            flesch_reading_ease = 206.835 - 1.015 * words_per_sentence - 84.6 * syllables_per_word
            flesch_kincaid_grade = 0.39 * words_per_sentence + 11.8 * syllables_per_word - 15.59
        else:
            flesch_reading_easy = 0
            flesch_kincaid_grade = 0

        return {
            "flesch_reading_ease": max(0, min(100, flesch_reading_ease)),
            "flesch_kincaid_grade": max(0, flesch_kincaid_grade),
            "avg_sentence_length": avg_sentence_length,
            "avg_word_length": avg_word_length,
            "total_words": len(words),
            "total_sentences": len(sentences),
        }

    def _count_syllables(self, word: str) -> int:
        """Count syllables in a word (approximate)."""
        word = word.lower()
        vowels = 'aeiouy'

        if not word:
            return 0

        count = 0
        prev_was_vowel = False

        for char in word:
            is_vowel = char in vowels
            if is_vowel and not prev_was_vowel:
                count += 1
            prev_was_vowel = is_vowel

        # Adjust for silent e
        if word.endswith('e') and count > 1:
            count -= 1

        # Ensure at least 1 syllable
        return max(1, count)

    def extract_topics(
        self,
        text: str,
        num_topics: int = 5,
    ) -> List[Dict[str, Any]]:
        """Extract main topics from text (simple implementation)."""
        # Get keywords
        keywords = self.extract_keywords(text, top_n=20)

        # Get bigrams
        bigrams = self.extract_ngrams(text, n=2, top_n=10)

        # Combine and score
        topic_scores = {}

        # Score keywords
        for word, freq in keywords:
            topic_scores[word] = freq

        # Score bigrams (boost by 1.5x as they're more specific)
        for bigram, freq in bigrams:
            topic_scores[bigram] = freq * 1.5

        # Sort and get top topics
        sorted_topics = sorted(topic_scores.items(), key=lambda x: x[1], reverse=True)

        topics = []
        for topic, score in sorted_topics[:num_topics]:
            topics.append({
                "topic": topic,
                "score": score,
                "type": "bigram" if " " in topic else "keyword",
            })

        return topics

    def get_text_hash(self, text: str) -> str:
        """Generate a hash for the text."""
        return hashlib.md5(text.encode()).hexdigest()

    def find_duplicates(
        self,
        texts: List[str],
        similarity_threshold: float = 0.8,
    ) -> List[Tuple[int, int, float]]:
        """
        Find duplicate or near-duplicate texts.

        Returns:
            List of (index1, index2, similarity) tuples
        """
        duplicates = []

        for i in range(len(texts)):
            for j in range(i + 1, len(texts)):
                similarity = self.calculate_similarity(texts[i], texts[j])
                if similarity >= similarity_threshold:
                    duplicates.append((i, j, similarity))

        return duplicates

    def calculate_similarity(self, text1: str, text2: str) -> float:
        """Calculate text similarity using Jaccard index."""
        tokens1 = set(self.tokenize(text1))
        tokens2 = set(self.tokenize(text2))

        if not tokens1 or not tokens2:
            return 0.0

        intersection = tokens1 & tokens2
        union = tokens1 | tokens2

        return len(intersection) / len(union) if union else 0.0