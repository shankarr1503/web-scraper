#!/usr/bin/env python3
"""
Command-Line Interface for the PhD-Level SME Engine.
Provides interactive research and Q&A capabilities.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import argparse
import asyncio
from datetime import datetime
from typing import Optional

# Import components
from src.ai.sme_engine import create_sme_engine, SMEResponse
from src.scrapers import BeautifulSoupScraper
from src.utils import RateLimiter
from src.nlp import TextProcessor, EntityExtractor, Summarizer, SentimentAnalyzer


class SMEInterface:
    """Interactive CLI for the SME Engine."""

    def __init__(self):
        self.engine = create_sme_engine()
        self.scraper = None
        self.rate_limiter = RateLimiter(requests_per_minute=30)
        self.text_processor = TextProcessor()
        self.entity_extractor = EntityExtractor()
        self.summarizer = Summarizer()
        self.sentiment_analyzer = SentimentAnalyzer()

    def banner(self):
        """Display banner."""
        print("=" * 70)
        print("  ╔═══════════════════════════════════════════════════════════════╗")
        print("  ║                                                               ║")
        print("  ║     PhD-LEVEL SUBJECT MATTER EXPERT ENGINE (SME v2.0)          ║")
        print("  ║                                                               ║")
        print("  ║     Your Personal Research Assistant & Expert Q&A            ║")
        print("  ║                                                               ║")
        print("  ╚═══════════════════════════════════════════════════════════════╝")
        print("=" * 70)
        print()

    def print_response(self, response: SMEResponse, format_type: str = "full"):
        """Print response in different formats."""
        if format_type == "simple":
            print("\n" + "=" * 50)
            print(f"TOPIC: {response.topic}")
            print("=" * 50)
            print(response.content[:2000])
            if len(response.content) > 2000:
                print("\n[... continued ...]\n")
        else:
            print("\n" + "=" * 70)
            print(f"📚 RESEARCH: {response.topic}")
            print("=" * 70)
            print(f"\nConfidence: {response.confidence:.1%}")
            print(f"Key Concepts: {', '.join(response.key_concepts[:5])}")
            print(f"\n{'─' * 70}\n")
            print(response.content)
            print(f"\n{'─' * 70}")
            print("\n💡 Follow-up Questions:")
            for q in response.follow_up_questions[:3]:
                print(f"   • {q}")

    def print_stats(self):
        """Print engine statistics."""
        stats = self.engine.get_statistics()
        print("\n" + "=" * 50)
        print("📊 ENGINE STATISTICS")
        print("=" * 50)
        print(f"Queries Processed: {stats['queries_processed']}")
        print(f"Topics Researched: {stats['topics_researched']}")
        print(f"Sources Cited: {stats['sources_cited']}")
        print(f"\nKnowledge Graph:")
        kg = stats.get('knowledge_graph', {})
        print(f"  • Concepts: {kg.get('total_concepts', 0)}")
        print(f"  • Relationships: {kg.get('total_relationships', 0)}")
        print(f"  • Sources: {kg.get('total_sources', 0)}")

    async def research_mode(self, topic: str, sources: int = 10):
        """Research mode - comprehensive topic research."""
        print(f"\n🔬 Conducting research on: {topic}")
        print("   (This may take a moment...)\n")

        # In a full implementation, this would scrape URLs
        scraped_data = []

        # Conduct research
        response = self.engine.research(topic=topic, scraped_data=scraped_data)

        self.print_response(response, format_type="full")

    def answer_mode(self, question: str, topic: Optional[str] = None):
        """Answer mode - ask a specific question."""
        print(f"\n❓ Question: {question}")
        if topic:
            print(f"   Context: {topic}")
        print("   (Generating answer...)\n")

        response = self.engine.answer(
            question=question,
            topic=topic,
            scraped_data=None,
        )

        self.print_response(response, format_type="simple")

    def analyze_mode(self, text: str):
        """Analyze mode - NLP analysis of text."""
        print("\n🔍 Text Analysis")
        print("=" * 50)

        # Process
        processed = self.text_processor.process(text)

        print(f"\n📊 Basic Metrics:")
        print(f"   • Words: {processed.word_count}")
        print(f"   • Sentences: {processed.sentence_count}")
        print(f"   • Reading Time: {processed.reading_time_minutes:.1f} minutes")
        print(f"   • Language: {processed.language}")

        # Keywords
        print(f"\n🔑 Keywords:")
        keywords = self.text_processor.extract_keywords(text, top_n=10)
        for word, score in keywords:
            print(f"   • {word} ({score})")

        # Summary
        print(f"\n📝 Summary:")
        summary = self.summarizer.summarize(text, num_sentences=3)
        print(f"   {summary.text[:300]}...")

        # Entities
        print(f"\n🏷️ Entities:")
        entities = self.entity_extractor.extract(text)
        grouped = self.entity_extractor.group_by_type(entities)
        for entity_type, ents in grouped.items():
            print(f"   {entity_type}: {', '.join(e.text for e in ents[:5])}")

        # Sentiment
        print(f"\n💭 Sentiment:")
        sentiment = self.sentiment_analyzer.get_summary(text)
        print(f"   • Overall: {sentiment['overall_sentiment']}")
        print(f"   • Score: {sentiment['score']:.2f}")
        print(f"   • Confidence: {sentiment['confidence']:.1%}")

        if sentiment.get('emotions_detected'):
            print(f"   • Emotions: {', '.join(sentiment['emotions_detected'].keys())}")

    def interactive_mode(self):
        """Interactive Q&A mode."""
        self.banner()

        print("Welcome to Interactive Mode!")
        print("Commands:")
        print("  - Type your question to get an expert answer")
        print("  - 'research <topic>' - Conduct comprehensive research")
        print("  - 'analyze <text>' - Analyze text with NLP")
        print("  - 'stats' - View engine statistics")
        print("  - 'quit' or 'exit' - Exit the program")
        print()

        while True:
            try:
                user_input = input("\n💬 You: ").strip()

                if not user_input:
                    continue

                if user_input.lower() in ['quit', 'exit', 'q']:
                    print("\n👋 Goodbye!")
                    break

                if user_input.lower() == 'stats':
                    self.print_stats()
                    continue

                if user_input.lower().startswith('research '):
                    topic = user_input[9:]
                    asyncio.run(self.research_mode(topic))
                    continue

                if user_input.lower().startswith('analyze '):
                    text = user_input[8:]
                    self.analyze_mode(text)
                    continue

                # Default: answer question
                self.answer_mode(user_input)

            except KeyboardInterrupt:
                print("\n\n👋 Interrupted. Goodbye!")
                break
            except Exception as e:
                print(f"\n❌ Error: {e}")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="PhD-Level Subject Matter Expert Engine",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python sme_cli.py --question "What is quantum computing?"
  python sme_cli.py --research "machine learning"
  python sme_cli.py --analyze "This is great news!"
  python sme_cli.py --interactive
        """
    )

    parser.add_argument("--question", "-q", help="Ask a question")
    parser.add_argument("--topic", "-t", help="Topic context for question")
    parser.add_argument("--research", "-r", help="Research a topic")
    parser.add_argument("--analyze", "-a", help="Analyze text with NLP")
    parser.add_argument("--interactive", "-i", action="store_true", help="Start interactive mode")
    parser.add_argument("--stats", "-s", action="store_true", help="Show engine statistics")

    args = parser.parse_args()

    interface = SMEInterface()

    if args.stats:
        interface.print_stats()
    elif args.question:
        interface.answer_mode(args.question, args.topic)
    elif args.research:
        asyncio.run(interface.research_mode(args.research))
    elif args.analyze:
        interface.analyze_mode(args.analyze)
    else:
        # Default to interactive mode
        interface.interactive_mode()


if __name__ == "__main__":
    main()