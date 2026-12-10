"""Unit tests for AFTERLIFE repository candidate collection."""

import httpx
import pytest

from reexist.afterlife.discovery import (
    DiscoveryRequest,
    SearchStrategy,
    SearchStrategyKind,
    collect_candidates,
)
from reexist.intelligence.github import GitHubClient, GitHubConfig


def _repo(repo_id: int, full_name: str) -> dict[str, object]:
    owner, name = full_name.split("/")
    return {
        "id": repo_id,
        "name": name,
        "full_name": full_name,
        "owner": {"login": owner},
        "html_url": f"https://github.com/{full_name}",
        "language": "Python",
        "default_branch": "main",
        "created_at": "2020-01-01T00:00:00Z",
        "updated_at": "2024-01-01T00:00:00Z",
        "pushed_at": "2023-01-01T00:00:00Z",
    }


@pytest.mark.unit
async def test_collect_candidates_deduplicates_and_detects_incomplete_and_cap() -> None:
    """Collector deduplicates by repo ID, merges provenance, and records search limits."""

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/repos/org/alpha":
            return httpx.Response(200, json=_repo(1, "org/alpha"))
        if request.url.path == "/search/repositories":
            return httpx.Response(
                200,
                json={
                    "total_count": 1500,
                    "incomplete_results": True,
                    "items": [_repo(1, "org/alpha"), _repo(2, "org/beta")],
                },
            )
        return httpx.Response(404)

    req = DiscoveryRequest(
        investigation_id="inv-col-01",
        objective="Discover Python tools",
        target_repositories=["org/alpha"],
    )
    strategies = [
        SearchStrategy(
            name="domain_keywords",
            kind=SearchStrategyKind.DOMAIN_KEYWORDS,
            query="python cli",
            rationale="Test search",
        )
    ]

    async with GitHubClient(http_transport=httpx.MockTransport(handler)) as client:
        candidates, diag, errors, _unknowns = await collect_candidates(client, req, strategies)

    assert errors == []
    assert diag.total_raw_candidates == 3
    assert diag.deduplicated_candidates == 2
    assert diag.search_cap_hit is True
    assert diag.incomplete_searches == ["domain_keywords"]

    alpha = next(c for c in candidates if c.repository.id == 1)
    assert len(alpha.provenance) == 2
    assert {p.strategy_name for p in alpha.provenance} == {
        "explicit_repository",
        "domain_keywords",
    }


@pytest.mark.unit
async def test_collect_candidates_preserves_partial_results_on_failure() -> None:
    """Recoverable errors in one strategy preserve candidates from prior calls."""

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/repos/org/alpha":
            return httpx.Response(200, json=_repo(1, "org/alpha"))
        return httpx.Response(503, json={"message": "down"})

    req = DiscoveryRequest(
        investigation_id="inv-col-02",
        objective="Discover Python tools",
        target_repositories=["org/alpha"],
    )
    strategies = [
        SearchStrategy(
            name="domain_keywords",
            kind=SearchStrategyKind.DOMAIN_KEYWORDS,
            query="python",
            rationale="Test failure",
        )
    ]

    async with GitHubClient(
        GitHubConfig(max_retries=0),
        http_transport=httpx.MockTransport(handler),
    ) as client:
        candidates, _diag, errors, unknowns = await collect_candidates(client, req, strategies)

    assert len(candidates) == 1
    assert len(errors) == 1
    assert unknowns
