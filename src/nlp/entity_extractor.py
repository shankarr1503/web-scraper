"""Entity extraction from text."""

from typing import List, Dict, Any, Set, Tuple, Optional
from dataclasses import dataclass, field
from collections import defaultdict
import re


@dataclass
class Entity:
    """A named entity."""
    text: str
    entity_type: str  # PERSON, ORGANIZATION, LOCATION, etc.
    confidence: float = 1.0
    context: str = ""
    occurrences: int = 1


class EntityExtractor:
    """
    Extract named entities from text.
    Simple rule-based implementation.
    """

    # Entity patterns
    PERSON_PATTERNS = [
        r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)\b',  # First Last or First Middle Last
    ]

    ORGANIZATION_PATTERNS = [
        r'\b(Inc|Corp|LLC|Ltd|Co\.|Company|Corporation|Group|Associates|Partners)\b',
    ]

    LOCATION_PATTERNS = [
        r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\s+(?:Street|St|Avenue|Ave|Road|Rd|Boulevard|Blvd|Drive|Dr|Lane|Ln|Court|Ct|Way|Place|Pl))\b',
    ]

    DATE_PATTERNS = [
        r'\b(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})\b',
        r'\b(\d{4}[/-]\d{1,2}[/-]\d{1,2})\b',
        r'\b((?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},?\s+\d{4})\b',
        r'\b(\d{1,2}\s+(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{4})\b',
    ]

    EMAIL_PATTERN = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    URL_PATTERN = r'https?://(?:[-\w.]|(?:%[\da-fA-F]{2}))+'
    PHONE_PATTERN = r'\b(?:\+?1[-.]?)?\(?[0-9]{3}\)?[-. ]?[0-9]{3}[-. ]?[0-9]{4}\b'

    MONEY_PATTERNS = [
        r'\$[\d,]+(?:\.\d{2})?',
        r'[\d,]+(?:\.\d{2})?\s*(?:USD|EUR|GBP|JPY|CNY)',
    ]

    PERCENTAGE_PATTERN = r'\d+(?:\.\d+)?%'

    def __init__(self):
        self.entity_types = [
            'PERSON', 'ORGANIZATION', 'LOCATION', 'DATE', 'TIME',
            'EMAIL', 'URL', 'PHONE', 'MONEY', 'PERCENTAGE', 'TECHNOLOGY'
        ]

    def extract(self, text: str, min_confidence: float = 0.5) -> List[Entity]:
        """
        Extract all entities from text.

        Args:
            text: Input text
            min_confidence: Minimum confidence threshold

        Returns:
            List of Entity objects
        """
        entities = []

        # Extract each type
        entities.extend(self._extract_persons(text))
        entities.extend(self._extract_dates(text))
        entities.extend(self._extract_emails(text))
        entities.extend(self._extract_urls(text))
        entities.extend(self._extract_phones(text))
        entities.extend(self._extract_money(text))
        entities.extend(self._extract_percentages(text))
        entities.extend(self._extract_locations(text))
        entities.extend(self._extract_technologies(text))

        # Filter by confidence
        entities = [e for e in entities if e.confidence >= min_confidence]

        # Merge duplicates
        entities = self._merge_entities(entities)

        return entities

    def _extract_persons(self, text: str) -> List[Entity]:
        """Extract person names."""
        entities = []
        seen = set()

        # Pattern for names with titles or common patterns
        patterns = [
            r'\b(Dr\.|Professor|Mr\.|Mrs\.|Ms\.)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)\b',
            r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)\s+(?:said|stated|announced|reported|noted|explained|believed|argued)\b',
        ]

        for pattern in patterns:
            matches = re.finditer(pattern, text)
            for match in matches:
                name = match.group(1) if match.lastindex == 1 else match.group(2)
                if name not in seen:
                    seen.add(name)
                    entities.append(Entity(
                        text=name,
                        entity_type='PERSON',
                        confidence=0.8,
                        context=match.group(0)[:50],
                    ))

        return entities

    def _extract_dates(self, text: str) -> List[Entity]:
        """Extract date entities."""
        entities = []
        seen = set()

        for pattern in self.DATE_PATTERNS:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                date_str = match.group(1)
                if date_str not in seen:
                    seen.add(date_str)
                    entities.append(Entity(
                        text=date_str,
                        entity_type='DATE',
                        confidence=0.9,
                        context=match.group(0)[:50],
                    ))

        return entities

    def _extract_emails(self, text: str) -> List[Entity]:
        """Extract email addresses."""
        entities = []
        seen = set()

        matches = re.finditer(self.EMAIL_PATTERN, text)
        for match in matches:
            email = match.group(0)
            if email not in seen:
                seen.add(email)
                entities.append(Entity(
                    text=email,
                    entity_type='EMAIL',
                    confidence=0.95,
                    context=match.group(0),
                ))

        return entities

    def _extract_urls(self, text: str) -> List[Entity]:
        """Extract URLs."""
        entities = []
        seen = set()

        matches = re.finditer(self.URL_PATTERN, text)
        for match in matches:
            url = match.group(0)
            if url not in seen:
                seen.add(url)
                entities.append(Entity(
                    text=url,
                    entity_type='URL',
                    confidence=0.95,
                    context=match.group(0)[:50],
                ))

        return entities

    def _extract_phones(self, text: str) -> List[Entity]:
        """Extract phone numbers."""
        entities = []
        seen = set()

        matches = re.finditer(self.PHONE_PATTERN, text)
        for match in matches:
            phone = match.group(0)
            if phone not in seen:
                seen.add(phone)
                entities.append(Entity(
                    text=phone,
                    entity_type='PHONE',
                    confidence=0.9,
                    context=match.group(0),
                ))

        return entities

    def _extract_money(self, text: str) -> List[Entity]:
        """Extract money amounts."""
        entities = []
        seen = set()

        for pattern in self.MONEY_PATTERNS:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                money = match.group(0)
                if money not in seen:
                    seen.add(money)
                    entities.append(Entity(
                        text=money,
                        entity_type='MONEY',
                        confidence=0.9,
                        context=match.group(0),
                    ))

        return entities

    def _extract_percentages(self, text: str) -> List[Entity]:
        """Extract percentages."""
        entities = []
        seen = set()

        matches = re.finditer(self.PERCENTAGE_PATTERN, text)
        for match in matches:
            pct = match.group(0)
            if pct not in seen:
                seen.add(pct)
                entities.append(Entity(
                    text=pct,
                    entity_type='PERCENTAGE',
                    confidence=0.95,
                    context=match.group(0),
                ))

        return entities

    def _extract_locations(self, text: str) -> List[Entity]:
        """Extract location names."""
        entities = []
        seen = set()

        # Known country/city patterns
        patterns = [
            r'\b(New York|Los Angeles|Chicago|Houston|Phoenix|Philadelphia|San Antonio|San Diego|Dallas|San Jose)\b',
            r'\b(United States|United Kingdom|Canada|Australia|Germany|France|Japan|China|India|Brazil)\b',
            r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\s+(?:City|Town|Village|County|State|Country|Nation))\b',
        ]

        for pattern in patterns:
            matches = re.finditer(pattern, text)
            for match in matches:
                loc = match.group(0)
                if loc not in seen:
                    seen.add(loc)
                    entities.append(Entity(
                        text=loc,
                        entity_type='LOCATION',
                        confidence=0.8,
                        context=match.group(0)[:50],
                    ))

        return entities

    def _extract_technologies(self, text: str) -> List[Entity]:
        """Extract technology terms."""
        entities = []
        seen = set()

        tech_terms = [
            'Python', 'JavaScript', 'Java', 'C++', 'C#', 'Ruby', 'Go', 'Rust',
            'React', 'Angular', 'Vue', 'Node.js', 'Django', 'Flask', 'Spring',
            'TensorFlow', 'PyTorch', 'Keras', 'Scikit-learn', 'Pandas', 'NumPy',
            'AWS', 'Azure', 'GCP', 'Docker', 'Kubernetes', 'Jenkins', 'Git',
            'MongoDB', 'PostgreSQL', 'MySQL', 'Redis', 'Elasticsearch',
            'GPT', 'BERT', 'Transformer', 'Neural Network', 'Machine Learning',
            'Deep Learning', 'AI', 'Artificial Intelligence', 'Blockchain',
        ]

        for term in tech_terms:
            if term in text and term not in seen:
                seen.add(term)
                entities.append(Entity(
                    text=term,
                    entity_type='TECHNOLOGY',
                    confidence=0.9,
                    context=f"Technology mention",
                ))

        return entities

    def _merge_entities(self, entities: List[Entity]) -> List[Entity]:
        """Merge duplicate entities."""
        entity_map: Dict[Tuple[str, str], Entity] = {}

        for entity in entities:
            key = (entity.text.lower(), entity.entity_type)
            if key in entity_map:
                # Update existing
                existing = entity_map[key]
                existing.occurrences += 1
                existing.confidence = min(1.0, existing.confidence + 0.05)
            else:
                entity_map[key] = entity

        return list(entity_map.values())

    def group_by_type(self, entities: List[Entity]) -> Dict[str, List[Entity]]:
        """Group entities by type."""
        grouped = defaultdict(list)
        for entity in entities:
            grouped[entity.entity_type].append(entity)
        return dict(grouped)

    def to_dict(self, entities: List[Entity]) -> List[Dict]:
        """Convert entities to dictionaries."""
        return [
            {
                "text": e.text,
                "type": e.entity_type,
                "confidence": e.confidence,
                "context": e.context,
                "occurrences": e.occurrences,
            }
            for e in entities
        ]

    def get_entity_summary(self, entities: List[Entity]) -> Dict[str, Any]:
        """Get a summary of extracted entities."""
        grouped = self.group_by_type(entities)

        return {
            "total_entities": len(entities),
            "unique_entities": len(set(e.text for e in entities)),
            "by_type": {
                entity_type: len(entity_list)
                for entity_type, entity_list in grouped.items()
            },
            "top_entities": {
                entity_type: sorted(
                    entity_list,
                    key=lambda x: (x.occurrences, x.confidence),
                    reverse=True,
                )[:5]
                for entity_type, entity_list in grouped.items()
            },
        }