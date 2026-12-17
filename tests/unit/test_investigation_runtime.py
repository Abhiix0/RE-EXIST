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
