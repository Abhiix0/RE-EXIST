"""Unit tests for AFTERLIFE evidence-backed modernization roadmap builder."""

import pytest

from reexist.afterlife.archaeology import (
    ParsedManifest,
    PythonFileAnalysis,
    TechnicalArchaeologyAssessment,
)
from reexist.afterlife.archaeology import (
    TestAndCIAssessment as RepositoryTestAndCIAssessment,
)
from reexist.afterlife.recovery import ModernizationCategory, build_modernization_roadmap


@pytest.mark.unit
def test_build_modernization_roadmap_generates_prioritized_tasks() -> None:
    """Generates packaging, runtime, and CI tasks from concrete technical findings."""
    arch = TechnicalArchaeologyAssessment(
        repository="org/legacy",
        manifests=[
            ParsedManifest(file_path="setup.py", format="setup.py", is_dynamic_incomplete=True)
        ],
        python_files=[
            PythonFileAnalysis(
                file_path="legacy.py",
                obsolete_constructs=["Uses removed/deprecated stdlib 'imp' module."],
            )
        ],
        testing_ci=RepositoryTestAndCIAssessment(
            tests_presence="absent_in_scope",
            ci_presence="absent_in_scope",
        ),
    )

    tasks = build_modernization_roadmap(archaeology=arch)
    categories = {t.category for t in tasks}
    assert ModernizationCategory.PACKAGING_MODERNIZATION in categories
    assert ModernizationCategory.RUNTIME_MODERNIZATION in categories
    assert ModernizationCategory.TEST_RESTORATION in categories
    assert ModernizationCategory.CI_RESTORATION in categories
