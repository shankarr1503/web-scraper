# PhD-Level Subject Matter Expert (SME) Engine

A powerful, production-ready web scraping framework **AND** an AI-powered PhD-level Subject Matter Expert that can research any topic, answer questions with academic rigor, and provide comprehensive analysis.

## 🚀 Features

### Web Scraping Engine
- **Multiple Scraping Engines**: BeautifulSoup, Selenium, Playwright
- **Rate Limiting**: Intelligent token bucket algorithm with adaptive limiting
- **Retry Logic**: Exponential backoff with jitter
- **Data Export**: JSON, CSV, Excel, XML formats
- **Storage**: PostgreSQL, MongoDB, Redis support
- **Production-Ready**: Error handling, logging, monitoring

### AI-Powered SME Engine
- **PhD-Level Expert Responses**: Academically rigorous answers on any topic
- **Knowledge Graph**: Builds structured knowledge from scraped data
- **Research Synthesis**: Combines multiple sources into comprehensive reports
- **Academic Citations**: Proper citation formatting (APA, MLA, Chicago, Harvard, IEEE)
- **Interactive Q&A**: Multi-turn conversational context
- **Academic Paper Generation**: Generate complete academic papers

### NLP Processing
- **Text Processing**: Tokenization, keyword extraction, n-grams
- **Entity Extraction**: Named entity recognition (persons, organizations, dates, etc.)
- **Summarization**: Extractive summarization with multiple methods
- **Sentiment Analysis**: Lexicon-based sentiment and emotion detection
- **Readability Metrics**: Flesch-Kincaid, reading time estimation

---

## 📦 Installation

```bash
# Clone or navigate to project
cd "Web Scraper"

# Create virtual environment (recommended)
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Install Playwright browsers (if using Playwright)
playwright install chromium
```

---

## 🎯 Quick Start

### Web Scraping

```python
from src.scrapers import BeautifulSoupScraper
from src.utils import RateLimiter

# Create scraper with rate limiting
limiter = RateLimiter(requests_per_minute=30)
scraper = BeautifulSoupScraper(rate_limiter=limiter)

# Scrape a page
content = scraper.fetch("https://example.com")
data = scraper.parse(content)
print(data)
```

### CLI Usage

```bash
# Simple scrape
python -m src.main.cli "https://example.com" --scraper beautifulsoup

# With the SME Engine
python sme_cli.py --question "What is quantum entanglement?"
python sme_cli.py --research "artificial intelligence"
python sme_cli.py --analyze "This product is absolutely amazing!"
python sme_cli.py --interactive
```

---

## 🧠 Using the SME Engine

### Ask Expert Questions

```python
from src.ai.sme_engine import create_sme_engine

engine = create_sme_engine()

# Ask a question
response = engine.answer(
    question="What are the implications of quantum computing?",
    topic="quantum computing"
)

print(response.content)
print(f"Confidence: {response.confidence:.1%}")
```

### Conduct Research

```python
# Research any topic
response = engine.research(
    topic="climate change",
    scraped_data=scraped_sources
)

# Get research as markdown
print(response.content)

# Generate academic paper
paper = engine.academic_paper(
    topic="machine learning",
    scraped_data=sources
)
```

### NLP Analysis

```python
from src.nlp import TextProcessor, EntityExtractor, Summarizer, SentimentAnalyzer

# Initialize processors
processor = TextProcessor()
extractor = EntityExtractor()
summarizer = Summarizer()
sentiment = SentimentAnalyzer()

# Process text
result = processor.process(your_text)
keywords = processor.extract_keywords(your_text, top_n=10)

# Extract entities
entities = extractor.extract(your_text)

# Summarize
summary = summarizer.summarize(your_text, num_sentences=5)

# Analyze sentiment
analysis = sentiment.get_summary(your_text)
```

---

## 🌐 REST API

Start the API server:

```bash
python -m src.api.app
```

Then visit:
- **API Docs**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

