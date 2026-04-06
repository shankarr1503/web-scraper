"""
Knowledge Graph - Stores structured knowledge for expert-level responses.
Builds a graph of concepts, entities, and their relationships.
"""

from typing import Dict, List, Any, Optional, Set, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from collections import defaultdict
import json
import hashlib
import re


@dataclass
class Concept:
    """Represents a concept/node in the knowledge graph."""
    id: str
    name: str
    category: str  # entity, theory, person, event, term, etc.
    definition: Optional[str] = None
    properties: Dict[str, Any] = field(default_factory=dict)
    sources: List[str] = field(default_factory=list)
    confidence: float = 1.0
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "name": self.name,
            "category": self.category,
            "definition": self.definition,
            "properties": self.properties,
            "sources": self.sources,
            "confidence": self.confidence,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }


@dataclass
class Relationship:
    """Represents a relationship between concepts."""
    source_id: str
    target_id: str
    relationship_type: str  # is_a, part_of, relates_to, causes, etc.
    strength: float = 1.0
    evidence: List[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)


@dataclass
class Source:
    """Represents a source of information."""
    url: str
    title: str
    content: str
    extracted_at: datetime = field(default_factory=datetime.now)
    credibility_score: float = 0.5
    source_type: str = "web"  # web, academic, book, etc.

    def to_dict(self) -> Dict:
        return {
            "url": self.url,
            "title": self.title,
            "extracted_at": self.extracted_at.isoformat(),
            "credibility_score": self.credibility_score,
            "source_type": self.source_type,
        }


