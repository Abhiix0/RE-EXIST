"""Unit tests for AFTERLIFE normalized dependency inventory."""

import pytest

from reexist.afterlife.archaeology import parse_manifest_file
from reexist.afterlife.dependencies import build_dependency_inventory


@pytest.mark.unit
def test_build_dependency_inventory_preserves_ranges_without_inventing_versions() -> None:
    """Version ranges keep resolved_version=None unless lockfile or exact == pin exists."""
    pyproject = parse_manifest_file(
        "pyproject.toml",
        '[project]\nname="app"\ndependencies=["httpx>=0.28", "click==8.1.7", "pytest==8.*"]\n',
    )
    uv_lock = parse_manifest_file(
        "uv.lock",
        '[[package]]\nname="httpx"\nversion="0.29.0"\n',
    )
    reqs = parse_manifest_file("requirements.txt", "pydantic>=2.0,<3.0\n")

    inv = build_dependency_inventory([pyproject, uv_lock, reqs])
    by_name = {e.normalized_name: e for e in inv.entries}

    assert by_name["httpx"].resolved_version == "0.29.0"
    assert by_name["httpx"].version_source == "lockfile"
    assert by_name["click"].resolved_version == "8.1.7"
    assert by_name["click"].version_source == "declared_pin"
    assert by_name["pytest"].resolved_version is None
    assert by_name["pydantic"].resolved_version is None
    assert by_name["pydantic"].version_spec == ">=2.0,<3.0"
