from .base_domain import BaseDomain, DomainConfig


class LeanSixSigmaDomain(BaseDomain):
    _cfg = DomainConfig(
        key="lean_six_sigma",
        display_name="Lean Six Sigma",
        description="DMAIC, DMADV, Lean principles, statistical tools, process excellence.",
        icon="🎯",
        course_levels=["White Belt", "Yellow Belt", "Green Belt", "Black Belt", "Master Black Belt"],
        standard_modules=[
            "Lean Principles & Waste Elimination (8 Wastes)",
            "DMAIC Methodology",
            "DMADV / Design for Six Sigma",
            "Process Mapping & Value Stream Mapping",
            "Basic Statistics for Six Sigma",
            "Measurement System Analysis (MSA/Gauge R&R)",
            "Statistical Process Control (SPC & Control Charts)",
            "Design of Experiments (DOE)",
            "Kaizen Events & Rapid Improvement",
            "5S Workplace Organisation",
            "Total Productive Maintenance (TPM)",
            "Hypothesis Testing",
            "Minitab for Six Sigma",
            "Project Management for LSS",
        ],
        key_competencies=[
            "DMAIC project leadership and tollgate reviews",
            "Statistical analysis using Minitab or R",
            "Control chart interpretation (Shewhart, CUSUM, EWMA)",
            "Value stream mapping and takt time calculation",
            "Design of Experiments (full factorial, fractional factorial)",
        ],
        certification_frameworks=[
            "ASQ Certified Six Sigma Black Belt (CSSBB)",
            "ASQ Certified Six Sigma Green Belt (CSSGB)",
            "IASSC Lean Six Sigma",
            "PMP (complementary to LSS project management)",
        ],
        reference_standards=[
            "ASQ Body of Knowledge – CSSBB",
            "AIAG MSA (Measurement Systems Analysis) Manual 4th Ed.",
            "ISO 13053 – Quantitative Methods in Process Improvement",
            "AIAG SPC Manual 2nd Ed.",
        ],
        seed_urls=[
            "https://asq.org/quality-resources/six-sigma",
            "https://www.isixsigma.com/",
            "https://www.lean.org/",
            "https://en.wikipedia.org/wiki/Lean_Six_Sigma",
        ],
        glossary={
            "DMAIC": "Define, Measure, Analyse, Improve, Control – the Six Sigma improvement cycle.",
            "DMADV": "Define, Measure, Analyse, Design, Verify – used for new product/process design.",
            "CTQ": "Critical to Quality – key measurable characteristic from the customer's perspective.",
            "DPMO": "Defects Per Million Opportunities – process sigma level metric.",
            "Cpk": "Process Capability Index – measures how centred and spread the process is.",
            "VSM": "Value Stream Map – visual diagram of material and information flow.",
            "Kaizen": "Japanese for 'continuous improvement' – small, incremental improvements.",
            "Poka-yoke": "Mistake-proofing device or procedure.",
            "Takt time": "Available production time divided by customer demand rate.",
            "Gauge R&R": "Gauge Repeatability and Reproducibility – MSA technique.",
        },
        ai_system_prompt=(
            "You are an ASQ-certified Master Black Belt and Lean Six Sigma practitioner. "
            "Follow DMAIC/DMADV frameworks precisely. Use ASQ Body of Knowledge terminology. "
            "Reference the AIAG MSA Manual for measurement systems content. "
            "Include Minitab output examples where relevant. "
            "Express statistical results correctly: p-values, confidence intervals, effect sizes. "
            "Tie every tool back to the DMAIC phase it belongs to."
        ),
        domain_term_rules=[
            {"wrong": "six sigma belt", "correct": "Six Sigma Black Belt (SSBB)",
             "note": "Specify belt level"},
            {"wrong": "dmaic phases", "correct": "DMAIC phases (Define, Measure, Analyse, Improve, Control)",
             "note": "Spell out on first use"},
            {"wrong": "control chart", "correct": "Statistical Process Control (SPC) chart",
             "note": "Use full name first"},
            {"wrong": "cpk value", "correct": "process capability index (Cpk)",
             "note": "Use full term"},
        ],
    )

    @property
    def config(self) -> DomainConfig:
        return self._cfg
