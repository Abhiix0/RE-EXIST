"""Optional real-world live AFTERLIFE evaluation (disabled by default in CI)."""

import os

import pytest

from reexist.afterlife.investigation import AfterlifePipeline
from reexist.intelligence.github import GitHubClient, GitHubConfig
from reexist.models import InvestigationBudget, InvestigationMode, InvestigationRequest


@pytest.mark.evaluation
@pytest.mark.skipif(
    os.getenv("REEXIST_RUN_LIVE_GITHUB_TESTS") != "1",
    reason="Optional live evaluation disabled (set REEXIST_RUN_LIVE_GITHUB_TESTS=1).",
)
async def test_optional_live_afterlife_pipeline_evaluation() -> None:
    """Runs a bounded live AFTERLIFE investigation against a public repository."""
    req = InvestigationRequest(
        mode=InvestigationMode.AFTERLIFE,
        objective="Live smoke evaluation of octocat/Hello-World",
        target_repository="octocat/Hello-World",
        budget=InvestigationBudget(max_requests=15, max_duration_seconds=60, max_candidates=1),
    )
    async with GitHubClient(GitHubConfig.from_env()) as gh:
        result = await AfterlifePipeline(gh).investigate(req)
    assert result.evidence

