"""Sentiment analysis for text."""

from typing import Dict, List, Any, Tuple, Optional
from dataclasses import dataclass
from collections import Counter
import re


@dataclass
class SentimentResult:
    """Sentiment analysis result."""
    label: str  # positive, negative, neutral, mixed
    score: float  # -1 to 1
    confidence: float  # 0 to 1
    positive_words: List[str] = None
    negative_words: List[str] = None
    emotions: Dict[str, float] = None


class SentimentAnalyzer:
    """
    Sentiment analysis using lexicon-based approach.
    """

    # Positive words
    POSITIVE_WORDS = {
        'good', 'great', 'excellent', 'amazing', 'wonderful', 'fantastic', 'awesome',
        'perfect', 'beautiful', 'best', 'better', 'nice', 'lovely', 'brilliant',
        'outstanding', 'superb', 'positive', 'happy', 'joy', 'pleased', 'satisfied',
        'impressive', 'remarkable', 'exceptional', 'extraordinary', 'magnificent',
        'terrific', 'fabulous', 'marvelous', 'incredible', 'phenomenal', 'delightful',
        'grateful', 'thankful', 'blessed', 'fortunate', 'lucky', 'successful',
        'achievement', 'accomplish', 'progress', 'improve', 'improvement', 'benefit',
        'valuable', 'useful', 'helpful', 'effective', 'efficient', 'powerful',
        'strong', 'confident', 'optimistic', 'hopeful', 'peaceful', 'calm',
        'love', 'like', 'enjoy', 'appreciate', 'approve', 'support', 'encourage',
    }

    # Negative words
    NEGATIVE_WORDS = {
        'bad', 'terrible', 'horrible', 'awful', 'poor', 'worst', 'worse', 'hate',
        'disgusting', 'dreadful', 'appalling', 'atrocious', 'dismal', 'pathetic',
        'disappointing', 'disappointed', 'frustrating', 'frustrated', 'annoying',
        'annoyed', 'angry', 'upset', 'sad', 'unhappy', 'miserable', 'depressed',
        'anxious', 'worried', 'fear', 'afraid', 'scared', 'terrified', 'horrified',
        'shocked', 'disgusted', 'embarrassed', 'ashamed', 'guilty', 'regret',
        'failure', 'fail', 'failed', 'mistake', 'wrong', 'error', 'problem',
        'issue', 'trouble', 'difficult', 'hard', 'impossible', 'useless',
        'worthless', 'pointless', 'meaningless', 'hopeless', 'desperate',
        'crisis', 'disaster', 'catastrophe', 'tragedy', 'tragic', 'devastating',
        'broken', 'damage', 'damaged', 'destroy', 'destroyed', 'ruin', 'ruined',
    }

    # Negation words
    NEGATION_WORDS = {
        'not', 'no', 'never', 'neither', 'nobody', 'nothing', 'nowhere',
        "n't", 'cannot', "can't", "won't", "wouldn't", "shouldn't", "couldn't",
        "didn't", "doesn't", "don't", "haven't", "hasn't", "hadn't",
    }

    # Intensifiers
    INTENSIFIERS = {
        'very': 1.5, 'really': 1.5, 'extremely': 2.0, 'incredibly': 2.0,
        'absolutely': 2.0, 'totally': 1.5, 'completely': 1.5, 'highly': 1.5,
        'particularly': 1.3, 'especially': 1.3, 'quite': 1.2, 'rather': 1.2,
        'somewhat': 0.8, 'slightly': 0.6, 'barely': 0.5, 'hardly': 0.5,
    }

    # Emotion words
    EMOTION_WORDS = {
        'joy': ['happy', 'joy', 'delighted', 'pleased', 'cheerful', 'elated'],
        'sadness': ['sad', 'unhappy', 'depressed', 'miserable', 'sorrow', 'grief'],
        'anger': ['angry', 'furious', 'outraged', 'enraged', 'annoyed', 'irritated'],
        'fear': ['afraid', 'scared', 'terrified', 'frightened', 'anxious', 'worried'],
        'surprise': ['surprised', 'amazed', 'astonished', 'shocked', 'stunned'],
        'anticipation': ['expect', 'hope', 'wait', 'look forward', 'eager'],
        'trust': ['trust', 'believe', 'faith', 'confidence', 'rely', 'depend'],
        'disgust': ['disgusted', 'revolted', 'sickened', 'repulsed', 'appalled'],
    }

    def __init__(self):
        pass

    def analyze(self, text: str) -> SentimentResult:
        """
        Analyze sentiment of text.

        Args:
            text: Input text

        Returns:
            SentimentResult
        """
        # Tokenize
        words = re.findall(r"\b[a-zA-Z']+\b", text.lower())

        if not words:
            return SentimentResult(
                label='neutral',
                score=0.0,
                confidence=0.0,
            )

        positive_words = []
        negative_words = []
        sentiment_scores = []

        # Track negation
        negated = False
        intensifier = 1.0

        for i, word in enumerate(words):
            # Check for negation
            if word in self.NEGATION_WORDS or "n't" in word:
                negated = True
                continue

            # Check for intensifier
            if word in self.INTENSIFIERS:
                intensifier = self.INTENSIFIERS[word]
                continue

            # Score word
            score = 0
            if word in self.POSITIVE_WORDS:
                score = 1
                positive_words.append(word)
            elif word in self.NEGATIVE_WORDS:
                score = -1
                negative_words.append(word)

            # Apply modifiers
            if score != 0:
                if negated:
                    score = -score * 0.7  # Negation reverses but weakens
                score *= intensifier

                sentiment_scores.append(score)

                # Reset modifiers
                negated = False
                intensifier = 1.0

        # Calculate overall sentiment
        if sentiment_scores:
            avg_score = sum(sentiment_scores) / len(sentiment_scores)
            # Normalize to -1 to 1 range
            avg_score = max(-1, min(1, avg_score / 2))
        else:
            avg_score = 0

        # Determine label
        if avg_score > 0.2:
            label = 'positive'
        elif avg_score < -0.2:
            label = 'negative'
        else:
            label = 'neutral'

        # Check for mixed sentiment
        if positive_words and negative_words:
            if len(positive_words) > len(negative_words) * 1.5:
                label = 'positive'
            elif len(negative_words) > len(positive_words) * 1.5:
                label = 'negative'
            else:
                label = 'mixed'

        # Calculate confidence
        total_sentiment_words = len(positive_words) + len(negative_words)
        if total_sentiment_words == 0:
            confidence = 0.0
        else:
            confidence = min(0.95, total_sentiment_words / 10 + 0.3)

        # Detect emotions
        emotions = self._detect_emotions(text.lower())

        return SentimentResult(
            label=label,
            score=avg_score,
            confidence=confidence,
            positive_words=positive_words[:10],
            negative_words=negative_words[:10],
            emotions=emotions,
        )

    def _detect_emotions(self, text: str) -> Dict[str, float]:
        """Detect emotions in text."""
        words = set(re.findall(r"\b[a-zA-Z']+\b", text))
        emotions = {}

        for emotion, emotion_words in self.EMOTION_WORDS.items():
            count = sum(1 for ew in emotion_words if ew in words)
            if count > 0:
                emotions[emotion] = count / len(emotion_words)

        return emotions

    def analyze_sentences(self, text: str) -> List[Dict[str, Any]]:
        """Analyze sentiment of each sentence."""
        # Split into sentences
        sentences = re.split(r'(?<=[.!?])\s+', text)

        results = []
        for sentence in sentences:
            if sentence.strip():
                result = self.analyze(sentence)
                results.append({
                    'sentence': sentence.strip()[:100],
                    'sentiment': result.label,
                    'score': result.score,
                })

        return results

    def get_summary(self, text: str) -> Dict[str, Any]:
        """Get a comprehensive sentiment summary."""
        result = self.analyze(text)

        return {
            'overall_sentiment': result.label,
            'score': round(result.score, 3),
            'confidence': round(result.confidence, 3),
            'positive_terms': result.positive_words,
            'negative_terms': result.negative_words,
            'emotions_detected': result.emotions,
            'sentence_count': len(re.split(r'[.!?]+', text)),
        }

    def compare_sentiments(
        self,
        text1: str,
        text2: str,
    ) -> Dict[str, Any]:
        """Compare sentiments of two texts."""
        result1 = self.analyze(text1)
        result2 = self.analyze(text2)

        return {
            'text1': {
                'sentiment': result1.label,
                'score': result1.score,
            },
            'text2': {
                'sentiment': result2.label,
                'score': result2.score,
            },
            'difference': abs(result1.score - result2.score),
            'more_positive': 1 if result1.score > result2.score else 2,
        }