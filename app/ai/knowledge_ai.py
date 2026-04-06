"""
AI Knowledge Superintelligence Platform — 12-system AI layer.

Systems:
  1  intelligentScraper      — extract raw knowledge from text/URLs
  2  knowledgeAtomizer       — decompose into discrete knowledge atoms
  3  knowledgeGraphBuilder   — build concept relationship graph
  4  synthesisCore           — synthesise research-grade narrative
  5  textbookEngine          — generate full textbook chapters
  6  formulaEngine           — derive and explain mathematical formulae
  7  diagramEngine           — generate ASCII / Mermaid diagram specs
  8  problemEngine           — create exercises + worked solutions
  9  plagiarismDefenseSystem — rephrase to ensure originality
 10  rewritingEngine         — improve clarity / grade level
 11  qualityEvaluator        — score and critique generated content
 12  performanceLayer        — caching and prompt compression
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from typing import Any


# ── Data models ────────────────────────────────────────────────────────────


@dataclass
class KnowledgeAtom:
    concept:      str
    definition:   str
    formula:      str       = ""
    latex:        str       = ""
    dependencies: list[str] = field(default_factory=list)
    applications: list[str] = field(default_factory=list)
    source_url:   str       = ""
    quality_score: float    = 0.0

    @property
    def embedding_hash(self) -> str:
        raw = f"{self.concept}|{self.definition}"
        return hashlib.sha256(raw.encode()).hexdigest()[:16]


@dataclass
class GraphEdge:
    source_concept: str
    target_concept: str
    relation:       str   # depends_on | leads_to | related | example_of
    weight:         float = 1.0


@dataclass
class TextbookChapter:
    title:            str
    introduction:     str
    sections:         list[dict]      = field(default_factory=list)
    formulae:         list[dict]      = field(default_factory=list)
    diagrams:         list[str]       = field(default_factory=list)
    exercises:        list[dict]      = field(default_factory=list)
    summary:          str             = ""
    key_terms:        list[str]       = field(default_factory=list)
    review_questions: list[str]       = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "title": self.title,
            "introduction": self.introduction,
            "sections": self.sections,
            "formulae": self.formulae,
            "diagrams": self.diagrams,
            "exercises": self.exercises,
            "summary": self.summary,
            "key_terms": self.key_terms,
            "review_questions": self.review_questions,
        }


@dataclass
class QualityReport:
    overall_score:  float
    accuracy:       float
    depth:          float
    clarity:        float
    originality:    float
    issues:         list[str]  = field(default_factory=list)
    suggestions:    list[str]  = field(default_factory=list)
    approved:       bool       = False


# ── KnowledgeAI ────────────────────────────────────────────────────────────


class KnowledgeAI:
    """12-system AI orchestrator for knowledge extraction and synthesis."""

    def __init__(self, client=None) -> None:
        if client is None:
            from app.ai.gemini_client import get_client
            client = get_client()
        self._client = client

    # ── System 1: intelligentScraper ───────────────────────────────────────

    def extract_knowledge(self, raw_text: str, topic: str) -> str:
        """Extract structured knowledge summary from raw text."""
        system = (
            "You are an expert knowledge extraction engine. "
            "Extract the most important factual information, concepts, and relationships "
            "from the provided text, focused on the topic."
        )
        prompt = (
            f"Topic: {topic}\n\n"
            f"Source text (first 4000 chars):\n{raw_text[:4000]}\n\n"
            "Extract: key concepts, definitions, relationships, and notable facts. "
            "Output a clean, structured summary."
        )
        return self._client.generate(prompt, system_instruction=system, temperature=0.3)

    # ── System 2: knowledgeAtomizer ────────────────────────────────────────

    def atomize_knowledge(self, knowledge_text: str, topic: str) -> list[KnowledgeAtom]:
        """Decompose a knowledge block into discrete atoms."""
        system = (
            "You are a knowledge atomizer. Break knowledge into minimal, self-contained atoms. "
            "Each atom is one concept with its definition, optional formula, and relationships."
        )
        prompt = (
            f"Topic: {topic}\n\n"
            f"Knowledge:\n{knowledge_text[:3000]}\n\n"
            "Return a JSON array of atoms. Each atom:\n"
            '{"concept":"...", "definition":"...", "formula":"", "latex":"", '
            '"dependencies":["concept1"], "applications":["use case1"]}\n'
            "Output ONLY the JSON array."
        )
        data = self._client.generate_json(prompt, system_instruction=system, temperature=0.3)
        atoms = []
        if isinstance(data, list):
            for item in data:
                if not isinstance(item, dict):
                    continue
                atom = KnowledgeAtom(
                    concept=item.get("concept", ""),
                    definition=item.get("definition", ""),
                    formula=item.get("formula", ""),
                    latex=item.get("latex", ""),
                    dependencies=item.get("dependencies", []),
                    applications=item.get("applications", []),
                )
                if atom.concept and atom.definition:
                    atoms.append(atom)
        return atoms

    # ── System 3: knowledgeGraphBuilder ───────────────────────────────────

    def build_graph_edges(self, atoms: list[KnowledgeAtom]) -> list[GraphEdge]:
        """Infer concept relationship edges from a list of atoms."""
        if len(atoms) < 2:
            return []
        concepts_summary = "\n".join(
            f"- {a.concept}: {a.definition[:100]}" for a in atoms[:40]
        )
        system = (
            "You are a knowledge graph builder. Identify meaningful relationships "
            "between concepts. Relations: depends_on, leads_to, related, example_of."
        )
        prompt = (
            f"Concepts:\n{concepts_summary}\n\n"
            "Return a JSON array of edges:\n"
            '[{"source":"concept A","target":"concept B","relation":"depends_on","weight":0.9}]\n'
            "Only include strong, non-obvious relationships. Output ONLY the JSON array."
        )
        data = self._client.generate_json(prompt, system_instruction=system, temperature=0.2)
        edges = []
        valid_relations = {"depends_on", "leads_to", "related", "example_of"}
        if isinstance(data, list):
            for item in data:
                if not isinstance(item, dict):
                    continue
                rel = item.get("relation", "related")
                if rel not in valid_relations:
                    rel = "related"
                edges.append(GraphEdge(
                    source_concept=item.get("source", ""),
                    target_concept=item.get("target", ""),
                    relation=rel,
                    weight=float(item.get("weight", 1.0)),
                ))
        return [e for e in edges if e.source_concept and e.target_concept]

    # ── System 4: synthesisCore ────────────────────────────────────────────

    def synthesize_narrative(self, atoms: list[KnowledgeAtom], topic: str) -> str:
        """Synthesise atoms into a coherent research-grade narrative."""
        atom_text = "\n".join(
            f"- {a.concept}: {a.definition}" for a in atoms[:30]
        )
        system = (
            "You are a world-class academic writer. Synthesise discrete facts into "
            "coherent, flowing, research-grade academic prose. Write at graduate level."
        )
        prompt = (
            f"Topic: {topic}\n\nKey concepts:\n{atom_text}\n\n"
            "Write a coherent 400-600 word academic synthesis covering these concepts, "
            "showing how they interconnect. Use precise language. No bullet points."
        )
        return self._client.generate(prompt, system_instruction=system, temperature=0.6)

    # ── System 5: textbookEngine ───────────────────────────────────────────

    def generate_chapter(self, topic: str, atoms: list[KnowledgeAtom],
                         chapter_num: int = 1) -> TextbookChapter:
        """Generate a full textbook chapter from atoms."""
        atom_text = "\n".join(
            f"- {a.concept}: {a.definition[:120]}" for a in atoms[:25]
        )
        system = (
            "You are a textbook author. Generate publication-quality educational content. "
            "Write clearly for graduate-level readers."
        )
        prompt = (
            f"Chapter {chapter_num} Topic: {topic}\n\nCore concepts:\n{atom_text}\n\n"
            "Generate a complete textbook chapter as JSON:\n"
            '{"title":"...","introduction":"200+ words","sections":[{"title":"...","content":"300+ words"}],'
            '"summary":"150+ words","key_terms":["term1"],"review_questions":["Q1?"]}\n'
            "Include 3-5 sections. Output ONLY the JSON."
        )
        data = self._client.generate_json(prompt, system_instruction=system, temperature=0.65)
        if not isinstance(data, dict):
            data = {}
        return TextbookChapter(
            title=data.get("title", topic),
            introduction=data.get("introduction", ""),
            sections=data.get("sections", []),
            formulae=data.get("formulae", []),
            diagrams=data.get("diagrams", []),
            exercises=data.get("exercises", []),
            summary=data.get("summary", ""),
            key_terms=data.get("key_terms", []),
            review_questions=data.get("review_questions", []),
        )

    # ── System 6: formulaEngine ────────────────────────────────────────────

    def extract_formulae(self, atoms: list[KnowledgeAtom]) -> list[dict]:
        """Extract and explain all mathematical formulae from atoms."""
        formula_atoms = [a for a in atoms if a.formula or a.latex]
        if not formula_atoms:
            return []
        result = []
        for atom in formula_atoms[:10]:
            result.append({
                "concept": atom.concept,
                "formula": atom.formula,
                "latex": atom.latex,
                "explanation": atom.definition,
            })
        return result

    # ── System 7: diagramEngine ────────────────────────────────────────────

    def generate_diagram(self, topic: str, atoms: list[KnowledgeAtom]) -> str:
        """Generate a Mermaid diagram spec for concept relationships."""
        concepts = [a.concept for a in atoms[:12]]
        system = "You are a diagram designer. Create Mermaid graph diagrams."
        prompt = (
            f"Topic: {topic}\nConcepts: {', '.join(concepts)}\n\n"
            "Create a Mermaid flowchart (graph TD) showing how these concepts relate. "
            "Use --> for flow, -- label --> for labelled edges. "
            "Output ONLY the mermaid code block."
        )
        return self._client.generate(prompt, system_instruction=system, temperature=0.4)

    # ── System 8: problemEngine ────────────────────────────────────────────

    def generate_problems(self, topic: str, atoms: list[KnowledgeAtom],
                          count: int = 5) -> list[dict]:
        """Generate exercises with worked solutions."""
        atom_text = "\n".join(f"- {a.concept}: {a.definition[:80]}" for a in atoms[:15])
        system = "You are an expert educator creating rigorous practice problems."
        prompt = (
            f"Topic: {topic}\nConcepts:\n{atom_text}\n\n"
            f"Generate {count} exercises as JSON array:\n"
            '[{"title":"...","difficulty":"Easy|Medium|Hard","description":"...",'
            '"hints":["hint1"],"solution":"step-by-step solution"}]\n'
            "Output ONLY the JSON array."
        )
        data = self._client.generate_json(prompt, system_instruction=system, temperature=0.5)
        return data if isinstance(data, list) else []

    # ── System 9: plagiarismDefenseSystem ─────────────────────────────────

    def ensure_originality(self, text: str) -> str:
        """Rephrase content to ensure originality while preserving meaning."""
        system = (
            "You are an originality editor. Rewrite academic text in a unique, "
            "original voice while preserving all factual content and academic rigor."
        )
        prompt = (
            f"Rewrite the following text to be fully original while keeping all facts:\n\n"
            f"{text[:2000]}\n\nOutput ONLY the rewritten text."
        )
        return self._client.generate(prompt, system_instruction=system, temperature=0.7)

    # ── System 10: rewritingEngine ────────────────────────────────────────

    def improve_clarity(self, text: str, target_grade: str = "graduate") -> str:
        """Improve clarity and readability for target audience."""
        system = f"You are an academic editor improving text for {target_grade}-level readers."
        prompt = (
            f"Improve this text for clarity, flow, and precision. Target: {target_grade} level.\n\n"
            f"{text[:2000]}\n\nOutput ONLY the improved text."
        )
        return self._client.generate(prompt, system_instruction=system, temperature=0.5)

    # ── System 11: qualityEvaluator ───────────────────────────────────────

    def evaluate_quality(self, content: str, topic: str) -> QualityReport:
        """Score and critique generated content."""
        system = (
            "You are a quality evaluator for academic content. "
            "Score on accuracy, depth, clarity, and originality (0-10 each)."
        )
        prompt = (
            f"Topic: {topic}\n\nContent to evaluate:\n{content[:2000]}\n\n"
            "Return evaluation as JSON:\n"
            '{"accuracy":8.5,"depth":7.0,"clarity":9.0,"originality":8.0,'
            '"issues":["issue1"],"suggestions":["suggestion1"]}\n'
            "Output ONLY the JSON."
        )
        data = self._client.generate_json(prompt, system_instruction=system, temperature=0.2)
        if not isinstance(data, dict):
            data = {}
        acc   = float(data.get("accuracy",    7.0))
        depth = float(data.get("depth",       7.0))
        clar  = float(data.get("clarity",     7.0))
        orig  = float(data.get("originality", 7.0))
        overall = round((acc + depth + clar + orig) / 4, 2)
        return QualityReport(
            overall_score=overall,
            accuracy=acc,
            depth=depth,
            clarity=clar,
            originality=orig,
            issues=data.get("issues", []),
            suggestions=data.get("suggestions", []),
            approved=overall >= 7.0,
        )

    # ── System 12: performanceLayer ───────────────────────────────────────

    def compress_prompt(self, prompt: str, max_chars: int = 3000) -> str:
        """Intelligently truncate/compress a prompt to fit token limits."""
        if len(prompt) <= max_chars:
            return prompt
        # Keep beginning and end, remove middle
        keep = max_chars // 2
        return prompt[:keep] + "\n...[content compressed]...\n" + prompt[-keep:]
