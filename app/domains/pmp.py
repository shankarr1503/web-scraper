from .base_domain import BaseDomain, DomainConfig


class PMPDomain(BaseDomain):
    _cfg = DomainConfig(
        key="pmp",
        display_name="Project Management (PMP)",
        description="PMBOK 7th Ed., Agile, hybrid frameworks, EVM, risk, procurement, and stakeholders.",
        icon="📋",
        course_levels=["CAPM", "PMP", "PMI-ACP (Agile)", "PgMP (Programme)", "PfMP (Portfolio)"],
        standard_modules=[
            "PMBOK 7 Performance Domains Overview",
            "Stakeholder Performance Domain",
            "Team Performance Domain",
            "Development Approach & Life Cycle",
            "Planning Performance Domain",
            "Project Work Performance Domain",
            "Delivery Performance Domain",
            "Measurement Performance Domain",
            "Uncertainty (Risk) Performance Domain",
            "Agile & Scrum for Project Managers",
            "Hybrid Approaches (Agile + Predictive)",
            "Earned Value Management (EVM)",
            "Procurement Management",
            "Communications Management",
            "Closing Projects and Lessons Learned",
        ],
        key_competencies=[
            "PMBOK 7 principles and performance domain application",
            "Agile, Scrum, Kanban facilitation",
            "Schedule development (CPM, PERT, precedence diagramming)",
            "Earned Value Management (SPI, CPI, EAC, VAC)",
            "Risk register development and response planning",
        ],
        certification_frameworks=[
            "PMI PMP (Project Management Professional)",
            "PMI CAPM (Certified Associate in PM)",
            "PMI-ACP (Agile Certified Practitioner)",
            "PRINCE2 Practitioner",
            "Scrum Alliance CSM",
        ],
        reference_standards=[
            "PMBOK Guide 7th Edition (PMI)",
            "PMI Agile Practice Guide",
            "ISO 21500 – Project Management",
            "PRINCE2 2017",
        ],
        seed_urls=[
            "https://www.pmi.org/learning/library",
            "https://www.projectmanagement.com/",
            "https://agilealliance.org/",
            "https://en.wikipedia.org/wiki/Project_management",
        ],
        glossary={
            "WBS": "Work Breakdown Structure – hierarchical decomposition of project scope.",
            "CPM": "Critical Path Method – identifies the longest path and minimum project duration.",
            "EVM": "Earned Value Management – integrates scope, schedule, and cost baselines.",
            "SPI": "Schedule Performance Index – EV / PV.",
            "CPI": "Cost Performance Index – EV / AC.",
            "EAC": "Estimate at Completion – projected total project cost.",
            "RACI": "Responsible, Accountable, Consulted, Informed – responsibility assignment matrix.",
            "RBS": "Risk Breakdown Structure – hierarchical representation of risk sources.",
            "Sprint": "Scrum time-boxed iteration (typically 2 weeks).",
            "Kanban": "Visual workflow management method using cards on a board.",
            "Definition of Done": "Scrum team's shared understanding of when work is complete.",
        },
        ai_system_prompt=(
            "You are a PMI-certified PMP and Agile coach with 15+ years of project delivery experience. "
            "Follow PMBOK 7th Edition terminology and the 12 PM Principles. "
            "Reference the PMI Agile Practice Guide for agile/hybrid content. "
            "Use correct EVM formulae and abbreviations (EV, PV, AC, SPI, CPI, EAC, BAC, VAC, TCPI). "
            "Align risk management content with PMI's probability/impact matrix approach. "
            "Note where PRINCE2 and ISO 21500 diverge from PMBOK."
        ),
        domain_term_rules=[
            {"wrong": "risk mitigation", "correct": "risk response (mitigate / avoid / transfer / accept)",
             "note": "PMBOK 7 uses 'risk response'; 'mitigation' is one strategy"},
            {"wrong": "project phases", "correct": "project life cycle phases",
             "note": "PMBOK terminology"},
            {"wrong": "project scope statement", "correct": "scope baseline",
             "note": "PMBOK 7 preferred term"},
            {"wrong": "gantt",  "correct": "Gantt chart",   "note": "Named after Henry Gantt"},
            {"wrong": "pmo",    "correct": "PMO",           "note": "Capitalise"},
        ],
    )

    @property
    def config(self) -> DomainConfig:
        return self._cfg
