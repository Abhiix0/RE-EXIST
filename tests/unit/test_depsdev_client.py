"""Unit tests for the read-only deps.dev v3 ecosystem provider."""

import httpx
import pytest

from reexist.intelligence.depsdev import (
    DepsDevBudgetExhaustedError,
    DepsDevClient,
    DepsDevConfig,
    DepsDevNotFoundError,
)


@pytest.mark.unit
async def test_depsdev_client_retrieves_package_version_and_dependencies() -> None:
    """DepsDevClient parses package versions, licenses, advisories, and graph nodes."""

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path == "/v3/systems/pypi/packages/httpx":
            return httpx.Response(
                200,
                json={
                    "packageKey": {"system": "PYPI", "name": "httpx"},
                    "versions": [
                        {
                            "versionKey": {"system": "PYPI", "name": "httpx", "version": "0.29.0"},
                            "publishedAt": "2026-01-01T00:00:00Z",
                            "isDefault": True,
                        }
                    ],
                },
            )
        if path == "/v3/systems/pypi/packages/httpx/versions/0.29.0":
            return httpx.Response(
                200,
                json={
                    "versionKey": {"system": "PYPI", "name": "httpx", "version": "0.29.0"},
                    "licenses": ["BSD-3-Clause"],
                    "advisoryKeys": [{"id": "GHSA-1234"}],
                    "isDefault": True,
                },
            )
        if path == "/v3/systems/pypi/packages/httpx/versions/0.29.0:dependencies":
            return httpx.Response(
                200,
                json={
                    "nodes": [
                        {
                            "versionKey": {
                                "system": "PYPI",
                                "name": "httpcore",
                                "version": "1.0.9",
                            },
                            "relation": "DIRECT",
                        }
                    ]
                },
            )
        return httpx.Response(404)

    async with DepsDevClient(
        DepsDevConfig(request_budget=4),
        http_transport=httpx.MockTransport(handler),
    ) as client:
        pkg = await client.get_package("pypi", "httpx")
        ver = await client.get_version("pypi", "httpx", "0.29.0")
        deps = await client.get_dependencies("pypi", "httpx", "0.29.0")

        assert pkg.versions[0].version == "0.29.0"
        assert ver.licenses == ["BSD-3-Clause"]
        assert ver.advisory_ids == ["GHSA-1234"]
        assert deps[0].name == "httpcore"
        assert deps[0].relation == "DIRECT"

        with pytest.raises(DepsDevNotFoundError):
            await client.get_package("pypi", "missing")

        with pytest.raises(DepsDevBudgetExhaustedError):
            await client.get_package("pypi", "httpx")
