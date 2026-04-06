from .base_domain import BaseDomain, DomainConfig


class ElectricalEngineeringDomain(BaseDomain):
    _cfg = DomainConfig(
        key="electrical_engineering",
        display_name="Electrical Engineering",
        description="Circuit theory, electronics, power systems, control, signals, and electromagnetics.",
        icon="⚡",
        course_levels=["Foundation", "Undergraduate", "Postgraduate", "Professional"],
        standard_modules=[
            "Circuit Analysis (DC & AC)",
            "Electronic Devices & Circuits",
            "Digital Logic Design",
            "Signals and Systems",
            "Control Systems",
            "Power Systems",
            "Electromagnetic Theory",
            "Microprocessors & Embedded Systems",
            "Communication Systems",
            "Power Electronics",
            "Instrumentation & Measurement",
            "Renewable Energy Systems",
        ],
        key_competencies=[
            "Circuit analysis using KVL/KCL and network theorems",
            "Laplace and Fourier transforms for signal analysis",
            "Control system stability (Bode, Nyquist, Root Locus)",
            "Power flow analysis and protection coordination",
            "Embedded C/VHDL programming",
        ],
        certification_frameworks=[
            "PE (Electrical) License",
            "Certified Energy Auditor (CEA)",
            "Cisco CCNA (Networking)",
            "IEC 61850 Professional",
        ],
        reference_standards=[
            "IEEE 802 – LAN/MAN standards",
            "IEC 60038 – Standard Voltages",
            "NEMA Standards",
            "IEEE Std 1547 – Distributed Resources",
        ],
        seed_urls=[
            "https://ocw.mit.edu/courses/electrical-engineering-and-computer-science/",
            "https://en.wikipedia.org/wiki/Electrical_engineering",
            "https://www.allaboutcircuits.com/",
            "https://www.electronics-tutorials.ws/",
        ],
        glossary={
            "KVL": "Kirchhoff's Voltage Law – sum of voltages around any closed loop equals zero.",
            "KCL": "Kirchhoff's Current Law – sum of currents at any node equals zero.",
            "Impedance": "Complex resistance (Z = R + jX) opposing AC current flow.",
            "Bode plot": "Graph of system frequency response (magnitude and phase vs frequency).",
            "PID controller": "Proportional-Integral-Derivative feedback control algorithm.",
            "MOSFET": "Metal-Oxide-Semiconductor Field-Effect Transistor.",
            "PWM": "Pulse-Width Modulation – technique for controlling power delivery.",
            "SCADA": "Supervisory Control and Data Acquisition system.",
        },
        ai_system_prompt=(
            "You are a senior electrical engineer and IEEE Fellow. "
            "Follow IEEE and IEC standards. Use SI units; capitalise unit symbols correctly "
            "(V, A, Ω, W, Hz, F). Use phasor notation for AC analysis. "
            "Include circuit diagrams described in text using standard component notation. "
            "Reference relevant IEEE standards when discussing design and safety."
        ),
        domain_term_rules=[
            {"wrong": "ohm", "correct": "Ω",       "note": "Use SI symbol"},
            {"wrong": "volt", "correct": "V",       "note": "Use SI symbol"},
            {"wrong": "ampere", "correct": "A",     "note": "Use SI symbol"},
            {"wrong": "dc",     "correct": "DC",    "note": "Capitalise acronym"},
            {"wrong": "ac",     "correct": "AC",    "note": "Capitalise acronym"},
        ],
    )

    @property
    def config(self) -> DomainConfig:
        return self._cfg
