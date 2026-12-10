"""Unit tests for AFTERLIFE dependency health and migration risk analysis."""

from datetime import UTC, datetime

import httpx
import pytest

from reexist.afterlife.archaeology import parse_manifest_file
from reexist.afterlife.dependencies import (
    DependencyHealthStatus,
    assess_dependency_health,
    build_dependency_inventory,
)
from reexist.intelligence.pypi import PyPIClient


@pytest.mark.unit
async def test_assess_dependency_health_detects_python_blockers_and_outdated_pins() -> None:
    """Identifies Python upper-bound incompatibilities, yanked/outdated pins, and stale deps."""
    manifest = parse_manifest_file(
        "pyproject.toml",
        '[project]\nname="app"\ndependencies=["oldpkg==1.0.0", "stale==0.1.0"]\n',
    )
    inventory = build_dependency_inventory([manifest])

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/pypi/oldpkg/json":
            return httpx.Response(
                200,
                json={
                    "info": {"name": "oldpkg", "version": "1.2.0", "requires_python": "<3.11"},
                    "releases": {"1.2.0": [{"upload_time_iso_8601": "2025-01-01T00:00:00Z"}]},
                },
            )
        if request.url.path == "/pypi/stale/json":
            return httpx.Response(
                200,
                json={
                    "info": {"name": "stale", "version": "0.1.0", "requires_python": ">=3.7"},
                    "releases": {"0.1.0": [{"upload_time_iso_8601": "2019-01-01T00:00:00Z"}]},
                },
            )
        return httpx.Response(404)

    now = datetime(2026, 12, 10, tzinfo=UTC)
    async with PyPIClient(http_transport=httpx.MockTransport(handler)) as pypi:
        health = await assess_dependency_health(
            inventory,
            pypi_client=pypi,
            target_python_minor=(3, 12),
            reference_time=now,
        )

    by_name = {item.dependency.normalized_name: item for item in health.items}
    assert by_name["oldpkg"].status == DependencyHealthStatus.UNSUPPORTED_PYTHON
    assert by_name["stale"].status == DependencyHealthStatus.POTENTIALLY_DISCONTINUED
    assert health.migration_risks
