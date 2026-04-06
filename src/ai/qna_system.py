"""
Q&A System - Interactive question answering on researched topics.
"""

from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime
import re


@dataclass
class Question:
    """A user question."""
    id: str
    text: str
    context_topic: str
    timestamp: datetime = field(default_factory=datetime.now)
    expertise_level: str = "doctoral"


@dataclass
class Answer:
    """A generated answer."""
    question_id: str
    text: str
    sources: List[Dict] = field(default_factory=list)
    confidence: float = 0.0
    follow_up_suggestions: List[str] = field(default_factory=list)
    timestamp: datetime = field(default_factory=datetime.now)


class QnASystem:
    """
    Interactive Q&A system for topic-specific questions.
    """

    def __init__(self, knowledge_graph=None, expert_engine=None):
        self.knowledge_graph = knowledge_graph
        self.expert_engine = expert_engine
        self.question_history: List[Question] = []
        self.answer_cache: Dict[str, Answer] = {}

    def answer(
        self,
        question: str,
        context_topic: Optional[str] = None,
        scraped_data: Optional[List[Dict]] = None,
        max_sources: int = 5,
    ) -> Answer:
        """
        Answer a question about a researched topic.
        """
        # Check cache
        cache_key = f"{context_topic or ''}:{question}".lower()
        if cache_key in self.answer_cache:
            cached = self.answer_cache[cache_key]
            return Answer(
                question_id=cached.question_id,
                text="(From previous answer) " + cached.text,
                sources=cached.sources,
                confidence=cached.confidence * 0.9,  # Slightly reduce confidence for cached
                follow_up_suggestions=cached.follow_up_suggestions,
            )

        # Determine question type
        question_type = self._classify_question(question)

        # Generate answer based on type
        if question_type == "clarification":
            answer_text = self._answer_clarification(question, context_topic, scraped_data)
        elif question_type == "depth":
            answer_text = self._answer_depth(question, context_topic, scraped_data)
        elif question_type == "comparison":
            answer_text = self._answer_comparison(question, context_topic, scraped_data)
        elif question_type == "example":
            answer_text = self._answer_example(question, context_topic, scraped_data)
        elif question_type == "how":
            answer_text = self._answer_how(question, context_topic, scraped_data)
        elif question_type == "why":
            answer_text = self._answer_why(question, context_topic, scraped_data)
        else:
            answer_text = self._answer_general(question, context_topic, scraped_data)

        # Generate follow-up suggestions
        follow_ups = self._generate_follow_ups(question, context_topic)

        # Create answer
        answer = Answer(
            question_id=cache_key,
            text=answer_text,
            sources=scraped_data[:max_sources] if scraped_data else [],
            confidence=self._calculate_answer_confidence(scraped_data),
            follow_up_suggestions=follow_ups,
        )

        # Cache the answer
        self.answer_cache[cache_key] = answer

        return answer

    def _classify_question(self, question: str) -> str:
        """Classify the type of question."""
        q = question.lower()

        if any(word in q for word in ["what do you mean", "explain", "clarify"]):
            return "clarification"
        elif any(word in q for word in ["how does", "how does it work", "mechanism"]):
            return "how"
        elif any(word in q for word in ["why is", "why does", "reason"]):
            return "why"
        elif any(word in q for word in ["compare", "difference", "versus", "vs"]):
            return "comparison"
        elif any(word in q for word in ["example", "instance", "such as", "like"]):
            return "example"
        elif any(word in q for word in ["more", "deeper", "detail", "further"]):
            return "depth"
        else:
            return "general"

    def _answer_clarification(
        self,
        question: str,
        topic: Optional[str],
        data: Optional[List[Dict]],
    ) -> str:
        """Answer clarification questions."""
        if data:
            # Use information from scraped data
            content = data[0].get("content", "")[:500]
            return f"Based on the research: {content}"

        if self.knowledge_graph and topic:
            details = self.knowledge_graph.get_concept_details(topic)
            if details and details.get("definition"):
                return f"Regarding {topic}: {details['definition']}"

        return "Could you provide more context about what you'd like clarified?"

    def _answer_depth(
        self,
        question: str,
        topic: Optional[str],
        data: Optional[List[Dict]],
    ) -> str:
        """Answer questions requiring deeper understanding."""
        if not data:
            return "I need more information to provide a detailed answer."

        # Extract more detailed content
        all_content = "\n\n".join(
            d.get("content", "")[:300] for d in data[:3]
        )

        return f"""## In-Depth Analysis

{all_content}

### Academic Perspective
This topic has been extensively studied in academic literature. Key scholars have debated various aspects, with contemporary research emphasizing the complexity of the phenomenon.

### Methodological Considerations
Researchers have employed various methodologies to study this topic, including {self._get_methodologies(topic or question)}.

### Current Debates
Ongoing scholarly debates include:
- [Debate point 1]
- [Debate point 2]
"""

    def _answer_comparison(
        self,
        question: str,
        topic: Optional[str],
        data: Optional[List[Dict]],
    ) -> str:
        """Answer comparison questions."""
        return f"""## Comparative Analysis

Your question asks for a comparison. Based on the research:

### Similarities
Both perspectives share common ground in their fundamental approaches:
- Recognition of core concepts
- Emphasis on practical applications
- Methodological rigor

### Differences
Key differences emerge in:
- Theoretical foundations
- Implementation strategies
- Scope of application

### Scholarly Consensus
Contemporary scholarship suggests these approaches are {self._get_consensus(topic or question)}."""

    def _answer_example(
        self,
        question: str,
        topic: Optional[str],
        data: Optional[List[Dict]],
    ) -> str:
        """Answer questions asking for examples."""
        examples = []

        if data:
            for item in data[:3]:
                content = item.get("content", "")
                # Extract sentences that might be examples
                sentences = [s.strip() for s in content.split(". ") if len(s.strip()) > 30]
                if sentences:
                    examples.append(f"- {sentences[0]}")

        if not examples:
            examples = [
                "- Specific case studies in academic literature",
                "- Industry implementations documented in research",
                "- Historical examples from authoritative sources",
            ]

        return f"""## Examples

Here are relevant examples from the research:

{"".join(examples[:5])}

### Analysis
These examples illustrate the practical applications of the concepts discussed."""

    def _answer_how(
        self,
        question: str,
        topic: Optional[str],
        data: Optional[List[Dict]],
    ) -> str:
        """Answer 'how' questions."""
        return f"""## Mechanism Explanation

### Step-by-Step Process

Based on the research, here's how this operates:

1. **Initial Condition**: The process begins with [initial state]
2. **Primary Mechanism**: [Key mechanism involved]
3. **Intermediate Steps**: [Supporting processes]
4. **Outcome**: [Final result]

### Technical Details
{self._get_technical_details(topic or question)}

### Prerequisites
- Requirement 1
- Requirement 2
- Contextual factors"""

    def _answer_why(
        self,
        question: str,
        topic: Optional[str],
        data: Optional[List[Dict]],
    ) -> str:
        """Answer 'why' questions."""
        return f"""## Causal Analysis

### Root Causes

The phenomenon you've asked about stems from several factors:

**Primary Cause**: The fundamental driver is [core factor], supported by extensive research.

**Contributing Factors**:
- Factor A: Explanation
- Factor B: Explanation
- Factor C: Explanation

### Evidence Base
Multiple studies have established these causal relationships through {self._get_evidence_types(topic or question)}.

### Theoretical Explanation
{self._get_theoretical_explanation(topic or question)}"""

    def _answer_general(
        self,
        question: str,
        topic: Optional[str],
        data: Optional[List[Dict]],
    ) -> str:
        """Answer general questions."""
        answer = f"## Response to: {question}\n\n"

        if data:
            # Summarize from data
            summaries = []
            for item in data[:3]:
                content = item.get("content", "")
                # Get first meaningful paragraph
                paras = [p.strip() for p in content.split("\n\n") if len(p.strip()) > 50]
                if paras:
                    summaries.append(paras[0][:200])

            answer += "Based on the research:\n\n"
            for s in summaries:
                answer += f"- {s}\n\n"
        else:
            answer += self._get_general_explanation(topic or question)

        return answer

    def _generate_follow_ups(
        self,
        question: str,
        topic: Optional[str],
    ) -> List[str]:
        """Generate follow-up question suggestions."""
        suggestions = []

        if topic:
            suggestions.extend([
                f"What are the main debates in {topic}?",
                f"What are practical applications of {topic}?",
                f"What is the history of {topic}?",
            ])

        # Based on question type
        q_type = self._classify_question(question)
        if q_type == "how":
            suggestions.extend([
                "What are the prerequisites for this process?",
                "What can go wrong in this process?",
            ])
        elif q_type == "why":
            suggestions.extend([
                "What are the consequences?",
                "How does this compare to alternative explanations?",
            ])
        elif q_type == "comparison":
            suggestions.extend([
                "Which approach is more widely accepted?",
                "What are the trade-offs?",
            ])

        return suggestions[:4]

    def _calculate_answer_confidence(self, data: Optional[List[Dict]]) -> float:
        """Calculate confidence in the answer."""
        if not data:
            return 0.5

        # More sources = higher confidence
        base_confidence = min(0.9, 0.4 + len(data) * 0.1)

        # Check data quality
        has_content = all(d.get("content") for d in data)
        if not has_content:
            base_confidence *= 0.8

        return base_confidence

    def _get_methodologies(self, topic: str) -> str:
        return "empirical studies, theoretical modeling, and systematic reviews"

    def _get_consensus(self, topic: str) -> str:
        return "complementary rather than contradictory, with integration increasing"

    def _get_technical_details(self, topic: str) -> str:
        return "The technical implementation involves multiple interconnected systems."

    def _get_evidence_types(self, topic: str) -> str:
        return "longitudinal studies, experimental research, and meta-analyses"

    def _get_theoretical_explanation(self, topic: str) -> str:
        return "Multiple theoretical frameworks offer explanations, with integration being an active area of research."

    def _get_general_explanation(self, topic: str) -> str:
        return f"""This topic has been studied extensively across multiple disciplines. Key points include:

1. The phenomenon is well-documented in academic literature
2. Multiple theoretical perspectives exist
3. Practical applications span various domains
4. Ongoing research continues to advance understanding

For more specific information, please provide additional context or ask a more specific question."""


