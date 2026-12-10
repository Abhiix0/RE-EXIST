"""Unit tests for AFTERLIFE bounded static inspection planner."""

import pytest

from reexist.afterlife.archaeology import StaticInspectionBudget, plan_static_inspection
from reexist.intelligence.github import GitHubTree


@pytest.mark.unit
def test_plan_static_inspection_prioritizes_manifests_and_enforces_budgets() -> None:
    """Planner pins commit SHA, prioritizes README/manifests/CI, and bounds files/bytes."""
    tree = GitHubTree.model_validate(
        {
            "sha": "abcdef1234567",
            "truncated": False,
            "tree": [
                {
                    "path": "tests/test_app.py",
                    "mode": "100644",
                    "type": "blob",
                    "sha": "1111111",
                    "size": 100,
                },
                {
                    "path": "src/pkg/core.py",
                    "mode": "100644",
                    "type": "blob",
                    "sha": "2222222",
                    "size": 200,
                },
                {
                    "path": "pyproject.toml",
                    "mode": "100644",
                    "type": "blob",
                    "sha": "3333333",
                    "size": 150,
                },
                {
                    "path": "README.md",
                    "mode": "100644",
                    "type": "blob",
                    "sha": "4444444",
                    "size": 100,
                },
                {
                    "path": ".github/workflows/ci.yml",
                    "mode": "100644",
                    "type": "blob",
                    "sha": "5555555",
                    "size": 100,
                },
                {"path": "docs/link", "mode": "120000", "type": "blob", "sha": "6666666"},
            ],
        }
    )

    plan = plan_static_inspection(
        tree,
        repository="org/repo",
        budget=StaticInspectionBudget(max_files=3, max_total_bytes=10_000),
    )
    assert plan.commit_sha == "abcdef1234567"
    assert plan.prioritized_paths == ["README.md", "pyproject.toml", ".github/workflows/ci.yml"]
    assert "src/pkg/core.py" in plan.skipped_paths
    assert "docs/link" not in plan.prioritized_paths
