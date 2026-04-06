"""
Professor AI — A professor with 10 doctorates as your personal tutor.

Generates EXHAUSTIVE, MASTERY-LEVEL content for any topic.
After reading: user can actually DO the thing — write Python, design rockets, etc.

Content philosophy:
  • History first — understand WHERE the knowledge came from
  • Every single subtopic — nothing skipped
  • Three depths per concept: Simple → Deep → Expert
  • Working code examples (programming topics)
  • Mathematical derivations (science/engineering topics)
  • Real engineering-grade problems with full solutions
  • After the last section: user is a practitioner, not just a reader
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field


# ── Data models ────────────────────────────────────────────────────────────

@dataclass
class CodeExample:
    title:       str
    code:        str
    output:      str = ""
    explanation: str = ""

    def to_dict(self) -> dict:
        return {"title": self.title, "code": self.code,
                "output": self.output, "explanation": self.explanation}


@dataclass
class ProfessorSection:
    # Identity
    chapter_title:   str
    section_title:   str
    section_number:  str   = ""    # e.g. "3.2"

    # Historical narrative
    historical_context: str = ""

    # Three-depth explanation
    concept_simple: str = ""    # W3Schools — under 20 seconds to read
    concept_deep:   str = ""    # MIT — WHY it works, first principles
    concept_expert: str = ""    # PhD — internals, edge cases, nuances

    # Full theory
    theory: str = ""

    # Code / formula
    syntax_or_formula: str = ""
    syntax_explanation: str = ""
    code_examples: list = field(default_factory=list)      # list[CodeExample]

    # Science / math
    mathematical_derivation: str = ""

    # Practical
    real_world_application: str = ""
    case_study: str = ""

    # Summary aids
    key_points:      list = field(default_factory=list)
    common_pitfalls: list = field(default_factory=list)
    expert_tips:     list = field(default_factory=list)

    # Practice
    practice_beginner:     str = ""
    practice_intermediate: str = ""
    practice_advanced:     str = ""
    practice_expert:       str = ""

    # Metadata
    is_generated: bool = False

    def to_dict(self) -> dict:
        return {
            "chapter_title":          self.chapter_title,
            "section_title":          self.section_title,
            "section_number":         self.section_number,
            "historical_context":     self.historical_context,
            "concept_simple":         self.concept_simple,
            "concept_deep":           self.concept_deep,
            "concept_expert":         self.concept_expert,
            "theory":                 self.theory,
            "syntax_or_formula":      self.syntax_or_formula,
            "syntax_explanation":     self.syntax_explanation,
            "code_examples":          [c.to_dict() if hasattr(c, "to_dict") else c
                                       for c in self.code_examples],
            "mathematical_derivation": self.mathematical_derivation,
            "real_world_application": self.real_world_application,
            "case_study":             self.case_study,
            "key_points":             self.key_points,
            "common_pitfalls":        self.common_pitfalls,
            "expert_tips":            self.expert_tips,
            "practice_beginner":      self.practice_beginner,
            "practice_intermediate":  self.practice_intermediate,
            "practice_advanced":      self.practice_advanced,
            "practice_expert":        self.practice_expert,
            "is_generated":           self.is_generated,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "ProfessorSection":
        s = cls(
            chapter_title=d.get("chapter_title", ""),
            section_title=d.get("section_title", ""),
            section_number=d.get("section_number", ""),
        )
        for field_name in [
            "historical_context", "concept_simple", "concept_deep", "concept_expert",
            "theory", "syntax_or_formula", "syntax_explanation",
            "mathematical_derivation", "real_world_application", "case_study",
            "practice_beginner", "practice_intermediate", "practice_advanced",
            "practice_expert",
        ]:
            setattr(s, field_name, d.get(field_name, ""))
        for list_field in ["key_points", "common_pitfalls", "expert_tips"]:
            val = d.get(list_field, [])
            setattr(s, list_field, val if isinstance(val, list) else [])
        s.code_examples = d.get("code_examples", [])
        s.is_generated = d.get("is_generated", False)
        return s


# ── Professor AI ───────────────────────────────────────────────────────────


class ProfessorAI:
    """
    A professor with 10 doctorates.
    Generates content at the depth where a reader becomes a practitioner.
    """

    _IDENTITY = (
        "You are a professor with 10 doctorates — in Computer Science, Mathematics, Physics, "
        "Engineering, History of Science, Cognitive Science, Philosophy, Chemistry, Biology, "
        "and Education. You have 40 years of teaching experience at MIT, IIT, and Oxford. "
        "Your teaching produces practitioners, not just readers. "
        "Every explanation is original, precise, and built from first principles. "
        "You never copy textbooks. You rebuild knowledge from deep understanding."
    )

    def __init__(self, client=None) -> None:
        if client is None:
            from app.ai.gemini_client import get_client
            client = get_client()
        self._client = client

    # ── Step 1: Map the complete curriculum ───────────────────────────────

    # W3Schools canonical topic list for programming languages
    _W3S_PROGRAMMING_TOPICS = (
        "Introduction · Getting Started / Installation / Setup · Syntax · "
        "Output (print/console) · Comments · Variables · Data Types overview · "
        "Numbers (integers, floats, complex) · Type Casting · "
        "Strings (creation, indexing, slicing) · String Methods (all built-ins) · "
        "String Formatting · Booleans · Operators (arithmetic, assignment, comparison, "
        "logical, identity, membership, bitwise) · Lists (creation, indexing, slicing, "
        "methods) · List Comprehensions · Tuples · Sets · Frozen Sets · Dictionaries · "
        "Dictionary Methods · If...Else · Ternary / Conditional Expressions · "
        "While Loops · For Loops · Break / Continue / Pass · Range · "
        "Functions (definition, calling, arguments) · *args and **kwargs · "
        "Default Parameters · Return Values · Lambda Functions · Recursion · "
        "Scope (local, global, nonlocal) · Built-in Functions (all of them) · "
        "Modules (import, from, as, __name__) · Standard Library Tour · "
        "Dates and datetime module · Math module · Random module · "
        "File Handling (open, read, write, append, close) · File Modes · "
        "Exception Handling (try, except, else, finally, raise) · Custom Exceptions · "
        "Iterators and Iterables · Generators and yield · "
        "Decorators · functools and wraps · "
        "Classes and Objects (OOP basics) · Class Attributes vs Instance Attributes · "
        "The __init__ constructor · Methods and self · "
        "Inheritance (single, multiple) · Method Overriding · super() · "
        "Polymorphism · Encapsulation · Abstraction · Dunder / Magic Methods · "
        "Property Decorators (getter, setter, deleter) · "
        "Regular Expressions (re module) · "
        "JSON (json module — encode, decode) · "
        "Virtual Environments and pip · "
        "List vs Tuple vs Set vs Dict — when to use what · "
        "Mutable vs Immutable types — deep dive · "
        "Memory Model and Reference Semantics · "
        "Comprehensions (list, dict, set, generator) · "
        "Context Managers (with statement) · "
        "Threading and Multiprocessing basics · "
        "Async / Await and asyncio · "
        "Type Hints and Annotations · "
        "Dataclasses · NamedTuples · "
        "Collections module (Counter, defaultdict, OrderedDict, deque) · "
        "Itertools module · "
        "Functional Programming (map, filter, reduce, partial) · "
        "Unit Testing (unittest, pytest) · "
        "Debugging techniques and tools · "
        "Package structure and __init__.py · "
        "Popular Libraries overview (NumPy, Pandas, Requests, etc.)"
    )

    def map_curriculum(self, topic: str, depth: str = "mastery") -> dict:
        """
        Generate a COMPLETE W3Schools-structured curriculum covering EVERY subtopic.
        Returns: {title, tagline, overview, subject_type, prerequisites,
                  learning_outcomes, chapters: [{title, sections: [title]}]}

        subject_type: "programming" | "science" | "engineering" | "mathematics" | "general"
        """
        # Detect programming language topics
        prog_keywords = [
            "python", "javascript", "java", "c++", "c#", "typescript", "go", "rust",
            "kotlin", "swift", "ruby", "php", "r ", " r,", "scala", "dart", "julia",
            "haskell", "lua", "perl", "bash", "shell", "sql", "html", "css",
        ]
        is_programming = any(kw in topic.lower() for kw in prog_keywords)

        w3s_instruction = (
            f"\n\nCRITICAL — This is a PROGRAMMING LANGUAGE topic ({topic}).\n"
            "Follow the W3Schools module-by-module structure precisely:\n"
            f"  {self._W3S_PROGRAMMING_TOPICS}\n\n"
            "Rules for programming curricula:\n"
            "  • Each bullet above = one dedicated section (do NOT merge them)\n"
            "  • Chapter 1: History + Getting Started + Installation + Syntax\n"
            "  • Chapter 2: Core types and variables (Data Types, Numbers, Casting, Strings, Booleans)\n"
            "  • Chapter 3: Operators and Control Flow\n"
            "  • Chapter 4: Data Structures (Lists, Tuples, Sets, Dictionaries in full detail)\n"
            "  • Chapter 5: Functions, Scope, Lambda, Built-ins\n"
            "  • Chapter 6: OOP (Classes, Inheritance, Polymorphism, Magic Methods)\n"
            "  • Chapter 7: File I/O, Exceptions, Modules, Standard Library\n"
            "  • Chapter 8: Advanced Features (Decorators, Generators, Async, Type Hints)\n"
            "  • Chapter 9: Best Practices, Testing, Debugging, Packaging\n"
            "  • Chapter 10+: Ecosystem and Popular Libraries\n"
            "  • Aim for 80-100 sections total — every feature of the language must appear\n"
        ) if is_programming else (
            "\n\nFor this non-programming topic:\n"
            "  • Chapter 1 MUST begin with HISTORY and ORIGIN\n"
            "  • Cover all theory, sub-fields, mathematical foundations, and applications\n"
            "  • Aim for 60-80 sections\n"
        )

        prompt = (
            f"Topic: {topic}\n"
            f"Depth goal: {depth} — after reading every section, the student can PRACTICE "
            f"this skill at a professional / IIT+MIT graduate level.\n"
            + w3s_instruction +
            "\nDo NOT summarise topics — every concept gets its own section.\n"
            "Nothing important should be skippable.\n\n"
            "Return JSON:\n"
            "{\n"
            '  "title": "Complete Mastery: [Topic]",\n'
            '  "tagline": "one powerful sentence describing what the reader will become",\n'
            '  "overview": "3-4 sentences — scope and journey of this curriculum",\n'
            '  "subject_type": "programming|science|engineering|mathematics|general",\n'
            '  "prerequisites": ["item1"],\n'
            '  "learning_outcomes": ["After completing this, you can..."],\n'
            '  "chapters": [\n'
            '    {"title": "Chapter title", "sections": ["Section 1 title", "Section 2 title"]}\n'
            "  ]\n"
            "}\n"
            "Output ONLY the JSON. Be EXHAUSTIVE — missing a section is a failure."
        )
        data = self._client.generate_json(
            prompt, system_instruction=self._IDENTITY, temperature=0.2
        )
        return data if isinstance(data, dict) else {}

    # ── Step 2: Generate one deep section ─────────────────────────────────

    def generate_section(self, topic: str, subject_type: str,
                          chapter_title: str, section_title: str,
                          section_number: str = "",
                          prev_section: str = "",
                          is_first: bool = False) -> ProfessorSection:
        """
        Generate one complete mastery-level section.
        subject_type controls whether code examples or math derivations are included.
        """
        is_prog  = subject_type == "programming"
        is_sci   = subject_type in ("science", "engineering", "mathematics")

        history_instruction = (
            "IMPORTANT: This is the FIRST section. Begin with the complete historical story — "
            "who invented this, when, why, what problem it solved, how it evolved."
            if is_first else
            f"Brief contextual link to previous section: '{prev_section[:60]}'" if prev_section else ""
        )

        code_instruction = (
            "\n"
            "  \"syntax_or_formula\": \"The COMPLETE, precise syntax. Show ALL variations and optional parts. "
            "Like a W3Schools syntax box — e.g. for a function: 'def name(param1, param2=default, *args, **kwargs): body'\",\n"
            "  \"syntax_explanation\": \"Explain EVERY part of the syntax. "
            "What does each keyword mean? What is optional vs required? What are the rules? "
            "Cover every variation shown in syntax_or_formula.\",\n"
            "  \"code_examples\": [\n"
            "    {\"title\": \"Minimal — the simplest possible usage\", "
            "\"code\": \"# complete runnable code, not a snippet\", "
            "\"output\": \"exact expected output when run\", "
            "\"explanation\": \"Line-by-line: what each line does and WHY\"},\n"
            "    {\"title\": \"All variations — show every syntax variant\", "
            "\"code\": \"# demonstrate every variant of this feature\", "
            "\"output\": \"...\", \"explanation\": \"...\"},\n"
            "    {\"title\": \"Real-world use case\", "
            "\"code\": \"# realistic production-quality code\", "
            "\"output\": \"...\", \"explanation\": \"why this pattern matters in real projects\"}\n"
            "  ],\n"
        ) if is_prog else (
            "\n"
            "  \"syntax_or_formula\": \"key formula, equation, or notation\",\n"
            "  \"syntax_explanation\": \"explain each symbol, variable, and unit\",\n"
            "  \"mathematical_derivation\": \"step-by-step derivation from first principles — show every step\",\n"
            "  \"code_examples\": [],\n"
        )

        prompt = (
            f"Topic: {topic} | Subject type: {subject_type}\n"
            f"Chapter: {chapter_title}\n"
            f"Section: {section_title} [{section_number}]\n"
            f"{history_instruction}\n\n"
            "Generate a COMPLETE, MASTERY-LEVEL section in the W3Schools + IIT/MIT textbook style.\n\n"
            "CONTENT STANDARDS:\n"
            "  • W3Schools layer: Every example must be a complete, runnable program with exact output shown\n"
            "  • IIT layer: Theory must explain WHY from first principles — not just what to type\n"
            "  • MIT layer: Expert section must cover internals, performance, memory, edge cases\n"
            "  • A beginner should understand after reading concept_simple\n"
            "  • A university student should master the theory section\n"
            "  • A professional should gain new insight from concept_expert\n\n"
            "Return JSON:\n"
            "{\n"
            "  \"historical_context\": \"For the FIRST section of a course: full origin story — who, when, "
            "why, how it evolved. For all other sections: one sentence linking this feature to the language's "
            "design philosophy. Empty string only if genuinely irrelevant.\",\n"
            "  \"concept_simple\": \"2-4 sentences. Zero jargon. Crystal clear. "
            "Use ONE perfect analogy from everyday life. A curious 15-year-old understands immediately.\",\n"
            "  \"concept_deep\": \"8-12 sentences. WHY does this feature exist? HOW does it work internally? "
            "First principles — build the complete mental model. This is MIT Open Courseware level. "
            "Explain the design decisions, trade-offs, and relationships to other features.\",\n"
            "  \"concept_expert\": \"4-6 sentences. What does a senior engineer know that a junior doesn't? "
            "Memory layout, CPython internals, GIL implications, performance characteristics, "
            "subtle edge cases, PEP rationale, alternative implementations.\",\n"
            "  \"theory\": \"Main teaching content — 300-500 words. "
            "Complete explanation that a university textbook would be proud of. "
            "Precise, original, thorough. Cover ALL sub-cases of this topic. "
            "For programming: cover ALL methods, ALL parameters, ALL return values, ALL exceptions possible.\","
            + code_instruction +
            "  \"real_world_application\": \"Name a real company/product and describe EXACTLY how they use "
            "this feature. Include code pattern if applicable. Be specific — not generic.\",\n"
            "  \"case_study\": \"One detailed real-world scenario: the problem, the solution using this "
            "feature, the result. Include numbers or metrics where possible.\",\n"
            "  \"key_points\": [\"7-10 precise, memorable bullet points — each a standalone insight\"],\n"
            "  \"common_pitfalls\": [\"4-6 mistakes every beginner makes here. "
            "For each: show the wrong code, explain WHY it fails, show the correct code.\"],\n"
            "  \"expert_tips\": [\"3-5 tips that separate seniors from juniors. "
            "Patterns, idioms, optimizations, or design principles the textbooks don't mention.\"],\n"
            "  \"practice_beginner\": \"A simple question confirming basic understanding. "
            "Include the expected answer.\",\n"
            "  \"practice_intermediate\": \"A problem requiring genuine understanding — must write code "
            "or solve a non-trivial question. IIT JEE / MIT 6.001 homework level.\",\n"
            "  \"practice_advanced\": \"A hard problem — IIT JEE Advanced / MIT final exam level. "
            "Involves combining multiple concepts.\",\n"
            "  \"practice_expert\": \"An open-ended engineering challenge: design, optimise, or "
            "build something real using this concept. Professional-grade.\"\n"
            "}\n\n"
            "MANDATORY: ALL text must be 100% original — rebuilt from deep understanding, not copied. "
            "Every code example must be complete and runnable. Show exact output for every example. "
            "Output ONLY the JSON."
        )

        data = self._client.generate_json(
            prompt, system_instruction=self._IDENTITY, temperature=0.65
        )
        if not isinstance(data, dict):
            data = {}

        section = ProfessorSection(
            chapter_title=chapter_title,
            section_title=section_title,
            section_number=section_number,
            historical_context=data.get("historical_context", ""),
            concept_simple=data.get("concept_simple", ""),
            concept_deep=data.get("concept_deep", ""),
            concept_expert=data.get("concept_expert", ""),
            theory=data.get("theory", ""),
            syntax_or_formula=data.get("syntax_or_formula", ""),
            syntax_explanation=data.get("syntax_explanation", ""),
            mathematical_derivation=data.get("mathematical_derivation", ""),
            real_world_application=data.get("real_world_application", ""),
            case_study=data.get("case_study", ""),
            key_points=data.get("key_points", []) if isinstance(data.get("key_points"), list) else [],
            common_pitfalls=data.get("common_pitfalls", []) if isinstance(data.get("common_pitfalls"), list) else [],
            expert_tips=data.get("expert_tips", []) if isinstance(data.get("expert_tips"), list) else [],
            practice_beginner=data.get("practice_beginner", ""),
            practice_intermediate=data.get("practice_intermediate", ""),
            practice_advanced=data.get("practice_advanced", ""),
            practice_expert=data.get("practice_expert", ""),
            is_generated=True,
        )

        # Parse code_examples if present
        raw_examples = data.get("code_examples", [])
        if isinstance(raw_examples, list):
            section.code_examples = [
                ex if isinstance(ex, dict) else {}
                for ex in raw_examples
            ]

        return section