class KnowledgeGraph:
    """
    Knowledge Graph for storing and querying structured knowledge.
    Enables PhD-level expertise retrieval.
    """

    def __init__(self, storage_path: str = "data/knowledge_graph"):
        self.storage_path = storage_path
        self.concepts: Dict[str, Concept] = {}
        self.relationships: List[Relationship] = []
        self.sources: Dict[str, Source] = {}
        self.concept_index: Dict[str, Set[str]] = defaultdict(set)  # word -> concept_ids
        self.category_index: Dict[str, Set[str]] = defaultdict(set)
        self._load_from_disk()

    def _generate_concept_id(self, name: str) -> str:
        """Generate unique ID for a concept."""
        return hashlib.md5(name.lower().encode()).hexdigest()[:12]

    def _tokenize(self, text: str) -> Set[str]:
        """Extract keywords from text."""
        words = re.findall(r'\b[a-z]{3,}\b', text.lower())
        return {w for w in words if w not in {'the', 'and', 'for', 'are', 'but', 'not', 'you', 'all', 'can', 'had', 'her', 'was', 'one', 'our', 'out', 'day', 'get', 'has', 'him', 'his', 'how', 'its', 'may', 'now', 'old', 'see', 'than', 'that', 'this', 'with'}}

    def add_concept(
        self,
        name: str,
        category: str,
        definition: Optional[str] = None,
        properties: Optional[Dict] = None,
        sources: Optional[List[str]] = None,
        confidence: float = 1.0,
    ) -> Concept:
        """Add or update a concept in the knowledge graph."""
        concept_id = self._generate_concept_id(name)

        if concept_id in self.concepts:
            # Update existing concept
            concept = self.concepts[concept_id]
            if definition and not concept.definition:
                concept.definition = definition
            if properties:
                concept.properties.update(properties)
            if sources:
                concept.sources.extend([s for s in sources if s not in concept.sources])
            concept.updated_at = datetime.now()
            return concept

        # Create new concept
        concept = Concept(
            id=concept_id,
            name=name,
            category=category,
            definition=definition,
            properties=properties or {},
            sources=sources or [],
            confidence=confidence,
        )
        self.concepts[concept_id] = concept
        self.category_index[category].add(concept_id)

        # Index for search
        for token in self._tokenize(name):
            self.concept_index[token].add(concept_id)
        if definition:
            for token in self._tokenize(definition):
                self.concept_index[token].add(concept_id)

        return concept

    def add_relationship(
        self,
        source: str,
        target: str,
        relationship_type: str,
        evidence: Optional[List[str]] = None,
        strength: float = 1.0,
    ) -> Relationship:
        """Add a relationship between two concepts."""
        source_id = self._generate_concept_id(source)
        target_id = self._generate_concept_id(target)

        # Ensure concepts exist
        self.add_concept(source, "unknown")
        self.add_concept(target, "unknown")

        relationship = Relationship(
            source_id=source_id,
            target_id=target_id,
            relationship_type=relationship_type,
            evidence=evidence or [],
            strength=strength,
        )
        self.relationships.append(relationship)
        return relationship

    def add_source(self, url: str, title: str, content: str, source_type: str = "web") -> Source:
        """Add a source to the knowledge graph."""
        source = Source(
            url=url,
            title=title,
            content=content[:10000],  # Limit content stored
            source_type=source_type,
        )
        source_hash = hashlib.md5(url.encode()).hexdigest()[:12]
        self.sources[source_hash] = source
        return source

    def query(self, query: str, max_results: int = 10) -> List[Dict]:
        """Query the knowledge graph for relevant concepts."""
        query_tokens = self._tokenize(query)
        scores = defaultdict(float)

        # Score by token match
        for token in query_tokens:
            matching_concepts = self.concept_index.get(token, set())
            for concept_id in matching_concepts:
                scores[concept_id] += 1.0

        # Sort by score
        sorted_concepts = sorted(scores.items(), key=lambda x: x[1], reverse=True)

        results = []
        for concept_id, score in sorted_concepts[:max_results]:
            concept = self.concepts[concept_id]
            results.append({
                "concept": concept.to_dict(),
                "score": score,
                "relevance": score / max(len(query_tokens), 1),
            })

        return results

    def get_concept_details(self, name: str) -> Optional[Dict]:
        """Get detailed information about a concept."""
        concept_id = self._generate_concept_id(name)
        if concept_id not in self.concepts:
            return None

        concept = self.concepts[concept_id]

        # Get related concepts
        related = []
        for rel in self.relationships:
            if rel.source_id == concept_id:
                target = self.concepts.get(rel.target_id)
                if target:
                    related.append({
                        "concept": target.name,
                        "relationship": rel.relationship_type,
                        "strength": rel.strength,
                    })
            elif rel.target_id == concept_id:
                source = self.concepts.get(rel.source_id)
                if source:
                    related.append({
                        "concept": source.name,
                        "relationship": f"inverse_{rel.relationship_type}",
                        "strength": rel.strength,
                    })

        return {
            **concept.to_dict(),
            "related_concepts": related,
        }

    def get_expertise_area(self, topic: str) -> Dict[str, Any]:
        """Get comprehensive expertise on a topic."""
        # Find all concepts related to the topic
        query_results = self.query(topic, max_results=50)

        concepts_by_category = defaultdict(list)
        all_relationships = []

        for result in query_results:
            concept = result["concept"]
            concepts_by_category[concept["category"]].append(concept)

            # Get relationships
            for rel in self.relationships:
                if rel.source_id == concept["id"] or rel.target_id == concept["id"]:
                    all_relationships.append(rel.relationship_type)

        return {
            "topic": topic,
            "concepts_found": len(query_results),
            "categories": dict(concepts_by_category),
            "relationship_types": list(set(all_relationships)),
            "depth_score": self._calculate_depth_score(query_results),
        }

    def _calculate_depth_score(self, results: List[Dict]) -> float:
        """Calculate how deep the expertise is on a topic."""
        if not results:
            return 0.0

        # Higher score for more concepts, higher confidence, more sources
        total_confidence = sum(r["concept"].get("confidence", 0) for r in results)
        total_sources = sum(len(r["concept"].get("sources", [])) for r in results)

        return min(1.0, (total_confidence + total_sources / 10) / len(results))

    def _load_from_disk(self):
        """Load knowledge graph from disk."""
        import os
        graph_file = f"{self.storage_path}/graph.json"
        if os.path.exists(graph_file):
            try:
                with open(graph_file, 'r') as f:
                    data = json.load(f)
                    # Load concepts
                    for c in data.get("concepts", []):
                        concept = Concept(
                            id=c["id"],
                            name=c["name"],
                            category=c.get("category", "unknown"),
                            definition=c.get("definition"),
                            properties=c.get("properties", {}),
                            sources=c.get("sources", []),
                            confidence=c.get("confidence", 1.0),
                        )
                        self.concepts[concept.id] = concept
                        self.category_index[concept.category].add(concept.id)
            except Exception as e:
                print(f"Error loading knowledge graph: {e}")

    def save_to_disk(self):
        """Save knowledge graph to disk."""
        import os
        os.makedirs(self.storage_path, exist_ok=True)

        data = {
            "concepts": [c.to_dict() for c in self.concepts.values()],
            "relationships": [
                {
                    "source": r.source_id,
                    "target": r.target_id,
                    "type": r.relationship_type,
                    "strength": r.strength,
                }
                for r in self.relationships
            ],
            "sources": [s.to_dict() for s in self.sources.values()],
        }

        with open(f"{self.storage_path}/graph.json", 'w') as f:
            json.dump(data, f, indent=2)

    def build_from_text(self, text: str, source_url: str, source_title: str):
        """Extract and add knowledge from text."""
        # Add source
        source = self.add_source(source_url, source_title, text)

        # Extract concepts using NLP (simplified extraction)
        sentences = re.split(r'[.!?]+', text)
        for sentence in sentences:
            sentence = sentence.strip()
            if len(sentence) < 20:
                continue

            # Extract potential key terms (capitalized phrases)
            capitalized = re.findall(r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b', sentence)

            for term in capitalized[:3]:  # Limit per sentence
                self.add_concept(
                    name=term,
                    category=self._categorize_term(term, sentence),
                    definition=sentence[:200],
                    sources=[source_url],
                    confidence=0.7,
                )

        # Extract relationships (simplified)
        relationship_patterns = [
            (r'(\w+)\s+is\s+a\s+(\w+)', 'is_a'),
            (r'(\w+)\s+is\s+part\s+of\s+(\w+)', 'part_of'),
            (r'(\w+)\s+relates\s+to\s+(\w+)', 'relates_to'),
            (r'(\w+)\s+causes\s+(\w+)', 'causes'),
            (r'(\w+)\s+affects\s+(\w+)', 'affects'),
        ]

        for pattern, rel_type in relationship_patterns:
            matches = re.findall(pattern, sentence, re.IGNORECASE)
            for match in matches:
                if len(match) == 2:
                    self.add_relationship(match[0], match[1], rel_type, [source_url])

    def _categorize_term(self, term: str, context: str) -> str:
        """Categorize a term based on context."""
        context_lower = context.lower()

        if any(word in context_lower for word in ['professor', 'dr.', 'phd', 'researcher']):
            return "person"
        elif any(word in context_lower for word in ['theory', 'model', 'framework', 'hypothesis']):
            return "theory"
        elif any(word in context_lower for word in ['discovered', 'invented', 'created', 'developed']):
            return "event"
        elif any(word in context_lower for word in ['study', 'research', 'analysis', 'investigation']):
            return "research"
        else:
            return "term"

    def get_statistics(self) -> Dict:
        """Get knowledge graph statistics."""
        return {
            "total_concepts": len(self.concepts),
            "total_relationships": len(self.relationships),
            "total_sources": len(self.sources),
            "categories": {cat: len(concepts) for cat, concepts in self.category_index.items()},
        }