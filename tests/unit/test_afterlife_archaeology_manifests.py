"""Unit tests for safe Python manifest and lockfile parsing."""

import pytest

from reexist.afterlife.archaeology import parse_manifest_file


@pytest.mark.unit
def test_parse_pyproject_requirements_and_uv_lock() -> None:
    """Parses pyproject.toml, requirements.txt, and uv.lock safely."""
    pyproject = parse_manifest_file(
        "pyproject.toml",
        '[project]\nname = "demo"\nrequires-python = ">=3.12"\n'
        'dependencies = ["httpx>=0.28", "pydantic>=2.10"]\n'
        '[project.scripts]\ndemo = "demo.cli:main"\n',
    )
    assert pyproject.package_name == "demo"
    assert pyproject.requires_python == ">=3.12"
    assert pyproject.dependencies == ["httpx>=0.28", "pydantic>=2.10"]
    assert pyproject.entry_points == {"demo": "demo.cli:main"}
    assert pyproject.is_dynamic_incomplete is False

    reqs = parse_manifest_file(
        "requirements.txt",
        "# comment\nrequests==2.31.0 # inline\n-e .\n",
    )
    assert reqs.dependencies == ["requests==2.31.0"]
    assert reqs.warnings

    lock = parse_manifest_file(
        "uv.lock",
        '[[package]]\nname = "httpx"\nversion = "0.29.0"\n',
    )
    assert lock.resolved_packages == {"httpx": "0.29.0"}


@pytest.mark.unit
def test_setup_py_is_never_executed_and_marked_incomplete() -> None:
    """Dynamic setup.py is parsed via AST literals only and flagged incomplete."""
    parsed = parse_manifest_file(
        "setup.py",
        'import os\nos.system("echo pwned")\n'
        "from setuptools import setup\n"
        'setup(name="legacy-pkg", install_requires=["click>=7.0"])\n',
    )
    assert parsed.is_dynamic_incomplete is True
    assert parsed.package_name == "legacy-pkg"
    assert parsed.dependencies == ["click>=7.0"]
