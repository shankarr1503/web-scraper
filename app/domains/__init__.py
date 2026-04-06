"""Domain definitions for all supported ed-tech disciplines."""
from .computer_science      import ComputerScienceDomain
from .mechanical_engineering import MechanicalEngineeringDomain
from .electrical_engineering import ElectricalEngineeringDomain
from .management             import ManagementDomain
from .lean_six_sigma         import LeanSixSigmaDomain
from .pmp                    import PMPDomain

DOMAIN_REGISTRY: dict = {
    "computer_science":       ComputerScienceDomain(),
    "mechanical_engineering": MechanicalEngineeringDomain(),
    "electrical_engineering": ElectricalEngineeringDomain(),
    "management":             ManagementDomain(),
    "lean_six_sigma":         LeanSixSigmaDomain(),
    "pmp":                    PMPDomain(),
}

DOMAIN_DISPLAY_NAMES: dict = {
    "computer_science":       "Computer Science",
    "mechanical_engineering": "Mechanical Engineering",
    "electrical_engineering": "Electrical Engineering",
    "management":             "Management",
    "lean_six_sigma":         "Lean Six Sigma",
    "pmp":                    "Project Management (PMP)",
}


def get_domain(key: str):
    """Return the domain object for a given key, defaulting to CS."""
    return DOMAIN_REGISTRY.get(key, DOMAIN_REGISTRY["computer_science"])
