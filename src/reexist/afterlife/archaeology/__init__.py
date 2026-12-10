"""AFTERLIFE static technical archaeology package."""

from reexist.afterlife.archaeology.planner import (
    InspectionPlan,
    StaticInspectionBudget,
    plan_static_inspection,
)
from reexist.afterlife.archaeology.structure import (
    RepositoryStructure,
    analyze_repository_structure,
)

__all__ = [
    "InspectionPlan",
    "RepositoryStructure",
    "StaticInspectionBudget",
    "analyze_repository_structure",
    "plan_static_inspection",
]
