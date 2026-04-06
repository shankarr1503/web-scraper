from .base_domain import BaseDomain, DomainConfig


class MechanicalEngineeringDomain(BaseDomain):
    _cfg = DomainConfig(
        key="mechanical_engineering",
        display_name="Mechanical Engineering",
        description="Thermodynamics, fluid mechanics, materials, manufacturing, and machine design.",
        icon="⚙️",
        course_levels=["Foundation", "Undergraduate", "Postgraduate", "Professional"],
        standard_modules=[
            "Engineering Mathematics",
            "Engineering Mechanics (Statics & Dynamics)",
            "Thermodynamics",
            "Fluid Mechanics",
            "Strength of Materials",
            "Materials Science",
            "Manufacturing Processes",
            "Machine Design",
            "Heat Transfer",
            "Finite Element Analysis",
            "CAD/CAM",
            "Robotics & Automation",
        ],
        key_competencies=[
            "Stress analysis and failure theories",
            "Thermodynamic cycle analysis",
            "Fluid flow modelling",
            "GD&T and engineering drawing",
            "Finite element analysis",
        ],
        certification_frameworks=[
            "PE (Professional Engineer) License",
            "Certified Manufacturing Engineer (CMfgE)",
            "Six Sigma Green/Black Belt",
            "Autodesk Certified Professional",
        ],
        reference_standards=[
            "ASME Y14.5 – GD&T",
            "ASTM International material standards",
            "ISO GPS (Geometric Product Specifications)",
            "ASME Boiler and Pressure Vessel Code",
        ],
        seed_urls=[
            "https://ocw.mit.edu/courses/mechanical-engineering/",
            "https://en.wikipedia.org/wiki/Mechanical_engineering",
            "https://www.engineeringtoolbox.com/",
            "https://www.asme.org/topics-resources/content/",
        ],
        glossary={
            "FEA": "Finite Element Analysis – numerical method for stress/thermal simulation.",
            "GD&T": "Geometric Dimensioning and Tolerancing – standardised engineering drawing language.",
            "Fatigue": "Progressive structural damage under cyclic loading.",
            "Reynolds number": "Dimensionless quantity predicting flow regime (laminar vs turbulent).",
            "Creep": "Slow deformation of material under sustained stress at elevated temperature.",
            "CAD": "Computer-Aided Design – 3-D modelling software.",
            "CNC": "Computer Numerical Control – automated machine tool programming.",
        },
        ai_system_prompt=(
            "You are a licensed Professional Engineer and mechanical engineering professor. "
            "Follow ASME and ASTM standards. Use SI units by default; note imperial equivalents. "
            "Apply engineering notation for equations (F = ma, PV = nRT). "
            "Include safety factors and real-world failure-mode analysis in design problems. "
            "Reference ASME Boiler and Pressure Vessel Code where applicable."
        ),
        domain_term_rules=[
            {"wrong": "finite element method", "correct": "Finite Element Analysis (FEA)",
             "note": "Preferred industry term"},
            {"wrong": "stress risers", "correct": "stress concentrations",
             "note": "ASME preferred terminology"},
        ],
    )

    @property
    def config(self) -> DomainConfig:
        return self._cfg
