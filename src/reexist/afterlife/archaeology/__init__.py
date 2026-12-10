"""AFTERLIFE static technical archaeology package."""

from reexist.afterlife.archaeology.manifests import ParsedManifest, parse_manifest_file
from reexist.afterlife.archaeology.planner import (
    InspectionPlan,
    StaticInspectionBudget,
    plan_static_inspection,
)
from reexist.afterlife.archaeology.python_ast import (
    PythonFileAnalysis,
    analyze_python_source,
)
from reexist.afterlife.archaeology.structure import (
    RepositoryStructure,
    analyze_repository_structure,
)

__all__ = [
    "InspectionPlan",
    "ParsedManifest",
    "PythonFileAnalysis",
    "RepositoryStructure",
    "StaticInspectionBudget",
    "analyze_python_source",
    "analyze_repository_structure",
    "parse_manifest_file",
    "plan_static_inspection",
]
