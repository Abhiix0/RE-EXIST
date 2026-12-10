"""Unit tests for the read-only OSV vulnerability provider."""

import httpx
import pytest

from reexist.intelligence.osv import OSVBudgetExhaustedError, OSVClient, OSVConfig


async def _noop_sleep(_: float) -> None:
    return None


@pytest.mark.unit
async def test_osv_client_queries_vulnerabilities_and_retries_5xx() -> None:
    """OSVClient parses advisories with fixed versions and retries transient 5xx."""
    attempts = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        assert request.url.path == "/v1/query"
        if attempts == 1:
            return httpx.Response(503, json={"message": "unavailable"})
        return httpx.Response(
            200,
            json={
                "vulns": [
                    {
                        "id": "GHSA-abcd-1234",
                        "summary": "Example vulnerability",
                        "aliases": ["CVE-2025-0001"],
                        "published": "2025-01-01T00:00:00Z",
                        "affected": [
                            {
                                "package": {"ecosystem": "PyPI", "name": "requests"},
                                "ranges": [{"events": [{"introduced": "0"}, {"fixed": "2.32.0"}]}],
                            }
                        ],
                    }
                ]
            },
        )

    config = OSVConfig(max_retries=1, request_budget=3)
    async with OSVClient(
        config,
        http_transport=httpx.MockTransport(handler),
        sleep_fn=_noop_sleep,
    ) as client:
        res = await client.query_package("requests", version="2.31.0")
        assert len(res.vulnerabilities) == 1
        assert res.vulnerabilities[0].id == "GHSA-abcd-1234"
        assert res.vulnerabilities[0].fixed_versions == ["2.32.0"]

        # Budget is 3, 2 used so far; 1 more succeeds, then next exhausts budget.
        await client.query_package("httpx", version="0.28.0")
        with pytest.raises(OSVBudgetExhaustedError):
            await client.query_package("pydantic", version="2.10.0")