### API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/research` | POST | Conduct comprehensive research |
| `/api/answer` | POST | Answer a specific question |
| `/api/ask` | GET | Quick Q&A |
| `/api/analyze` | POST | Full NLP analysis |
| `/api/entities` | GET | Extract named entities |
| `/api/summarize` | GET | Summarize text |
| `/api/sentiment` | GET | Analyze sentiment |
| `/api/stats` | GET | Engine statistics |

---

## 📁 Project Structure

```
Web Scraper/
├── src/
│   ├── ai/                    # AI & Expert Engine
│   │   ├── knowledge_graph.py # Knowledge base
│   │   ├── expert_engine.py   # PhD-level responses
│   │   ├── research_synthesizer.py
│   │   ├── citation_manager.py
│   │   ├── qna_system.py
│   │   └── sme_engine.py      # Main SME interface
│   ├── nlp/                   # NLP Processing
│   │   ├── text_processor.py
│   │   ├── entity_extractor.py
│   │   ├── summarizer.py
│   │   └── sentiment_analyzer.py
│   ├── scrapers/              # Web Scraping
│   │   ├── base.py
│   │   ├── beautifulsoup.py
│   │   ├── selenium.py
│   │   └── playwright.py
│   ├── storage/               # Data Storage
│   │   ├── database.py
│   │   └── cache.py
│   ├── utils/                 # Utilities
│   │   ├── logger.py
│   │   ├── rate_limiter.py
│   │   ├── retry_handler.py
│   │   ├── html_parser.py
│   │   └── data_exporter.py
│   ├── config/                # Configuration
│   └── api/                   # REST API
│       └── app.py
├── docs/
│   └── course/
│       └── complete-course.md  # Full course & textbook
├── data/                      # Data exports
├── logs/                      # Log files
├── requirements.txt
├── sme_cli.py                 # CLI Interface
└── README.md
```

---

## 🎓 The SME Engine: How It Works

### Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    SME Engine Architecture                  │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌──────────────┐     ┌──────────────┐     ┌──────────────┐ │
│  │   Scraper    │────►│  Knowledge   │────►│   Expert     │ │
│  │   Engine     │     │    Graph     │     │   Engine     │ │
│  └──────────────┘     └──────────────┘     └──────────────┘ │
│         │                     │                     │        │
│         │                     │                     │        │
│  ┌──────────────┐     ┌──────────────┐     ┌──────────────┐ │
│  │  NLP Tools   │     │   Research   │     │    Q&A       │ │
│  │(Parser/etc)  │     │  Synthesizer │     │   System     │ │
│  └──────────────┘     └──────────────┘     └──────────────┘ │
│                                                            │
│  ┌──────────────────────────────────────────────────────┐ │
│  │                 REST API / CLI                         │ │
│  └──────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
```

### Expert Response Levels

1. **Undergraduate**: Basic explanations, simplified concepts
2. **Graduate**: Detailed explanations with some nuance
3. **Doctoral**: Full academic rigor, theories, methodologies
4. **Post-Doctoral**: Edge cases, research gaps, future directions

---

## 📚 Documentation

See `docs/course/complete-course.md` for:
- Complete web scraping course (Beginner to Advanced)
- Textbook with deep dives
- Practice exercises
- Capstone project

---

## ⚙️ Configuration

Create a `.env` file:

```env
# Database
DATABASE_URL=postgresql://user:password@localhost:5432/scraper_db
REDIS_URL=redis://localhost:6379/0

# Rate Limiting
MAX_REQUESTS_PER_MINUTE=30
DELAY_BETWEEN_REQUESTS=2

# User Agent
USER_AGENT=PhD-SME-Engine/2.0

# Logging
LOG_LEVEL=INFO

# API
API_HOST=0.0.0.0
API_PORT=8000
```

---

## 🔧 Development

```bash
# Run tests
pytest tests/

# Run with coverage
pytest --cov=src tests/

# Start API server
python -m src.api.app

# Run CLI
python sme_cli.py --interactive
```

---

## 📄 License

This project is for educational and research purposes.

---

## 🤝 Contributing

Contributions welcome! Please ensure:
- Tests pass
- Code follows existing patterns
- Documentation updated for significant changes

---

**Version**: 2.0.0
**Author**: PhD-Level SME Engine Team