"""Unit tests for AFTERLIFE surviving demand contracts."""

import pytest
from pydantic import AnyUrl

from reexist.afterlife.demand import (
    DemandAssessment,
    DemandObservation,
    DemandSignalKind,
    DemandStatus,
)
from reexist.models import ClaimEpistemicStatus, ConfidenceLevel


@pytest.mark.unit
def test_demand_contracts_serialize_and_preserve_epistemic_status() -> None:
    """DemandObservation and DemandAssessment preserve traceability and unknowns."""
    obs = DemandObservation(
        observation_id="dem-01",
        kind=DemandSignalKind.COMPATIBILITY_REQUEST,
        summary="Users request Python 3.12 support.",
        epistemic_status=ClaimEpistemicStatus.VERIFIED_OBSERVATION,
        source_url=AnyUrl("https://github.com/org/repo/issues/12"),
        author_login="user1",
    )
    assessment = DemandAssessment(
        repository="org/repo",
        status=DemandStatus.LIMITED_EVIDENCE,
        confidence=ConfidenceLevel.LOW,
        observations=[obs],
        independent_signal_count=1,
        unknowns=["Package download statistics unavailable."],
    )
    restored = DemandAssessment.model_validate_json(assessment.model_dump_json())
    assert restored == assessment
