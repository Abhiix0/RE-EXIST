"""Standalone evaluation suite for BEFORELIFE across positive, negative, and partial cases."""

from __future__ import annotations

from datetime import UTC, datetime

import httpx
import pytest

from reexist.beforelife import BeforelifePipeline
from reexist.beforelife.adversarial import AdversarialValidator
from reexist.beforelife.discovery import BeforelifeDiscoveryService, HackerNewsForumAdapter
from reexist.beforelife.intelligence import BeforelifeIntelligenceGateway
from reexist.beforelife.solutions import SolutionDiscoveryService
from reexist.intelligence.github import GitHubClient, GitHubConfig
from reexist.models import (
    ConfidenceLevel,
    FeasibilityStatus,
    InvestigationBudget,
    InvestigationMode,
    InvestigationRequest,
    InvestigationStatus,
    UnifiedVerdict,
)
from reexist.tools.budget import RequestBudgetTracker
from reexist.tools.http import SharedHttpTransport
from reexist.tools.research import DDGSWebSearchProvider, SearchRequest


def _eval_request(objective: str, *, allow_paid: bool = False) -> InvestigationRequest:
    return InvestigationRequest(
        mode=InvestigationMode.BEFORELIFE,
        objective=objective,
        languages=["python"],
        budget=InvestigationBudget(max_requests=20, allow_paid_providers=allow_paid),
    )


@pytest.mark.evaluation
async def test_beforelife_evaluation_weak_demand_and_adequate_solution() -> None:
    """Weak single-source demand yields INVESTIGATE; adequate active solution yields PASS."""

    def weak_hn(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "hits": [
                    {
                        "objectID": "1",
                        "title": "Niche terminal color tweak",
                        "story_text": "Minor personal preference.",
                        "author": "solo",
                        "points": 2,
                        "num_comments": 0,
                        "created_at_i": int(datetime(2026, 11, 1, tzinfo=UTC).timestamp()),
                    }
                ]
            },
        )

    tracker = RequestBudgetTracker(max_requests=10)
    async with SharedHttpTransport(
        http_transport=httpx.MockTransport(weak_hn), budget_tracker=tracker
    ) as http:
        pipeline = BeforelifePipeline(
            discovery=BeforelifeDiscoveryService(hackernews=HackerNewsForumAdapter(http)),
            solution_discovery=SolutionDiscoveryService(),
        )
        weak_res = await pipeline.investigate(_eval_request("Niche terminal color tweak"))

    assert weak_res.verdict == UnifiedVerdict.INVESTIGATE
    assert weak_res.confidence == ConfidenceLevel.LOW

    # Adequate existing active open-source alternative -> PASS
    def adequate_gh(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/search/repositories":
            return httpx.Response(
                200,
                json={
                    "total_count": 1,
                    "incomplete_results": False,
                    "items": [
                        {
                            "id": 99,
                            "name": "existing-parity",
                            "full_name": "org/existing-parity",
                            "owner": {"login": "org", "id": 1},
                            "html_url": "https://github.com/org/existing-parity",
                            "description": "Active CLI for lockfile parity",
                            "language": "Python",
                            "stargazers_count": 900,
                            "forks_count": 50,
                            "open_issues_count": 5,
                            "archived": False,
                            "pushed_at": datetime.now(UTC).isoformat(),
                            "created_at": "2025-01-01T00:00:00Z",
                            "updated_at": datetime.now(UTC).isoformat(),
                            "default_branch": "main",
                        }
                    ],
                },
            )
        return httpx.Response(
            200,
            json={
                "total_count": 1,
                "incomplete_results": False,
                "items": [
                    {
                        "id": 1,
                        "number": 1,
                        "title": "Lockfile parity issue",
                        "body": "Lockfile parity drifts in CI.",
                        "state": "open",
                        "created_at": "2026-11-20T00:00:00Z",
                        "updated_at": "2026-12-01T00:00:00Z",
                        "repository_url": "https://api.github.com/repos/org/a",
                        "html_url": "https://github.com/org/a/issues/1",
                        "comments": 2,
                    }
                ],
            },
        )

    async with GitHubClient(GitHubConfig(), http_transport=httpx.MockTransport(adequate_gh)) as gh:
        gw = BeforelifeIntelligenceGateway(github_client=gh)
        sol_pipeline = BeforelifePipeline(
            discovery=BeforelifeDiscoveryService(intelligence=gw),
            solution_discovery=SolutionDiscoveryService(intelligence=gw),
        )
        pass_res = await sol_pipeline.investigate(_eval_request("Lockfile parity"))

    assert pass_res.verdict == UnifiedVerdict.PASS
    assert pass_res.beforelife_assessment is not None
    assert pass_res.beforelife_assessment.mvp_plan is None


@pytest.mark.evaluation
async def test_beforelife_evaluation_infeasible_and_contradictory_cases() -> None:
    """Infeasible paid-infra scope -> PASS; contradictory evidence lowers confidence."""

    def contradictory_web(req: SearchRequest) -> list[dict[str, object]]:
        return [
            {
                "title": "Already solved by built-in standard library",
                "href": "https://docs.python.org/3/",
                "body": "Native built-in support already solved this.",
            }
        ]

    def hn_paid(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "hits": [
                    {
                        "objectID": "2",
                        "title": "Distributed GPU cluster via paid API",
                        "story_text": "Requires paid API to run distributed GPU cluster.",
                        "author": "u1",
                        "points": 10,
                        "num_comments": 2,
                        "created_at_i": int(datetime(2026, 11, 20, tzinfo=UTC).timestamp()),
                    }
                ]
            },
        )

    tracker = RequestBudgetTracker(max_requests=10)
    async with SharedHttpTransport(
        http_transport=httpx.MockTransport(hn_paid), budget_tracker=tracker
    ) as http:
        pipeline = BeforelifePipeline(
            discovery=BeforelifeDiscoveryService(hackernews=HackerNewsForumAdapter(http)),
            solution_discovery=SolutionDiscoveryService(),
            adversarial_validator=AdversarialValidator(
                web_search=DDGSWebSearchProvider(
                    budget_tracker=tracker, search_fn=contradictory_web
                )
            ),
        )
        res = await pipeline.investigate(
            _eval_request("Distributed GPU cluster via paid API", allow_paid=False)
        )

    assert res.status == InvestigationStatus.COMPLETED
    assert res.verdict == UnifiedVerdict.PASS
    assert res.feasibility is not None
    assert res.feasibility.status == FeasibilityStatus.INFEASIBLE
    assert any(ev.is_contradictory for ev in res.evidence)