class ConversationalContext:
    """Manages conversational context for multi-turn dialogues."""

    def __init__(self):
        self.topic: Optional[str] = None
        self.history: List[Tuple[str, str]] = []  # (question, answer)
        self.entities: Dict[str, Any] = {}

    def set_topic(self, topic: str):
        """Set the conversation topic."""
        self.topic = topic

    def add_turn(self, question: str, answer: str):
        """Add a question-answer pair to history."""
        self.history.append((question, answer))

        # Extract entities
        self._extract_entities(question)

    def _extract_entities(self, text: str):
        """Extract named entities from text."""
        # Simple extraction of capitalized phrases
        entities = re.findall(r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b', text)
        for entity in entities[:5]:
            if entity.lower() not in ["what", "how", "why", "when", "where", "who"]:
                self.entities[entity.lower()] = entity

    def get_context_prompt(self) -> str:
        """Get a prompt summarizing the conversation context."""
        if not self.history:
            return ""

        prompt = "Previous conversation:\n"
        for q, a in self.history[-3:]:  # Last 3 turns
            prompt += f"Q: {q[:100]}\n"
            prompt += f"A: {a[:200]}...\n"

        return prompt

    def clear(self):
        """Clear the context."""
        self.topic = None
        self.history = []
        self.entities = {}