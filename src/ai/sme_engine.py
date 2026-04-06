"""
SME Engine - Main entry point for the PhD-Level Subject Matter Expert.
Brings together all AI components into a unified interface.
"""

from typing import Dict, List, Any, Optional, Union
from dataclasses import dataclass, field
from datetime import datetime
import hashlib
import asyncio

# Import all components
from .knowledge_graph import KnowledgeGraph
from .expert_engine import ExpertEngine, ExpertiseLevel, ResearchContext
from .research_synthesizer import ResearchSynthesizer
from .citation_manager import CitationManager, CitationStyle
from .qna_system import QnASystem, ConversationalContext


@dataclass
class SMEQuery:
    """A query to the SME engine."""
    topic: str
    question: Optional[str] = None
    depth: str = "doctoral"  # undergraduate, graduate, doctoral, post_doctoral
    include_controversies: bool = True
    include_applications: bool = True
    include_history: bool = True
    scraped_data: Optional[List[Dict]] = None


@dataclass
class SMEResponse:
    """Response from the SME engine."""
    topic: str
    response_type: str  # research, answer, synthesis
    content: str
    key_concepts: List[str] = field(default_factory=list)
    sources: List[Dict] = field(default_factory=list)
    citations: str = ""
    confidence: float = 0.0
    follow_up_questions: List[str] = field(default_factory=list)
    related_topics: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    generated_at: datetime = field(default_factory=datetime.now)


