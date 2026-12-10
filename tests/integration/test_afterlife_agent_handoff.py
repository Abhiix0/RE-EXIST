"""Cross-foundation compatibility and agent-handoff tests (A13.02)."""

import pytest
from tests.integration.test_afterlife_pipeline import _make_gh_transport

from reexist.afterlife import AfterlifeToolset
from reexist.intelligence.github import GitHubClient
from reexist.models import (
    InvestigationMode,
    InvestigationRequest,
    InvestigationResult,
    InvestigationStatus,
)


@pytest.mark.integration
async def test_afterlife_toolset_exposes_shared_compatible_results() -> None:
    """AfterlifeToolset produces InvestigationResult compatible with shared contracts."""
    req = InvestigationRequest(
        mode=InvestigationMode.AFTERLIFE,
        objective="Evaluate org/tool via agent toolset",
        target_repository="org/tool",
    )
    async with GitHubClient(http_transport=_make_gh_transport()) as gh:
        toolset = AfterlifeToolset(gh)
        maint = await toolset.assess_maintenance("org/tool")
        result = await toolset.run_afterlife_investigation(req)

    assert maint.repository == "org/tool"
    assert result.status == InvestigationStatus.COMPLETED
    rehydrated = InvestigationResult.model_validate_json(result.model_dump_json())
    assert rehydrated.request_id == req.request_id
    assert rehydrated.evidence
