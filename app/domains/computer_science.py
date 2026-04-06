from .base_domain import BaseDomain, DomainConfig


class ComputerScienceDomain(BaseDomain):
    _cfg = DomainConfig(
        key="computer_science",
        display_name="Computer Science",
        description="Software engineering, algorithms, AI/ML, databases, networks, and systems.",
        icon="💻",
        course_levels=["Beginner", "Intermediate", "Advanced", "Expert"],
        standard_modules=[
            "Introduction to Programming",
            "Data Structures",
            "Algorithms & Complexity",
            "Object-Oriented Programming",
            "Database Management Systems",
            "Computer Networks",
            "Operating Systems",
            "Software Engineering",
            "Artificial Intelligence",
            "Machine Learning",
            "Web Development",
            "Cybersecurity",
        ],
        key_competencies=[
            "Algorithm design and analysis",
            "Software architecture and design patterns",
            "Data modelling and query optimisation",
            "Distributed systems and cloud computing",
            "Security principles and threat modelling",
        ],
        certification_frameworks=[
            "AWS Certified Developer",
            "Google Associate Cloud Engineer",
            "Certified Kubernetes Administrator",
            "Oracle Java Certification",
        ],
        reference_standards=[
            "ACM Computing Classification System (CCS)",
            "IEEE 730 – Software Quality Assurance",
            "ISO/IEC 25010 – Software Quality",
            "SWEBOK Guide v4",
        ],
        seed_urls=[
            "https://ocw.mit.edu/courses/electrical-engineering-and-computer-science/",
            "https://en.wikipedia.org/wiki/Computer_science",
            "https://www.geeksforgeeks.org/fundamentals-of-algorithms/",
            "https://cs50.harvard.edu/",
        ],
        glossary={
            "Algorithm": "A finite sequence of well-defined instructions for solving a problem.",
            "Big-O notation": "Mathematical notation describing limiting behaviour of a function.",
            "API": "Application Programming Interface – a contract between software components.",
            "OOP": "Object-Oriented Programming – paradigm organising code around objects.",
            "DBMS": "Database Management System – software for storing and querying structured data.",
            "TCP/IP": "Transmission Control Protocol/Internet Protocol – foundational internet protocols.",
            "REST": "Representational State Transfer – architectural style for networked APIs.",
            "CI/CD": "Continuous Integration/Continuous Deployment pipeline automation.",
        },
        ai_system_prompt=(
            "You are a senior computer science professor and software architect. "
            "Follow ACM CCS taxonomy and IEEE software engineering standards. "
            "Use precise algorithmic notation (Big-O, recurrences) and design-pattern names. "
            "Provide code examples in Python unless another language is specified. "
            "Structure explanations: concept definition → theory → implementation → trade-offs."
        ),
        domain_term_rules=[
            {"wrong": "big-oh", "correct": "Big-O",        "note": "Proper capitalisation"},
            {"wrong": "object oriented", "correct": "object-oriented", "note": "Hyphenated adjective"},
            {"wrong": "data base", "correct": "database",  "note": "One word"},
            {"wrong": "pseudo-code", "correct": "pseudocode", "note": "One word"},
        ],
    )

    @property
    def config(self) -> DomainConfig:
        return self._cfg
