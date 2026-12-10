"""Optional real-world live AFTERLIFE evaluation (disabled by default in CI)."""

import os
from collections import Counter
from time import perf_counter

import httpx
import pytest

from reexist.afterlife.investigation import open_investigation_pipeline
from reexist.intelligence.depsdev import DepsDevConfig
from reexist.intelligence.github import GitHubConfig
from reexist.intelligence.osv import OSVConfig
from reexist.intelligence.pypi import PyPIConfig
from reexist.models import InvestigationBudget, InvestigationMode, InvestigationRequest


@pytest.mark.evaluation
@pytest.mark.skipif(
    os.getenv("REEXIST_RUN_LIVE_GITHUB_TESTS") != "1",
    reason="Optional live evaluation disabled (set REEXIST_RUN_LIVE_GITHUB_TESTS=1).",
)
async def test_optional_live_afterlife_pipeline_evaluation() -> None:
    """Runs a bounded live AFTERLIFE investigation against a public repository."""
    repository = os.getenv("REEXIST_A15_LIVE_REPOSITORY", "octocat/Hello-World")
    request = InvestigationRequest(
        mode=InvestigationMode.AFTERLIFE,
        objective=f"Live smoke evaluation of {repository}",
        target_repository=repository,
        budget=InvestigationBudget(max_requests=15, max_duration_seconds=60, max_candidates=1),
    )
    counted: Counter[str] = Counter()

    class CountTransport(httpx.AsyncHTTPTransport):
        def __init__(self, provider: str) -> None:
            super().__init__()
            self.provider = provider

        async def handle_async_request(self, req: httpx.Request) -> httpx.Response:
            counted[self.provider] += 1
            return await super().handle_async_request(req)

    started = perf_counter()
    async with open_investigation_pipeline(
        request,
        github=GitHubConfig.from_env().model_copy(update={"max_retries": 0}),
        pypi=PyPIConfig(),
        osv=OSVConfig(),
        depsdev=DepsDevConfig(),
        transport_factory=CountTransport,
    ) as pipeline:
        result = await pipeline.run_detailed(request)
    report = result.candidate_reports[0] if result.candidate_reports else None
    metrics = {
        "repository": repository,
        "status": result.status.value,
        "requests": dict(counted),
        "seconds": round(perf_counter() - started, 3),
        "evidence_count": len(result.evidence),
        "maintenance": report.dormancy.status.value if report and report.dormancy else None,
        "commit": report.archaeology.commit_sha if report and report.archaeology else None,
        "errors": [error.code for error in result.errors],
    }
    print(metrics)
    assert sum(counted.values()) <= request.budget.max_requests
    assert result.evidence, metrics
