"""Unit tests for BEFORELIFE existing solution discovery and normalization."""

from __future__ import annotations

from datetime import UTC, datetime

import httpx
import pytest

from reexist.beforelife.intelligence import BeforelifeIntelligenceGateway
from reexist.beforelife.solutions import SolutionDiscoveryService
from reexist.intelligence.github import GitHubClient, GitHubConfig
from reexist.intelligence.pypi import PyPIClient, PyPIConfig
from reexist.models import MaintenanceStatus, SolutionType
from reexist.tools.research import DDGSWebSearchProvider, SearchRequest


@pytest.mark.unit
async def test_solution_discovery_normalizes_github_pypi_and_web_alternatives() -> None:
    """SolutionDiscoveryService normalizes alternatives into AlternativeSolution."""

    def gh_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "total_count": 1,
                "incomplete_results": False,
                "items": [
                    {
                        "id": 10,
                        "name": "envcheck",
                        "full_name": "org/envcheck",
                        "owner": {"login": "org", "id": 1},
                        "html_url": "https://github.com/org/envcheck",
                        "description": "Archived CLI tool for lockfile checks",
                        "language": "Python",
                        "stargazers_count": 80,
                        "forks_count": 5,
                        "open_issues_count": 3,
                        "archived": True,
                        "pushed_at": "2023-01-01T00:00:00Z",
                        "created_at": "2021-01-01T00:00:00Z",
                        "updated_at": "2023-01-01T00:00:00Z",
                        "default_branch": "main",
                    }
                ],
            },
        )

    def pypi_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "info": {
                    "name": "lockguard",
                    "version": "1.2.0",
                    "summary": "Python library for lockfile checks",
                    "license": "MIT",
                    "requires_python": ">=3.11",
                },
                "releases": {"1.2.0": [{"upload_time_iso_8601": "2026-10-01T00:00:00Z"}]},
            },
        )

    def web_fn(req: SearchRequest) -> list[dict[str, object]]:
        return [
            {
                "title": "CloudEnv Pro",
                "href": "https://cloudenv.example.com",
                "body": "Commercial SaaS pricing starts at $29/month.",
            }
        ]

    async with (
        GitHubClient(GitHubConfig(), http_transport=httpx.MockTransport(gh_handler)) as gh,
        PyPIClient(PyPIConfig(), http_transport=httpx.MockTransport(pypi_handler)) as pypi,
    ):
        svc = SolutionDiscoveryService(
            intelligence=BeforelifeIntelligenceGateway(github_client=gh, pypi_client=pypi),
            web_search=DDGSWebSearchProvider(search_fn=web_fn),
        )
        res = await svc.discover(
            "lockfile check",
            investigation_id="inv-sol-1",
            language="python",
            candidate_packages=["lockguard"],
            reference_time=datetime(2026, 12, 10, tzinfo=UTC),
        )

    assert len(res.solutions) == 3
    by_name = {s.name: s for s in res.solutions}
    assert by_name["org/envcheck"].maintenance_status == MaintenanceStatus.ARCHIVED
    assert by_name["org/envcheck"].solution_type == SolutionType.CLI_TOOL
    assert by_name["lockguard"].solution_type == SolutionType.LIBRARY_OR_FRAMEWORK
    assert by_name["CloudEnv Pro"].solution_type == SolutionType.COMMERCIAL_SAAS
    assert len(res.evidence) == 3