class SMEEngine:
    """
    PhD-Level Subject Matter Expert Engine.

    This is the main interface for the AI-powered research and Q&A system.
    It combines web scraping, knowledge management, expert-level responses,
    and interactive Q&A into a unified expert system.
    """

    def __init__(self, config: Optional[Dict] = None):
        self.config = config or {}

        # Initialize components
        self.knowledge_graph = KnowledgeGraph(
            storage_path=self.config.get("storage_path", "data/knowledge_graph")
        )
        self.expert_engine = ExpertEngine(knowledge_graph=self.knowledge_graph)
        self.synthesizer = ResearchSynthesizer(knowledge_graph=self.knowledge_graph)
        self.citation_manager = CitationManager()
        self.qna_system = QnASystem(
            knowledge_graph=self.knowledge_graph,
            expert_engine=self.expert_engine,
        )
        self.conversation_context = ConversationalContext()

        # Statistics
        self.stats = {
            "queries_processed": 0,
            "topics_researched": 0,
            "sources_cited": 0,
        }

    def research(
        self,
        topic: str,
        scraped_data: Optional[List[Dict]] = None,
        synthesis_type: str = "comprehensive",
    ) -> SMEResponse:
        """
        Conduct comprehensive research on a topic.

        Args:
            topic: The research topic
            scraped_data: Optional pre-scraped data
            synthesis_type: Type of synthesis (comprehensive, brief, academic)

        Returns:
            SMEResponse with synthesized research
        """
        self.stats["queries_processed"] += 1
        self.stats["topics_researched"] += 1

        # Build knowledge graph from data
        if scraped_data:
            for source in scraped_data:
                self.knowledge_graph.build_from_text(
                    text=source.get("content", ""),
                    source_url=source.get("url", ""),
                    source_title=source.get("title", ""),
                )
            self.stats["sources_cited"] += len(scraped_data)

        # Synthesize research
        research = self.synthesizer.synthesize(
            topic=topic,
            scraped_data=scraped_data or [],
            synthesis_type=synthesis_type,
        )

        # Get expert-level analysis
        context = ResearchContext(
            topic=topic,
            required_depth=ExpertiseLevel.DOCTORAL,
            include_controversies=True,
            include_applications=True,
            include_history=True,
        )
        expert_response = self.expert_engine.generate_response(
            question=topic,
            context=context,
            scraped_data=scraped_data,
        )

        # Generate citations
        citations = self.citation_manager.generate_from_scraped(
            scraped_data or [],
            style=CitationStyle.APA,
        )

        # Update conversation context
        self.conversation_context.set_topic(topic)

        return SMEResponse(
            topic=topic,
            response_type="research",
            content=self.synthesizer.to_markdown(research),
            key_concepts=expert_response.key_concepts,
            sources=[s["source_info"] for s in scraped_data] if scraped_data else [],
            citations=citations,
            confidence=expert_response.confidence_score,
            follow_up_questions=expert_response.further_reading[:3],
            related_topics=expert_response.related_topics,
            metadata={
                "synthesis_type": synthesis_type,
                "sources_analyzed": len(scraped_data) if scraped_data else 0,
                "sections": len(research.sections),
                "key_findings": len(research.key_findings),
            },
        )

    def answer(
        self,
        question: str,
        topic: Optional[str] = None,
        scraped_data: Optional[List[Dict]] = None,
    ) -> SMEResponse:
        """
        Answer a specific question.

        Args:
            question: The question to answer
            topic: Optional topic context
            scraped_data: Optional supporting data

        Returns:
            SMEResponse with the answer
        """
        self.stats["queries_processed"] += 1

        # Determine topic if not provided
        if not topic:
            topic = self.conversation_context.topic or question

        # Set conversation context
        self.conversation_context.set_topic(topic)

        # Generate expert answer
        context = ResearchContext(
            topic=topic,
            required_depth=ExpertiseLevel.DOCTORAL,
        )

        expert_response = self.expert_engine.generate_response(
            question=question,
            context=context,
            scraped_data=scraped_data,
        )

        # Generate Q&A follow-up
        qa_response = self.qna_system.answer(
            question=question,
            context_topic=topic,
            scraped_data=scraped_data,
        )

        # Combine responses
        content = expert_response.answer
        if qa_response.follow_up_suggestions:
            content += "\n\n**Suggested Follow-up Questions:**\n"
            for suggestion in qa_response.follow_up_suggestions:
                content += f"- {suggestion}\n"

        # Add to conversation history
        self.conversation_context.add_turn(question, content)

        return SMEResponse(
            topic=topic,
            response_type="answer",
            content=content,
            key_concepts=expert_response.key_concepts,
            sources=qa_response.sources,
            confidence=qa_response.confidence,
            follow_up_questions=qa_response.follow_up_suggestions,
            related_topics=expert_response.related_topics,
            metadata={
                "question_type": self.qna_system._classify_question(question),
                "conversation_turns": len(self.conversation_context.history),
            },
        )

    def ask(
        self,
        question: str,
        follow_up: bool = True,
    ) -> SMEResponse:
        """
        Ask a question in the current conversation context.

        Args:
            question: The question
            follow_up: Whether to use conversation context

        Returns:
            SMEResponse
        """
        if follow_up and self.conversation_context.topic:
            topic = self.conversation_context.topic
            scraped_data = None  # Would need to retrieve from context
        else:
            # Extract topic from question
            topic = self._extract_topic_from_question(question)
            scraped_data = None

        return self.answer(question=question, topic=topic, scraped_data=scraped_data)

    def academic_paper(
        self,
        topic: str,
        scraped_data: Optional[List[Dict]] = None,
    ) -> str:
        """
        Generate an academic paper on the topic.

        Args:
            topic: Paper topic
            scraped_data: Research sources

        Returns:
            Academic paper in markdown format
        """
        research = self.synthesizer.synthesize(
            topic=topic,
            scraped_data=scraped_data or [],
            synthesis_type="academic",
        )

        return self.synthesizer.to_academic_paper(research)

    def get_expertise_profile(self, topic: str) -> Dict[str, Any]:
        """Get the expertise profile for a topic."""
        return self.knowledge_graph.get_expertise_area(topic)

    def get_statistics(self) -> Dict[str, Any]:
        """Get engine statistics."""
        return {
            **self.stats,
            "knowledge_graph": self.knowledge_graph.get_statistics(),
            "conversation_turns": len(self.conversation_context.history),
            "cache_size": len(self.qna_system.answer_cache),
        }

    def _extract_topic_from_question(self, question: str) -> str:
        """Extract the main topic from a question."""
        # Remove question words
        question = question.lower()
        for word in ["what", "how", "why", "when", "where", "who", "is", "are", "do", "does", "can", "explain"]:
            question = question.replace(word, "")

        # Clean up
        question = question.replace("?", "").replace("'", "").strip()

        # Take first significant phrase
        words = question.split()
        if len(words) > 6:
            return " ".join(words[:6])

        return question or "General Topic"

    def reset_conversation(self):
        """Reset conversation context."""
        self.conversation_context.clear()

    def export_knowledge(self, filepath: str = "data/exported_knowledge.json"):
        """Export the knowledge graph to a file."""
        self.knowledge_graph.save_to_disk()


def create_sme_engine(config: Optional[Dict] = None) -> SMEEngine:
    """
    Factory function to create a configured SME engine.

    Args:
        config: Optional configuration dictionary

    Returns:
        Configured SMEEngine instance
    """
    return SMEEngine(config=config)


# Convenience functions for quick use
def quick_research(topic: str, max_sources: int = 10) -> SMEResponse:
    """Quick research function - requires external scraper."""
    engine = create_sme_engine()
    return engine.research(topic=topic, scraped_data=[])


def quick_answer(question: str) -> SMEResponse:
    """Quick answer function - requires external scraper."""
    engine = create_sme_engine()
    return engine.answer(question=question, topic=None, scraped_data=None)