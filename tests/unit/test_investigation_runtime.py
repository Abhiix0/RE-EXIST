import httpx
import pytest

from reexist.intelligence.github import GitHubConfig
from reexist.memory import SQLiteDatabase
from reexist.models import InvestigationRequest
from reexist.runtime import InvestigationRuntime


@pytest.mark.asyncio
async def test_runtime_routes_existing_foundation_and_stores_single_result(tmp_path) -> None:
    calls: list[str] = []

    def reply(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.path)
        return httpx.Response(404, json={"message": "Not Found"})

    db = SQLiteDatabase(tmp_path / "runtime.db")
    try:
        db.initialize()
        runtime = InvestigationRuntime(
            database=db,
            github=GitHubConfig(max_retries=0),
            transports=lambda provider: httpx.MockTransport(reply),
        )
        request = InvestigationRequest(
            mode="afterlife",
            objective="Assess repository recovery",
            target_repository="org/missing",
            budget={"max_requests": 3},
        )
        result = await runtime.investigate(request)
        assert calls
        assert runtime.repository is not None
        assert len(runtime.repository.list_investigations()) == 1
        saved = runtime.repository.get_result(result.investigation_id)
        assert saved is not None and saved.request_id == request.request_id
    finally:
        db.close()


@pytest.mark.asyncio
async def test_runtime_request_children_cannot_renew_the_parent_allocation() -> None:
    from reexist.tools.budget import RequestBudgetExhaustedError, RequestBudgetTracker

    parent = RequestBudgetTracker(2)
    first = RequestBudgetTracker(2, parent=parent)
    second = RequestBudgetTracker(2, parent=parent)
    assert await first.consume(component="github") == 1
    assert await second.consume(component="pypi") == 1
    assert second.is_exhausted
    with pytest.raises(RequestBudgetExhaustedError):
        await second.consume(component="pypi")
    assert parent.requests_used == 2
    assert parent.usage_by_component == {"github": 1, "pypi": 1}
    assert second.requests_used == 1


@pytest.mark.asyncio
async def test_beforelife_runtime_counts_raw_and_shared_provider_attempts_together() -> None:
    attempts: list[str] = []

    def reply(request: httpx.Request) -> httpx.Response:
        attempts.append(request.url.host)
        return httpx.Response(404, json={"message": "Not Found"})

    runtime = InvestigationRuntime(
        github=GitHubConfig(max_retries=0),
        web_search=False,
        transports=lambda provider: httpx.MockTransport(reply),
    )
    request = InvestigationRequest(
        mode="beforelife",
        objective="Reproducible lockfiles",
        budget={"max_requests": 2, "max_candidates": 1},
    )
    result = await runtime.investigate(request)
    assert len(attempts) == 2
    assert result.partial_info.is_partial
