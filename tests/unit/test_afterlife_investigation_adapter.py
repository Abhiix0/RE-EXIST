"""Unit tests for AFTERLIFE shared InvestigationResult adapter."""

import pytest

from reexist.afterlife.investigation import (
    AfterlifeCandidateReport,
    AfterlifeInvestigationOutput,
    to_shared_investigation_result,
)
from reexist.afterlife.recovery import RecoveryAssessment
from reexist.models import (
    ConfidenceLevel,
    FeasibilityStatus,
    InvestigationMode,
    InvestigationRequest,
    InvestigationStatus,
)


@pytest.mark.unit
def test_adapter_maps_findings_without_fabricating_score_or_confidence() -> None:
    """Adapter preserves feasibility and leaves opportunity_score=None."""
    req = InvestigationRequest(
        request_id="req-1",
        mode=InvestigationMode.AFTERLIFE,
        objective="Evaluate org/tool",
        target_repository="org/tool",
    )
    output = AfterlifeInvestigationOutput(
        investigation_id="inv-1",
        request_id="req-1",
        status=InvestigationStatus.COMPLETED,
        candidate_reports=[
            AfterlifeCandidateReport(
                repository="org/tool",
                recovery=RecoveryAssessment(
                    repository="org/tool",
                    feasibility_status=FeasibilityStatus.CONDITIONALLY_FEASIBLE,
                    technical_summary="Needs Python 3.12 update.",
                    is_license_compatible=True,
                ),
            )
        ],
    )
    res = to_shared_investigation_result(req, output)
    assert res.status == InvestigationStatus.PARTIAL
    assert res.verdict is None
    assert res.partial_info.incomplete_stages == ["recommendation"]
    assert res.opportunity_score is None
    assert res.confidence == ConfidenceLevel.INSUFFICIENT
    assert res.feasibility is not None
    assert res.feasibility.status == FeasibilityStatus.CONDITIONALLY_FEASIBLE
