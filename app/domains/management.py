from .base_domain import BaseDomain, DomainConfig


class ManagementDomain(BaseDomain):
    _cfg = DomainConfig(
        key="management",
        display_name="Management",
        description="Strategy, organisational behaviour, finance, operations, marketing, and leadership.",
        icon="📊",
        course_levels=["Foundation", "Undergraduate (BBA)", "MBA", "Executive"],
        standard_modules=[
            "Principles of Management",
            "Organisational Behaviour",
            "Strategic Management",
            "Financial Management & Accounting",
            "Marketing Management",
            "Operations Management",
            "Human Resource Management",
            "Business Analytics & Decision Making",
            "Leadership & Change Management",
            "Entrepreneurship & Innovation",
            "Supply Chain Management",
            "Corporate Governance & Ethics",
        ],
        key_competencies=[
            "Strategic analysis (SWOT, PESTLE, Porter's Five Forces)",
            "Financial statement analysis and ratio interpretation",
            "Operations research and process optimisation",
            "People management and team dynamics",
            "Data-driven decision making",
        ],
        certification_frameworks=[
            "MBA (Master of Business Administration)",
            "CFA (Chartered Financial Analyst)",
            "SHRM-CP (Human Resources)",
            "CSCP (Supply Chain)",
        ],
        reference_standards=[
            "IFRS – International Financial Reporting Standards",
            "ISO 9001 – Quality Management",
            "GRI Standards – Sustainability Reporting",
            "COSO – Internal Control Framework",
        ],
        seed_urls=[
            "https://hbr.org/",
            "https://mitsloan.mit.edu/ideas-made-to-matter",
            "https://en.wikipedia.org/wiki/Management",
            "https://www.mckinsey.com/capabilities/strategy-and-corporate-finance/our-insights",
        ],
        glossary={
            "SWOT": "Strengths, Weaknesses, Opportunities, Threats – strategic analysis framework.",
            "PESTLE": "Political, Economic, Social, Technological, Legal, Environmental analysis.",
            "KPI": "Key Performance Indicator – quantifiable measure of goal achievement.",
            "ROI": "Return on Investment – (Net Gain / Cost) × 100%.",
            "OKR": "Objectives and Key Results – goal-setting framework.",
            "ERP": "Enterprise Resource Planning – integrated business process software.",
            "BCG Matrix": "Boston Consulting Group growth-share portfolio matrix.",
            "Balanced Scorecard": "Strategic planning framework across four perspectives.",
        },
        ai_system_prompt=(
            "You are a Harvard Business School professor and management consultant. "
            "Apply established frameworks (Porter, McKinsey 7S, Ansoff, Balanced Scorecard, OKR). "
            "Reference real-world case studies from Fortune 500 companies. "
            "Use evidence-based arguments citing HBR, MIT Sloan, and peer-reviewed journals. "
            "Balance quantitative analysis with qualitative insight. "
            "Follow IFRS for financial content and GRI for sustainability topics."
        ),
        domain_term_rules=[
            {"wrong": "human resource", "correct": "Human Resources (HR)",
             "note": "Use full term with abbreviation on first use"},
            {"wrong": "roi", "correct": "ROI", "note": "Capitalise"},
            {"wrong": "kpi", "correct": "KPI", "note": "Capitalise"},
            {"wrong": "erp",  "correct": "ERP",  "note": "Capitalise"},
        ],
    )

    @property
    def config(self) -> DomainConfig:
        return self._cfg
