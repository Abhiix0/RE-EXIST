"""Unit tests for BEFORELIFE integration with shared repository and package intelligence."""

from __future__ import annotations

import httpx
import pytest

from reexist.beforelife.intelligence import BeforelifeIntelligenceGateway
from reexist.intelligence.github import GitHubClient, GitHubConfig
from reexist.intelligence.pypi import PyPIClient, PyPIConfig


@pytest.mark.unit
async def test_beforelife_gateway_reuses_github_and_pypi_clients() -> None:
    """BeforelifeIntelligenceGateway queries shared GitHub and PyPI clients cleanly."""

    def gh_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/search/issues":
            return httpx.Response(
                200,
                json={
                    "total_count": 1,
                    "incomplete_results": False,
                    "items": [
                        {
                            "id": 101,
                            "number": 12,
                            "title": "Lockfile parity broken on Windows",
                            "state": "open",
                            "html_url": "https://github.com/org/tool/issues/12",
                            "repository_url": "https://api.github.com/repos/org/tool",
                            "comments": 4,
                            "created_at": "2026-11-01T10:00:00Z",
                            "updated_at": "2026-12-01T10:00:00Z",
                            "body": "Fails when paths contain spaces.",
                        }
                    ],
                },
            )
        if request.url.path == "/search/repositories":
            return httpx.Response(
                200,
                json={
                    "total_count": 1,
                    "incomplete_results": False,
                    "items": [
                        {
                            "id": 202,
                            "name": "tool",
                            "full_name": "org/tool",
                            "owner": {"login": "org", "id": 1},
                            "html_url": "https://github.com/org/tool",
                            "description": "Existing CLI tool",
                            "language": "Python",
                            "stargazers_count": 150,
                            "forks_count": 10,
                            "open_issues_count": 5,
                            "pushed_at": "2026-12-01T10:00:00Z",
                            "created_at": "2025-01-01T10:00:00Z",
                            "updated_at": "2026-12-01T10:00:00Z",
                            "default_branch": "main",
                        }
                    ],
                },
            )
        return httpx.Response(404)

    def pypi_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/pypi/httpx/json":
            return httpx.Response(
                200,
                json={
                    "info": {
                        "name": "httpx",
                        "version": "0.29.0",
                        "summary": "Async HTTP client",
                        "license": "BSD-3-Clause",
                        "requires_python": ">=3.9",
                    },
                    "releases": {"0.29.0": [{"upload_time_iso_8601": "2026-10-01T00:00:00Z"}]},
                },
            )
        return httpx.Response(404)

    async with (
        GitHubClient(GitHubConfig(), http_transport=httpx.MockTransport(gh_handler)) as gh,
        PyPIClient(PyPIConfig(), http_transport=httpx.MockTransport(pypi_handler)) as pypi,
    ):
        gateway = BeforelifeIntelligenceGateway(github_client=gh, pypi_client=pypi)

        issues = await gateway.search_issues("lockfile parity", language="python")
        assert len(issues.items) == 1
        assert issues.items[0].repository == "org/tool"

        repos, repo_errs = await gateway.search_repositories("lockfile parity", language="python")
        assert repo_errs == []
        assert repos is not None
        assert repos.items[0].full_name == "org/tool"

        pkg, pkg_errs = await gateway.get_pypi_package("httpx")
        assert pkg_errs == []
        assert pkg is not None
        assert pkg.name == "httpx"

        disc = await gateway.list_discussions("org/tool")
        assert disc.availability == "unavailable"
