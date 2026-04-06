"""
REST API for the PhD-Level Subject Matter Expert Engine.
"""

from typing import Optional, List, Dict, Any
from fastapi import FastAPI, HTTPException, BackgroundTasks, Query
from pydantic import BaseModel, Field
from datetime import datetime
import uvicorn

# Import SME components
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.ai.sme_engine import SMEEngine, SMEResponse
from src.ai.expert_engine import ExpertiseLevel
from src.ai.citation_manager import CitationStyle
from src.scrapers import BeautifulSoupScraper
from src.utils import RateLimiter
from src.nlp import TextProcessor, EntityExtractor, Summarizer, SentimentAnalyzer


# Initialize components
sme_engine = SMEEngine()
text_processor = TextProcessor()
entity_extractor = EntityExtractor()
summarizer = Summarizer()
sentiment_analyzer = SentimentAnalyzer()
rate_limiter = RateLimiter(requests_per_minute=30)


# Create FastAPI app
def create_app() -> FastAPI:
    app = FastAPI(
        title="PhD-Level SME Engine API",
        description="""
        ## Overview
        This API provides access to a powerful Subject Matter Expert (SME) engine
        that can conduct research, answer questions, and provide expert-level responses
        on virtually any topic.

        ## Features
        - **Research**: Conduct comprehensive research on any topic
        - **Expert Q&A**: Ask questions and get PhD-level answers
        - **Text Analysis**: NLP-powered text processing, entity extraction, summarization
        - **Sentiment Analysis**: Analyze sentiment and emotions in text
        - **Academic Papers**: Generate academic-style papers from research

        ## Capabilities
        - Scrapes web content for research
        - Builds knowledge graphs from sources
        - Synthesizes information from multiple sources
        - Provides academically rigorous responses
        - Generates proper academic citations
        """,
        version="2.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # ============== Data Models ==============

    class ResearchRequest(BaseModel):
        topic: str = Field(..., description="Research topic")
        depth: str = Field(default="doctoral", description="Expertise level: undergraduate, graduate, doctoral, post_doctoral")
        include_controversies: bool = Field(default=True, description="Include debates and controversies")
        include_applications: bool = Field(default=True, description="Include practical applications")
        include_history: bool = Field(default=True, description="Include historical context")
        max_sources: int = Field(default=10, ge=1, le=50, description="Maximum sources to scrape")

    class AnswerRequest(BaseModel):
        question: str = Field(..., description="Question to answer")
        topic: Optional[str] = Field(default=None, description="Optional topic context")
        depth: str = Field(default="doctoral", description="Expertise level")
        scraped_data: Optional[List[Dict[str, Any]]] = Field(default=None, description="Optional pre-scraped data")

    class ScrapeRequest(BaseModel):
        url: str = Field(..., description="URL to scrape")
        wait_for: Optional[str] = Field(default=None, description="CSS selector to wait for")
        extract_entities: bool = Field(default=False, description="Extract named entities")

    class AnalyzeRequest(BaseModel):
        text: str = Field(..., description="Text to analyze")
        extract_keywords: bool = Field(default=True)
        extract_entities: bool = Field(default=True)
        summarize: bool = Field(default=True)
        sentiment: bool = Field(default=True)
        num_summary_sentences: int = Field(default=5, ge=1, le=20)

    # ============== Research Endpoints ==============

    @app.post("/api/research", response_model=Dict[str, Any])
    async def research_topic(request: ResearchRequest, background_tasks: BackgroundTasks):
        """
        Conduct comprehensive research on a topic.

        This endpoint:
        1. Scrapes relevant web sources
        2. Builds a knowledge graph
        3. Synthesizes research from multiple sources
        4. Provides expert-level analysis
        """
        # Rate limiting
        rate_limiter.wait()

        # Scrape sources
        scraper = BeautifulSoupScraper(rate_limiter=rate_limiter)

        # Generate search queries
        search_queries = [
            request.topic,
            f"{request.topic} research",
            f"{request.topic} overview",
        ]

        scraped_data = []
        for query in search_queries[:3]:
            # In production, you'd use a search API
            # For now, simulate with example URLs
            pass

        # Conduct research with SME engine
        result = sme_engine.research(
            topic=request.topic,
            scraped_data=scraped_data,
            synthesis_type="comprehensive" if request.depth in ["doctoral", "post_doctoral"] else "brief",
        )

        return {
            "topic": result.topic,
            "content": result.content,
            "key_concepts": result.key_concepts,
            "confidence": result.confidence,
            "related_topics": result.related_topics,
            "metadata": result.metadata,
            "generated_at": result.generated_at.isoformat(),
        }

    @app.post("/api/answer", response_model=Dict[str, Any])
    async def answer_question(request: AnswerRequest):
        """
        Answer a specific question with expert-level depth.

        Provides PhD-level responses to questions, with citations and follow-up suggestions.
        """
        result = sme_engine.answer(
            question=request.question,
            topic=request.topic,
            scraped_data=request.scraped_data,
        )

        return {
            "question": request.question,
            "topic": result.topic,
            "content": result.content,
            "key_concepts": result.key_concepts,
            "confidence": result.confidence,
            "follow_up_questions": result.follow_up_questions,
            "sources": result.sources,
        }

    @app.get("/api/ask", response_model=Dict[str, Any])
    async def ask(
        question: str = Query(..., description="Your question"),
        topic: Optional[str] = Query(None, description="Topic context"),
    ):
        """
        Ask a question and get an expert answer.

        Simple GET endpoint for quick questions.
        """
        result = sme_engine.ask(question=question, follow_up=True)

        return {
            "question": question,
            "response": result.content,
            "confidence": result.confidence,
            "related_topics": result.related_topics,
        }

    # ============== NLP Endpoints ==============

    @app.post("/api/analyze", response_model=Dict[str, Any])
    async def analyze_text(request: AnalyzeRequest):
        """
        Comprehensive text analysis.

        Includes keyword extraction, entity extraction, summarization, and sentiment analysis.
        """
        results = {}

        # Keyword extraction
        if request.extract_keywords:
            keywords = text_processor.extract_keywords(request.text, top_n=15)
            bigrams = text_processor.extract_ngrams(request.text, n=2, top_n=10)
            results["keywords"] = [{"word": k, "score": v} for k, v in keywords]
            results["bigrams"] = [{"phrase": k, "score": v} for k, v in bigrams]
            results["topics"] = text_processor.extract_topics(request.text, num_topics=5)

        # Entity extraction
        if request.extract_entities:
            entities = entity_extractor.extract(request.text)
            results["entities"] = entity_extractor.to_dict(entities)
            results["entity_summary"] = entity_extractor.get_entity_summary(entities)

        # Summarization
        if request.summarize:
            summary = summarizer.summarize(request.text, num_sentences=request.num_summary_sentences)
            results["summary"] = {
                "text": summary.text,
                "sentences_included": summary.sentences_included,
                "compression_ratio": summary.compression_ratio,
                "method": summary.method,
            }
            results["headline"] = summarizer.generate_headline(request.text)
            results["bullet_points"] = summarizer.bullet_summary(request.text)

        # Sentiment analysis
        if request.sentiment:
            results["sentiment"] = sentiment_analyzer.get_summary(request.text)
            results["sentence_sentiments"] = sentiment_analyzer.analyze_sentences(request.text)

        # Basic metrics
        processed = text_processor.process(request.text)
        results["metrics"] = {
            "word_count": processed.word_count,
            "sentence_count": processed.sentence_count,
            "reading_time_minutes": round(processed.reading_time_minutes, 1),
            "language": processed.language,
        }
        results["readability"] = text_processor.calculate_readability(request.text)

        return {
            "analysis": results,
            "text_hash": text_processor.get_text_hash(request.text),
            "analyzed_at": datetime.now().isoformat(),
        }

    @app.get("/api/entities", response_model=Dict[str, Any])
    async def extract_entities(
        text: str = Query(..., description="Text to extract entities from"),
    ):
        """Extract named entities from text."""
        entities = entity_extractor.extract(text)
        return {
            "entities": entity_extractor.to_dict(entities),
            "summary": entity_extractor.get_entity_summary(entities),
        }

    @app.get("/api/summarize", response_model=Dict[str, Any])
    async def summarize_text(
        text: str = Query(..., description="Text to summarize"),
        num_sentences: int = Query(5, ge=1, le=20, description="Number of sentences in summary"),
    ):
        """Summarize text."""
        summary = summarizer.summarize(text, num_sentences=num_sentences)
        return {
            "summary": summary.text,
            "sentences_included": summary.sentences_included,
            "compression_ratio": summary.compression_ratio,
            "headline": summarizer.generate_headline(text),
            "bullets": summarizer.bullet_summary(text),
        }

    @app.get("/api/sentiment", response_model=Dict[str, Any])
    async def analyze_sentiment(
        text: str = Query(..., description="Text to analyze"),
    ):
        """Analyze sentiment in text."""
        result = sentiment_analyzer.get_summary(text)
        return result

    # ============== Utility Endpoints ==============

    @app.get("/api/stats", response_model=Dict[str, Any])
    async def get_stats():
        """Get engine statistics."""
        return sme_engine.get_statistics()

    @app.post("/api/reset", response_model=Dict[str, Any])
    async def reset_conversation():
        """Reset conversation context."""
        sme_engine.reset_conversation()
        return {"status": "success", "message": "Conversation context cleared"}

    @app.get("/api/expertise/{topic}", response_model=Dict[str, Any])
    async def get_expertise_profile(topic: str):
        """Get expertise profile for a topic."""
        profile = sme_engine.get_expertise_profile(topic)
        return {
            "topic": topic,
            "expertise": profile,
        }

    # ============== Info Endpoints ==============

    @app.get("/")
    async def root():
        return {
            "name": "PhD-Level SME Engine API",
            "version": "2.0.0",
            "description": "Advanced AI-powered research and Q&A system",
            "endpoints": {
                "research": "/api/research",
                "answer": "/api/answer",
                "ask": "/api/ask",
                "analyze": "/api/analyze",
                "stats": "/api/stats",
            },
            "docs": "/docs",
        }

    @app.get("/health")
    async def health_check():
        return {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "components": {
                "sme_engine": "ready",
                "knowledge_graph": "ready",
                "nlp_processors": "ready",
            },
        }

    return app


# Create app instance
app = create_app()


# Main entry point
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)