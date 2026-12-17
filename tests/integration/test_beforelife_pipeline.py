"""Integration tests for BeforelifePipeline, SQLite persistence, and cancellation."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from functools import partial

import httpx
import pytest

from reexist.agent import AgentOrchestrator, ModelProviderConfig, ModelProviderKind
from reexist.beforelife import (
    BeforelifeInvestigationCancelled,
    BeforelifePipeline,
    open_beforelife_pipeline,
)
from reexist.beforelife.discovery import (
    BeforelifeDiscoveryService,
    HackerNewsForumAdapter,
)
from reexist.beforelife.intelligence import BeforelifeIntelligenceGateway
from reexist.beforelife.solutions import SolutionDiscoveryService
from reexist.dossiers import OpportunityDossier, assemble_dossier, render_json, render_markdown
from reexist.intelligence.github import GitHubClient, GitHubConfig
from reexist.memory import InvestigationRepository, SQLiteDatabase
from reexist.models import (
    InvestigationBudget,
    InvestigationMode,
    InvestigationRequest,
    InvestigationStatus,
    UnifiedVerdict,
)
from reexist.tools.budget import RequestBudgetTracker
from reexist.tools.http import SharedHttpTransport


@pytest.mark.integration
@pytest.mark.parametrize(("classify", "orchestrate"), [(False, False), (True, False), (True, True)])
async def test_beforelife_pipeline_end_to_end_and_sqlite_persistence(
    tmp_path, classify, orchestrate
) -> None:
    """BeforelifePipeline runs BL-01..BL-08 and persists InvestigationResult to SQLite."""

    model_calls = 0

    def unified_mock(request: httpx.Request) -> httpx.Response:
        nonlocal model_calls
        if request.url.host == "localhost":
            model_calls += 1
            assert request.url.path == "/v1/chat/completions"
            assert "evidence only" in request.content.decode()
            return httpx.Response(
                200,
                json={
                    "id": "fixture",
                    "model": "offline-fixture",
                    "created": 1,
                    "object": "chat.completion",
                    "choices": [
                        {
                            "index": 0,
                            "finish_reason": "stop",
                            "message": {
                                "role": "assistant",
                                "content": '{"category":"problem_report"}',
                            },
                        }
                    ],
                },
            )
        if request.url.host == "api.github.com" and request.url.path == "/search/issues":
            return httpx.Response(
                200,
                json={
                    "total_count": 1,
                    "incomplete_results": False,
                    "items": [
                        {
                            "id": 501,
                            "number": 7,
                            "title": "Lockfile parity fails in Windows CI",
                            "body": "CI fails when lockfile parity drifts; workaround bash script.",
                            "state": "open",
                            "created_at": "2026-11-20T00:00:00Z",
                            "updated_at": "2026-12-01T00:00:00Z",
                            "repository_url": "https://api.github.com/repos/org/cli",
                            "html_url": "https://github.com/org/cli/issues/7",
                            "comments": 3,
                        }
                    ],
                },
            )
        if request.url.host == "api.github.com" and request.url.path == "/search/repositories":
            return httpx.Response(
                200,
                json={
                    "total_count": 1,
                    "incomplete_results": False,
                    "items": [
                        {
                            "id": 601,
                            "name": "old-parity",
                            "full_name": "org/old-parity",
                            "owner": {"login": "org", "id": 1},
                            "html_url": "https://github.com/org/old-parity",
                            "description": "Archived lockfile parity CLI",
                            "language": "Python",
                            "stargazers_count": 40,
                            "forks_count": 2,
                            "open_issues_count": 1,
                            "archived": True,
                            "pushed_at": "2022-01-01T00:00:00Z",
                            "created_at": "2021-01-01T00:00:00Z",
                            "updated_at": "2022-01-01T00:00:00Z",
                            "default_branch": "main",
                        }
                    ],
                },
            )
        if request.url.host == "hn.algolia.com":
            return httpx.Response(
                200,
                json={
                    "hits": [
                        {
                            "objectID": "888",
                            "title": "Ask HN: Lockfile parity broken across OSes",
                            "story_text": "Lockfile parity fails for contributors on Windows.",
                            "author": "hn_dev",
                            "points": 25,
                            "num_comments": 10,
                            "created_at_i": int(datetime(2026, 11, 25, tzinfo=UTC).timestamp()),
                        }
                    ]
                },
            )
        if request.url.host == "api.stackexchange.com":
            return httpx.Response(
                200,
                json={
                    "items": [
                        {
                            "question_id": 333,
                            "title": "Enforcing lockfile parity in CI pipelines",
                            "link": "https://stackoverflow.com/questions/333",
                            "score": 11,
                            "answer_count": 2,
                            "creation_date": int(datetime(2026, 11, 28, tzinfo=UTC).timestamp()),
                            "tags": ["python"],
                            "owner": {"display_name": "so_dev"},
                        }
                    ]
                },
            )
        return httpx.Response(404)

    req = InvestigationRequest(
        mode=InvestigationMode.BEFORELIFE,
        objective="Python lockfile parity",
        languages=["python"],
        budget=InvestigationBudget(max_requests=30, max_candidates=5),
    )

    factory = partial(
        open_beforelife_pipeline,
        github_config=GitHubConfig(token=None),
        enable_web_search=False,
        http_transport=httpx.MockTransport(unified_mock),
        model_provider=(
            ModelProviderConfig(provider=ModelProviderKind.OLLAMA, model="offline-fixture")
            if classify
            else None
        ),
    )
    db = SQLiteDatabase(tmp_path / "reexist.sqlite3")
    db.initialize()
    repo = InvestigationRepository(db)
    repo.create_pending(req, investigation_id="inv-pre")
    try:
        if orchestrate:
            result = await AgentOrchestrator().investigate(req, beforelife_factory=factory)
            repo.save_result(req, result)
        else:
            async with factory(req) as pipeline:
                result = await pipeline.investigate(req, repository=repo)
    finally:
        db.close()

    assert result.mode == InvestigationMode.BEFORELIFE
    assert result.status == InvestigationStatus.COMPLETED
    if orchestrate:
        assert result.score_breakdown is not None
        assert result.opportunity_score == result.score_breakdown.weighted_total
        assert result.opportunity_verdict is not None
        assert result.opportunity_verdict.verdict is result.verdict
    else:
        assert result.verdict in {UnifiedVerdict.BUILD, UnifiedVerdict.PROTOTYPE}
    assert result.beforelife_assessment is not None
    assert result.beforelife_assessment.mvp_plan is not None
    assert len(result.evidence) >= 3
    assert model_calls == int(classify)
    assert (
        any(
            assumption.startswith("Model-assisted interpretation")
            for assumption in result.beforelife_assessment.key_assumptions
        )
        is classify
    )

    # Re-open SQLite and verify round-trip
    db2 = SQLiteDatabase(tmp_path / "reexist.sqlite3")
    restored = InvestigationRepository(db2).get_result(result.investigation_id)
    db2.close()
    assert restored is not None
    assert restored.verdict == result.verdict
    assert restored.beforelife_assessment is not None
    assert (
        restored.beforelife_assessment.key_assumptions
        == result.beforelife_assessment.key_assumptions
    )
    dossier = assemble_dossier(restored, objective=req.objective)
    assert OpportunityDossier.model_validate_json(render_json(dossier)) == dossier
    assert dossier.creation is not None
    assert dossier.creation.mvp == restored.beforelife_assessment.mvp_plan
    assert not dossier.evidence_issues
    markdown = render_markdown(dossier)
    assert "BEFORELIFE creation" in markdown
    assert "MVP scope" in markdown
    assert "Implementation roadmap" in markdown


@pytest.mark.integration
async def test_beforelife_pipeline_preserves_partial_on_provider_failure_and_cancellation() -> None:
    """Provider failures yield PARTIAL; cancellation raises BeforelifeInvestigationCancelled."""

    def flaky_handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "api.github.com":
            return httpx.Response(503)
        if request.url.host == "hn.algolia.com":
            return httpx.Response(
                200,
                json={
                    "hits": [
                        {
                            "objectID": "111",
                            "title": "Lockfile parity broken in CI",
                            "story_text": "Manual workaround required.",
                            "author": "dev1",
                            "points": 15,
                            "num_comments": 4,
                            "created_at_i": int(datetime(2026, 11, 20, tzinfo=UTC).timestamp()),
                        }
                    ]
                },
            )
        return httpx.Response(500)

    tracker = RequestBudgetTracker(max_requests=10)
    async with (
        GitHubClient(
            GitHubConfig(max_retries=0), http_transport=httpx.MockTransport(flaky_handler)
        ) as gh,
        SharedHttpTransport(
            http_transport=httpx.MockTransport(flaky_handler), budget_tracker=tracker
        ) as http,
    ):
        gateway = BeforelifeIntelligenceGateway(github_client=gh)
        pipeline = BeforelifePipeline(
            discovery=BeforelifeDiscoveryService(
                intelligence=gateway,
                hackernews=HackerNewsForumAdapter(http),
            ),
            solution_discovery=SolutionDiscoveryService(intelligence=gateway),
        )
        req = InvestigationRequest(
            mode=InvestigationMode.BEFORELIFE,
            objective="Lockfile parity",
            budget=InvestigationBudget(max_requests=10),
        )
        res = await pipeline.investigate(req)

    assert res.status == InvestigationStatus.PARTIAL
    assert res.partial_info.is_partial is True
    assert len(res.errors) >= 1
    assert len(res.evidence) >= 1

    # Cancellation preservation
    class CancellingTransport(httpx.AsyncBaseTransport):
        async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
            raise asyncio.CancelledError

    async with SharedHttpTransport(http_transport=CancellingTransport()) as cancel_http:
        cancel_pipeline = BeforelifePipeline(
            discovery=BeforelifeDiscoveryService(hackernews=HackerNewsForumAdapter(cancel_http)),
            solution_discovery=SolutionDiscoveryService(),
        )
        with pytest.raises(BeforelifeInvestigationCancelled) as exc_info:
            await cancel_pipeline.investigate(req)
        assert exc_info.value.result.status == InvestigationStatus.CANCELLED
