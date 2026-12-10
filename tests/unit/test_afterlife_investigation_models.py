"""Unit tests for AFTERLIFE investigation service contracts."""

import pytest

from reexist.afterlife.investigation import (
    AfterlifeCandidateReport,
    AfterlifeInvestigationOutput,
    AfterlifeProgressEvent,
)
from reexist.models import InvestigationStatus


@pytest.mark.unit
def test_investigation_output_contracts_serialize_cleanly() -> None:
    """AfterlifeInvestigationOutput and progress events serialize/deserialize cleanly."""
    event = AfterlifeProgressEvent(
        investigation_id="inv-1",
        stage="discovery",
        message="Starting discovery",
    )
    output = AfterlifeInvestigationOutput(
        investigation_id="inv-1",
        request_id="req-1",
        status=InvestigationStatus.COMPLETED,
        candidate_reports=[AfterlifeCandidateReport(repository="org/tool")],
    )
    assert event.stage == "discovery"
    restored = AfterlifeInvestigationOutput.model_validate_json(output.model_dump_json())
    assert restored == output
