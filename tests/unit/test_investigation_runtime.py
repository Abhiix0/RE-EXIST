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


def test_dossier_regenerates_saved_result_and_respects_deletion(tmp_path) -> None:
    from reexist.dossiers.saved import load_dossier
    from reexist.memory import InvestigationRepository
    from reexist.models import InvestigationResult

    db = SQLiteDatabase(tmp_path / "history.db")
    try:
        db.initialize()
        repository = InvestigationRepository(db)
        request = InvestigationRequest(mode="beforelife", objective="Detect API contract drift")
        result = InvestigationResult(
            request_id=request.request_id,
            mode=request.mode,
            status="partial",
            summary="Some observations were unavailable.",
            partial_info={"is_partial": True},
        )
        assert repository.get_saved(result.investigation_id) is None
        repository.save_result(request, result)
        report = load_dossier(repository, result.investigation_id)
        assert report is not None
        assert report.objective == request.objective
        assert report.executive_summary == result.summary
        assert repository.delete_investigation(result.investigation_id)
        assert load_dossier(repository, result.investigation_id) is None
    finally:
        db.close()


@pytest.mark.asyncio
async def test_single_attempt_compare_uses_seed_only_and_persists_partial_result(tmp_path) -> None:
    requests: list[tuple[str, str]] = []

    class RecordingTransport(httpx.MockTransport):
        def __init__(self, provider: str) -> None:
            self.provider = provider
            self.closed = False
            super().__init__(self._reply)

        def _reply(self, request: httpx.Request) -> httpx.Response:
            requests.append((self.provider, request.url.path))
            return httpx.Response(404, json={"message": "Not Found"})

        async def aclose(self) -> None:
            self.closed = True

    transports: list[RecordingTransport] = []

    def open_transport(provider: str) -> RecordingTransport:
        transport = RecordingTransport(provider)
        transports.append(transport)
        return transport

    db = SQLiteDatabase(tmp_path / "bounded.db")
    try:
        db.initialize()
        runtime = InvestigationRuntime(
            database=db,
            github=GitHubConfig(max_retries=0),
            transports=open_transport,
            web_search=False,
        )
        request = InvestigationRequest(
            mode="compare",
            objective="Verify where the original workflow is still needed",
            target_repository="org/missing",
            budget={"max_requests": 1, "max_tokens": 1000},
        )
        result = await runtime.investigate(request)
        assert requests == [("github", "/repos/org/missing")]
        assert transports and all(transport.closed for transport in transports)
        assert result.partial_info.budget_exhausted
        assert result.strategy_assessments
        assert runtime.repository is not None
        assert len(runtime.repository.list_investigations()) == 1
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


def test_foundation_details_roundtrip_across_v2_upgrade_without_duplicate_row(
    tmp_path, monkeypatch
) -> None:
    from reexist.afterlife.investigation.models import AfterlifeInvestigationOutput
    from reexist.memory import InvestigationRepository, database
    from reexist.models import InvestigationResult, InvestigationStatus
    from reexist.runtime import FoundationDetails

    db = SQLiteDatabase(tmp_path / "upgrade.sqlite3")
    migrations = database.MIGRATIONS
    try:
        monkeypatch.setattr(database, "MIGRATIONS", migrations[:2])
        assert db.initialize() == 2
        repository = InvestigationRepository(db)
        request = InvestigationRequest(mode="compare", objective="Compare a dormant project")
        result = InvestigationResult(
            request_id=request.request_id,
            mode=request.mode,
            status="partial",
            summary="Recovery is incomplete.",
            partial_info={"is_partial": True},
        )
        with db.transaction() as connection:
            connection.execute(
                "INSERT INTO investigations "
                "(investigation_id, request_id, mode, status, objective, request_json, "
                "result_json, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    result.investigation_id,
                    request.request_id,
                    request.mode.value,
                    result.status.value,
                    request.objective,
                    request.model_dump_json(),
                    result.model_dump_json(),
                    request.created_at.isoformat(),
                    request.created_at.isoformat(),
                ),
            )
        db.close()
        monkeypatch.setattr(database, "MIGRATIONS", migrations)
        assert db.initialize() == 4
        assert repository.get_result(result.investigation_id) == result
        assert repository.get_details_json(result.investigation_id) is None
        details = FoundationDetails(
            afterlife=AfterlifeInvestigationOutput(
                investigation_id="afterlife-child",
                request_id=request.request_id,
                status=InvestigationStatus.PARTIAL,
                unknowns=["License is uncertain."],
            )
        )
        repository.save_result(request, result, details_json=details.model_dump_json())
        stored = repository.get_details_json(result.investigation_id)
        assert stored is not None
        assert FoundationDetails.model_validate_json(stored) == details
        assert len(repository.list_investigations()) == 1
    finally:
        db.close()
