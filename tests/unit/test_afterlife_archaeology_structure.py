"""Unit tests for AFTERLIFE repository structure analysis."""

import pytest

from reexist.afterlife.archaeology import analyze_repository_structure
from reexist.intelligence.github import GitHubTree


@pytest.mark.unit
def test_analyze_repository_structure_detects_src_layout_and_boundaries() -> None:
    """Detects src_layout, package roots, entry points, tests, CI, and vendored paths."""
    tree = GitHubTree.model_validate(
        {
            "sha": "1234567",
            "truncated": False,
            "tree": [
                {"path": "pyproject.toml", "mode": "100644", "type": "blob", "sha": "aaaaaaa"},
                {
                    "path": "src/mytool/__init__.py",
                    "mode": "100644",
                    "type": "blob",
                    "sha": "bbbbbbb",
                },
                {"path": "src/mytool/cli.py", "mode": "100644", "type": "blob", "sha": "ccccccc"},
                {"path": "tests/test_cli.py", "mode": "100644", "type": "blob", "sha": "ddddddd"},
                {
                    "path": ".github/workflows/ci.yml",
                    "mode": "100644",
                    "type": "blob",
                    "sha": "eeeeeee",
                },
                {"path": "vendor/old.py", "mode": "100644", "type": "blob", "sha": "fffffff"},
            ],
        }
    )

    structure = analyze_repository_structure(tree)
    assert structure.layout_style == "src_layout"
    assert structure.package_roots == ["src/mytool"]
    assert structure.entry_point_candidates == ["src/mytool/cli.py"]
    assert structure.test_directories == ["tests"]
    assert structure.ci_workflow_paths == [".github/workflows/ci.yml"]
    assert structure.manifest_paths == ["pyproject.toml"]
    assert structure.vendored_or_generated_paths == ["vendor/old.py"]
