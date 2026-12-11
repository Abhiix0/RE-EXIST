"""Unit tests for BEFORELIFE multi-source discovery strategies."""

from __future__ import annotations

import httpx
import pytest

from reexist.beforelife.discovery import (
    BeforelifeDiscoveryService,
    DiscoveryStrategyKind,
    HackerNewsForumAdapter,
    StackExchangeForumAdapter,
)
from reexist.beforelife.intelligence import BeforelifeIntelligenceGateway
from reexist.intelligence.github import GitHubClient, GitHubConfig
from reexist.models import InvestigationBudget, InvestigationMode, InvestigationRequest
from reexist.tools.budget import RequestBudgetTracker
from reexist.tools.http import SharedHttpTransport
from reexist.tools.research import DDGSWebSearchProvider, SearchRequest


@pytest.mark.unit
async def test_multi_strategy_discovery_collects_and_shares_budget() -> None:
    """DiscoveryService queries GitHub, HN, StackExchange, and Web Search."""

    def gh_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "total_count": 1,
                "incomplete_results": False,
                "items": [
                    {
                        "id": 1,
                        "number": 10,
                        "title": "Need deterministic env check",
                        "body": "Manual workaround with bash script.",
                        "state": "open",
                        "created_at": "2026-11-01T00:00:00Z",
                        "updated_at": "2026-12-01T00:00:00Z",
                        "repository_url": "https://api.github.com/repos/org/tool",
                        "html_url": "https://github.com/org/tool/issues/10",
                        "comments": 2,
                    }
                ],
            },
        )

    def hn_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "hits": [
                    {
                        "objectID": "999",
                        "title": "Ask HN: How do you avoid Python env drift?",
                        "story_text": "We currently have to maintain 3 scripts.",
                        "author": "pg_fan",
                        "points": 55,
                        "num_comments": 20,
                        "created_at_i": 1764547200,
                    }
                ]
            },
        )

    sleeps: list[float] = []

    async def fake_sleep(delay: float) -> None:
        sleeps.append(delay)

    def se_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "backoff": 2,
                "items": [
                    {
                        "question_id": 777,
                        "title": "How to verify lockfile parity in CI?",
                        "link": "https://stackoverflow.com/questions/777",
                        "score": 12,
                        "answer_count": 1,
                        "creation_date": 1764547200,
                        "tags": ["python", "ci"],
                        "owner": {"display_name": "so_user"},
                    }
                ],
            },
        )

    def web_fn(req: SearchRequest) -> list[dict[str, object]]:
        return [
            {
                "title": "Blog: Env drift workaround",
                "href": "https://blog.example.com/env-drift",
                "body": "Developers lose hours debugging mismatch.",
            }
        ]

    tracker = RequestBudgetTracker(max_requests=20)
    async with (
        GitHubClient(GitHubConfig(), http_transport=httpx.MockTransport(gh_handler)) as gh,
        SharedHttpTransport(
            http_transport=httpx.MockTransport(hn_handler), budget_tracker=tracker
        ) as hn_http,
        SharedHttpTransport(
            http_transport=httpx.MockTransport(se_handler), budget_tracker=tracker
        ) as se_http,
    ):
        se_adapter = StackExchangeForumAdapter(se_http, sleep_fn=fake_sleep)
        service = BeforelifeDiscoveryService(
            intelligence=BeforelifeIntelligenceGateway(github_client=gh),
            hackernews=HackerNewsForumAdapter(hn_http),
            stackexchange=se_adapter,
            web_search=DDGSWebSearchProvider(budget_tracker=tracker, search_fn=web_fn),
        )
        req = InvestigationRequest(
            mode=InvestigationMode.BEFORELIFE,
            objective="Python environment drift",
            languages=["python"],
            budget=InvestigationBudget(max_requests=20, max_candidates=5),
        )
        batch = await service.discover(req)

    assert len(batch.candidates) == 6  # 3 GH strategies + HN + SE + Web
    strategies = {c.strategy for c in batch.candidates}
    assert DiscoveryStrategyKind.GITHUB_ISSUE in strategies
    assert DiscoveryStrategyKind.FEATURE_REQUEST in strategies
    assert DiscoveryStrategyKind.DOCUMENTATION_GAP in strategies
    assert DiscoveryStrategyKind.TECHNICAL_FORUM in strategies
    assert DiscoveryStrategyKind.WORKFLOW_FRUSTRATION in strategies
    assert sleeps == [2.0]
    assert tracker.requests_used == 3  # HN + SE + DDGS
    assert batch.partial_info.is_partial is False
