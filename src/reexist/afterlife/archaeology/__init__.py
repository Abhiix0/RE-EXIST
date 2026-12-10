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
from reexist.afterlife.archaeology.service import (
    TechnicalArchaeologyAssessment,
    TechnicalArchaeologyService,
)
from reexist.afterlife.archaeology.structure import (
    RepositoryStructure,
    analyze_repository_structure,
)
from reexist.afterlife.archaeology.testing_ci import (
    TestAndCIAssessment,
    assess_testing_and_ci,
)

__all__ = [
    "InspectionPlan",
    "ParsedManifest",
    "PythonFileAnalysis",
    "RepositoryStructure",
    "StaticInspectionBudget",
    "TechnicalArchaeologyAssessment",
    "TechnicalArchaeologyService",
    "TestAndCIAssessment",
    "analyze_python_source",
    "analyze_repository_structure",
    "assess_testing_and_ci",
    "parse_manifest_file",
    "plan_static_inspection",
]
