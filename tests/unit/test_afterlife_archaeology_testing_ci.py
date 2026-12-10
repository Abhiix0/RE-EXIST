"""Unit tests for non-executing test and CI structure assessment."""

import pytest

from reexist.afterlife.archaeology import (
    analyze_repository_structure,
    assess_testing_and_ci,
)
from reexist.intelligence.github import GitHubTree


@pytest.mark.unit
def test_assess_testing_and_ci_distinguishes_presence_and_unknown_execution() -> None:
    """Extracts test framework, Python matrix, and release automation without running tests."""
    tree = GitHubTree.model_validate(
        {
            "sha": "1234567",
            "truncated": False,
            "tree": [
                {"path": "tests/test_core.py", "mode": "100644", "type": "blob", "sha": "aaaaaaa"},
                {
                    "path": ".github/workflows/ci.yml",
                    "mode": "100644",
                    "type": "blob",
                    "sha": "bbbbbbb",
                },
            ],
        }
    )
    structure = analyze_repository_structure(tree)
    assessment = assess_testing_and_ci(
        structure,
        tree=tree,
        manifest_texts={"pyproject.toml": '[dependency-groups]\ndev = ["pytest>=8.0"]\n'},
        workflow_texts={
            ".github/workflows/ci.yml": (
                "strategy:\n  matrix:\n    python-version: ['3.11', '3.12']\nrun: uv run pytest\n"
            )
        },
    )
    assert assessment.tests_presence == "present"
    assert assessment.test_files_count == 1
    assert assessment.test_framework_declared == "pytest"
    assert assessment.test_execution_status == "unknown"
    assert assessment.ci_presence == "present"
    assert assessment.ci_execution_status == "unknown"
    assert assessment.declared_python_versions == ["3.11", "3.12"]
