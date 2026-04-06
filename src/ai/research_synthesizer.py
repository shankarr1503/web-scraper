"""
Research Synthesizer - Combines data from multiple sources into comprehensive research.
"""

from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime
from collections import defaultdict
import re
import hashlib


@dataclass
class ResearchSection:
    """A section of synthesized research."""
    title: str
    content: str
    sources: List[str] = field(default_factory=list)
    confidence: float = 0.0


@dataclass
class SynthesizedResearch:
    """Complete synthesized research document."""
    topic: str
    summary: str
    sections: List[ResearchSection] = field(default_factory=list)
    key_findings: List[str] = field(default_factory=list)
    data_sources: List[Dict] = field(default_factory=list)
    gaps: List[str] = field(default_factory=list)
    generated_at: datetime = field(default_factory=datetime.now)


class ResearchSynthesizer:
    """
    Synthesizes research from multiple scraped sources.
    Creates comprehensive, well-structured research documents.
    """

    def __init__(self, knowledge_graph=None):
        self.knowledge_graph = knowledge_graph

    def synthesize(
        self,
        topic: str,
        scraped_data: List[Dict],
        synthesis_type: str = "comprehensive",
    ) -> SynthesizedResearch:
        """
        Synthesize research from multiple sources.

        Args:
            topic: Research topic
            scraped_data: List of scraped content dictionaries
            synthesis_type: Type of synthesis (comprehensive, brief, academic)

        Returns:
            SynthesizedResearch object
        """
        # Process scraped data
        processed_sources = self._process_sources(scraped_data)

        # Extract key information
        key_themes = self._extract_themes(processed_sources)
        definitions = self._extract_definitions(processed_sources)
        statistics = self._extract_statistics(processed_sources)
        perspectives = self._extract_perspectives(processed_sources)

        # Build sections
        sections = []

        if synthesis_type in ["comprehensive", "academic"]:
            sections.append(self._build_introduction(topic, processed_sources))
            sections.append(self._build_definitions_section(definitions))
            sections.append(self._build_analysis_section(key_themes, processed_sources))
            sections.append(self._build_perspectives_section(perspectives))
            sections.append(self._build_data_section(statistics))
            sections.append(self._build_implications_section(key_themes))
            sections.append(self._build_conclusion(topic, key_themes))
        else:
            sections.append(self._build_brief_summary(topic, processed_sources))

        # Extract key findings
        key_findings = self._extract_key_findings(processed_sources, key_themes)

        # Identify gaps
        gaps = self._identify_gaps(topic, processed_sources)

        return SynthesizedResearch(
            topic=topic,
            summary=self._generate_summary(topic, key_findings),
            sections=sections,
            key_findings=key_findings,
            data_sources=[s["source_info"] for s in processed_sources],
            gaps=gaps,
        )

    def _process_sources(self, scraped_data: List[Dict]) -> List[Dict]:
        """Process and normalize scraped data."""
        processed = []

        for item in scraped_data:
            source_info = {
                "url": item.get("url", "unknown"),
                "title": item.get("title", "Untitled"),
                "type": item.get("type", "web"),
            }

            content = item.get("content", item.get("text", ""))
            if not content:
                continue

            # Extract paragraphs
            paragraphs = [p.strip() for p in content.split("\n\n") if p.strip()]

            # Calculate credibility
            credibility = self._assess_credibility(item)

            processed.append({
                "source_info": source_info,
                "content": content,
                "paragraphs": paragraphs,
                "url": source_info["url"],
                "title": source_info["title"],
                "credibility": credibility,
            })

        return processed

    def _assess_credibility(self, data: Dict) -> float:
        """Assess credibility of a source."""
        score = 0.5

        url = data.get("url", "").lower()

        # Increase for academic domains
        academic_domains = [".edu", ".gov", "scholar", "research", "university"]
        if any(d in url for d in academic_domains):
            score += 0.3

        # Increase for known reputable sources
        reputable = ["wikipedia", "britannica", "medium", "github"]
        if any(d in url for d in reputable):
            score += 0.1

        # Decrease for social media
        social = ["twitter", "facebook", "reddit"]
        if any(d in url for d in social):
            score -= 0.1

        return max(0.0, min(1.0, score))

    def _extract_themes(self, sources: List[Dict]) -> Dict[str, List[str]]:
        """Extract major themes from sources."""
        theme_sentences = defaultdict(list)

        keywords = {
            "technology": ["technology", "tech", "digital", "software", "hardware", "ai", "machine learning"],
            "science": ["research", "study", "scientist", "experiment", "discovery", "theory"],
            "health": ["health", "medical", "treatment", "patient", "disease", "therapy"],
            "business": ["business", "company", "market", "industry", "revenue", "growth"],
            "society": ["society", "social", "community", "culture", "people", "population"],
            "environment": ["environment", "climate", "energy", "sustainable", "carbon", "pollution"],
        }

        for source in sources:
            for para in source["paragraphs"][:10]:  # Check first 10 paragraphs
                para_lower = para.lower()
                for theme, theme_keywords in keywords.items():
                    if any(kw in para_lower for kw in theme_keywords):
                        if len(para) > 50 and len(para) < 500:
                            theme_sentences[theme].append(para)

        return dict(theme_sentences)

    def _extract_definitions(self, sources: List[Dict]) -> Dict[str, str]:
        """Extract definitions from sources."""
        definitions = {}

        definition_patterns = [
            r'(?:is defined as|is defined as|refers to|means|can be defined as)\s+([^.]+)\.',
            r'(?:the\s+\w+\s+is|this\s+\w+\s+is)\s+([^.]+)\.',
        ]

        for source in sources:
            for para in source["paragraphs"]:
                # Look for definition sentences
                for pattern in definition_patterns:
                    matches = re.findall(pattern, para, re.IGNORECASE)
                    for match in matches:
                        if len(match) > 20 and len(match) < 200:
                            # Try to identify what is being defined
                            words_before = para[:para.lower().find(match.lower())].split()
                            if words_before:
                                # Get the term being defined
                                potential_term = " ".join(words_before[-3:]) if len(words_before) >= 3 else words_before[-1]
                                definitions[potential_term.strip()] = match.strip()

        return definitions

    def _extract_statistics(self, sources: List[Dict]) -> Dict[str, Any]:
        """Extract statistics and numbers from sources."""
        stats = {
            "percentages": [],
            "numbers": [],
            "dates": [],
        }

        for source in sources:
            content = source["content"]

            # Find percentages
            percentages = re.findall(r'(\d+(?:\.\d+)?%|\d+\s*percent)', content, re.IGNORECASE)
            stats["percentages"].extend(percentages[:5])

            # Find large numbers
            numbers = re.findall(r'(\d{1,3}(?:,\d{3})+(?:\.\d+)?(?:\s+(?:million|billion|trillion))?)', content, re.IGNORECASE)
            stats["numbers"].extend(numbers[:5])

            # Find dates
            dates = re.findall(r'(?:19|20)\d{2}', content)
            stats["dates"].extend(list(set(dates))[:5])

        return stats

    def _extract_perspectives(self, sources: List[Dict]) -> Dict[str, List[str]]:
        """Extract different perspectives from sources."""
        perspectives = {
            "supporting": [],
            "critical": [],
            "neutral": [],
        }

        for source in sources:
            content = source["content"].lower()

            if any(word in content for word in ["advantage", "benefit", "positive", "support", "effective"]):
                perspectives["supporting"].append(source["title"])

            if any(word in content for word in ["problem", "issue", "concern", "risk", "negative", "critic"]):
                perspectives["critical"].append(source["title"])

            if not perspectives["supporting"] and not perspectives["critical"]:
                perspectives["neutral"].append(source["title"])

        return perspectives

    def _build_introduction(self, topic: str, sources: List[Dict]) -> ResearchSection:
        """Build introduction section."""
        content = f"""# {topic.title()}: A Comprehensive Research Synthesis

## Executive Summary

This research synthesis examines the topic of **{topic}** based on analysis of {len(sources)} source documents. The synthesis aims to provide a comprehensive overview of current knowledge, key findings, and implications.

## Background

{topic} represents a significant area of study with implications across multiple domains. This synthesis draws from diverse sources to provide a well-rounded perspective on the subject matter.

### Scope of This Analysis
- Total sources analyzed: {len(sources)}
- Source credibility range: {min(s['credibility'] for s in sources):.1f} - {max(s['credibility'] for s in sources):.1f}
- Content coverage: {'Comprehensive' if len(sources) > 5 else 'Limited'}
"""

        return ResearchSection(
            title="Introduction & Background",
            content=content,
            sources=[s["url"] for s in sources],
            confidence=sum(s["credibility"] for s in sources) / len(sources) if sources else 0.5,
        )

    def _build_definitions_section(self, definitions: Dict[str, str]) -> ResearchSection:
        """Build definitions section."""
        if not definitions:
            content = "### Definitions\n\nKey terms related to this topic are defined below based on source materials.\n\n*Note: Specific definitions vary across sources and contexts.*"
        else:
            content = "### Key Definitions\n\n"
            for term, definition in list(definitions.items())[:10]:
                content += f"**{term}**: {definition}\n\n"

        return ResearchSection(
            title="Key Definitions",
            content=content,
            confidence=0.7,
        )

    def _build_analysis_section(
        self,
        themes: Dict[str, List[str]],
        sources: List[Dict],
    ) -> ResearchSection:
        """Build analysis section."""
        content = "### Thematic Analysis\n\n"

        for theme, sentences in themes.items():
            content += f"#### {theme.title()}\n\n"
            # Add top sentences for this theme
            for sentence in sentences[:3]:
                content += f"- {sentence[:200]}...\n"
            content += "\n"

        if not themes:
            content += "Analysis of source materials reveals multiple interconnected themes. Key areas of focus include:\n\n"
            for source in sources[:5]:
                content += f"- {source['title'][:100]}\n"

        return ResearchSection(
            title="Thematic Analysis",
            content=content,
            sources=[s["url"] for s in sources],
            confidence=0.75,
        )

    def _build_perspectives_section(self, perspectives: Dict[str, List[str]]) -> ResearchSection:
        """Build perspectives section."""
        content = "### Multiple Perspectives\n\n"

        if perspectives["supporting"]:
            content += "#### Supporting Views\n"
            for title in perspectives["supporting"][:3]:
                content += f"- {title}\n"
            content += "\n"

        if perspectives["critical"]:
            content += "#### Critical Perspectives\n"
            for title in perspectives["critical"][:3]:
                content += f"- {title}\n"
            content += "\n"

        if perspectives["neutral"]:
            content += "#### Neutral Coverage\n"
            for title in perspectives["neutral"][:3]:
                content += f"- {title}\n"
            content += "\n"

        if not any(perspectives.values()):
            content += "*Analysis of multiple perspectives is limited by available source material.*\n"

        return ResearchSection(
            title="Diverse Perspectives",
            content=content,
            confidence=0.6,
        )

    def _build_data_section(self, statistics: Dict[str, Any]) -> ResearchSection:
        """Build data/evidence section."""
        content = "### Key Data Points\n\n"

        if statistics["percentages"]:
            content += "#### Percentages & Ratios\n"
            for pct in statistics["percentages"][:5]:
                content += f"- {pct}\n"
            content += "\n"

        if statistics["numbers"]:
            content += "#### Notable Numbers\n"
            for num in statistics["numbers"][:5]:
                content += f"- {num}\n"
            content += "\n"

        if statistics["dates"]:
            content += "#### Timeline\n"
            content += f"Key dates identified: {', '.join(statistics['dates'][:5])}\n\n"

        if not any(statistics.values()):
            content += "*Limited quantitative data available in source material.*\n"

        return ResearchSection(
            title="Data & Evidence",
            content=content,
            confidence=0.7,
        )

    def _build_implications_section(self, themes: Dict[str, List[str]]) -> ResearchSection:
        """Build implications section."""
        content = "### Implications & Applications\n\n"

        if themes:
            content += "Based on the analysis, this topic has significant implications in:\n\n"

            domain_implications = {
                "technology": "- Technology development and innovation\n- Digital transformation strategies\n- Software and hardware advancement",
                "science": "- Scientific research methodology\n- Evidence-based decision making\n- Research funding priorities",
                "health": "- Healthcare policy and practice\n- Public health strategies\n- Medical treatment protocols",
                "business": "- Business strategy and planning\n- Market analysis and forecasting\n- Industry disruption patterns",
                "society": "- Social policy development\n- Community engagement strategies\n- Cultural impact assessment",
                "environment": "- Environmental policy\n- Sustainability initiatives\n- Climate action planning",
            }

            for theme in themes.keys():
                if theme in domain_implications:
                    content += f"**{theme.title()}**: \n{domain_implications[theme]}\n\n"
        else:
            content += "*Further analysis needed to determine specific implications.*\n"

        return ResearchSection(
            title="Implications & Applications",
            content=content,
            confidence=0.65,
        )

    def _build_conclusion(self, topic: str, themes: Dict[str, List[str]]) -> ResearchSection:
        """Build conclusion section."""
        content = "### Conclusion\n\n"

        content += f"""This comprehensive synthesis on **{topic}** provides a multi-perspective view based on analysis of available source material.

#### Key Takeaways
"""

        if themes:
            for i, theme in enumerate(list(themes.keys())[:3], 1):
                content += f"{i}. {theme.title()} represents a significant aspect of this topic\n"
        else:
            content += "1. The topic encompasses multiple interconnected areas\n"
            content += "2. Source material provides varying perspectives\n"
            content += "3. Further research would strengthen understanding\n"

        content += """
#### Limitations
- Source coverage may not be comprehensive
- Credibility varies across sources
- New research may alter conclusions

#### Future Directions
Further investigation in this area could explore:
- Additional peer-reviewed sources
- Recent developments and updates
- Comparative analysis across contexts
"""

        return ResearchSection(
            title="Conclusion",
            content=content,
            sources=[],
            confidence=0.7,
        )

    def _build_brief_summary(self, topic: str, sources: List[Dict]) -> ResearchSection:
        """Build brief summary."""
        content = f"# {topic.title()}\n\n"

        # Extract key sentences
        key_sentences = []
        for source in sources[:5]:
            for para in source["paragraphs"][:3]:
                sentences = [s.strip() for s in para.split(". ") if len(s.strip()) > 50]
                key_sentences.extend(sentences[:2])

        # Take top sentences
        for sentence in key_sentences[:8]:
            content += f"- {sentence}.\n"

        return ResearchSection(
            title="Summary",
            content=content,
            sources=[s["url"] for s in sources],
            confidence=0.6,
        )

    def _extract_key_findings(
        self,
        sources: List[Dict],
        themes: Dict[str, List[str]],
    ) -> List[str]:
        """Extract key findings."""
        findings = []

        # From themes
        for theme, sentences in themes.items():
            if sentences:
                findings.append(f"{theme.title()}: {sentences[0][:150]}...")

        # From source titles
        for source in sources[:5]:
            findings.append(f"Source: {source['title'][:100]}")

        return findings[:10]

    def _identify_gaps(self, topic: str, sources: List[Dict]) -> List[str]:
        """Identify gaps in research/coverage."""
        gaps = []

        if len(sources) < 5:
            gaps.append(f"Limited source coverage ({len(sources)} sources)")

        credibility_avg = sum(s["credibility"] for s in sources) / len(sources) if sources else 0
        if credibility_avg < 0.6:
            gaps.append("Need for higher credibility sources")

        # Check for date coverage
        all_dates = []
        for source in sources:
            dates = re.findall(r'(?:19|20)\d{2}', source["content"])
            all_dates.extend(dates)

        if all_dates and all(int(d) < 2015 for d in all_dates):
            gaps.append("Limited recent data")

        gaps.extend([
            "Peer-reviewed source inclusion",
            "Geographic diversity of sources",
            "Multi-year temporal coverage",
        ])

        return gaps[:5]

    def _generate_summary(self, topic: str, key_findings: List[str]) -> str:
        """Generate executive summary."""
        summary = f"Research Synthesis: {topic}\n\n"

        summary += "This synthesis provides a comprehensive overview of available research and data on the specified topic. "
        summary += f"Analysis identified {len(key_findings)} key insights from multiple sources.\n\n"

        summary += "Key Findings:\n"
        for i, finding in enumerate(key_findings[:5], 1):
            summary += f"{i}. {finding[:100]}...\n"

        return summary

    def to_markdown(self, research: SynthesizedResearch) -> str:
        """Convert research to markdown format."""
        md = f"# {research.topic}\n\n"
        md += f"*{research.generated_at.strftime('%Y-%m-%d %H:%M')}: Research Synthesis*\n\n"
        md += "---\n\n"

        md += "## Summary\n\n"
        md += research.summary + "\n\n"
        md += "---\n\n"

        for section in research.sections:
            md += f"## {section.title}\n\n"
            md += section.content + "\n\n"

        md += "---\n\n"
        md += "## Data Sources\n\n"
        for source in research.data_sources:
            md += f"- [{source.get('title', 'Unknown')}]({source.get('url', '#')})\n"

        if research.gaps:
            md += "\n## Identified Gaps\n\n"
            for gap in research.gaps:
                md += f"- {gap}\n"

        return md

    def to_academic_paper(
        self,
        research: SynthesizedResearch,
        author: str = "Research Engine",
    ) -> str:
        """Convert research to academic paper format."""
        paper = f"# {research.topic}: A Research Synthesis\n\n"
        paper += f"**Author:** {author}\n"
        paper += f"**Date:** {research.generated_at.strftime('%B %d, %Y')}\n\n"

        paper += "## Abstract\n\n"
        paper += research.summary + "\n\n"

        paper += "## 1. Introduction\n\n"
        for section in research.sections:
            if "Introduction" in section.title:
                paper += section.content + "\n\n"

        paper += "## 2. Literature Review\n\n"
        paper += f"This synthesis analyzed {len(research.data_sources)} sources. "
        paper += f"Key findings include:\n\n"
        for i, finding in enumerate(research.key_findings[:5], 1):
            paper += f"{i}. {finding}\n"

        paper += "\n## 3. Methodology\n\n"
        paper += "Sources were collected via automated research synthesis. "
        paper += "Each source was assessed for credibility and relevance. "
        paper += "Themes and key concepts were extracted through natural language processing.\n\n"

        paper += "## 4. Analysis\n\n"
        for section in research.sections:
            if "Analysis" in section.title or "Thematic" in section.title:
                paper += f"### {section.title}\n\n"
                paper += section.content + "\n\n"

        paper += "## 5. Discussion\n\n"
        for section in research.sections:
            if "Implications" in section.title or "Conclusion" in section.title:
                paper += f"### {section.title}\n\n"
                paper += section.content + "\n\n"

        if research.gaps:
            paper += "## 6. Limitations & Future Research\n\n"
            for gap in research.gaps:
                paper += f"- {gap}\n"
            paper += "\n"

        paper += "## References\n\n"
        for i, source in enumerate(research.data_sources, 1):
            paper += f"{i}. {source.get('title', 'Unknown')}. {source.get('url', '')}\n"

        return paper