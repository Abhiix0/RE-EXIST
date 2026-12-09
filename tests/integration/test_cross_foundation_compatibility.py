"""Integration tests verifying BEFORELIFE and AFTERLIFE contract compatibility."""

import pytest

from reexist.models import InvestigationMode, InvestigationResult, UnifiedVerdict
from tests.fixtures import make_completed_result, make_request


@pytest.mark.integration
def test_beforelife_and_afterlife_produce_compatible_results() -> None:
    """Both foundations emit InvestigationResult payloads consumable by shared layers."""
    beforelife_req = make_request(mode=InvestigationMode.BEFORELIFE)
    afterlife_req = make_request(mode=InvestigationMode.AFTERLIFE)

    beforelife_res = make_completed_result(
        mode=beforelife_req.mode,
        request_id=beforelife_req.request_id,
        verdict=UnifiedVerdict.BUILD,
    )
    afterlife_res = make_completed_result(
        mode=afterlife_req.mode,
        request_id=afterlife_req.request_id,
        verdict=UnifiedVerdict.REVIVE,
    )

    serialized = [
        beforelife_res.model_dump_json(),
        afterlife_res.model_dump_json(),
    ]
    rehydrated = [InvestigationResult.model_validate_json(item) for item in serialized]

    assert [item.mode for item in rehydrated] == [
        InvestigationMode.BEFORELIFE,
        InvestigationMode.AFTERLIFE,
    ]
    assert [item.verdict for item in rehydrated] == [
        UnifiedVerdict.BUILD,
        UnifiedVerdict.REVIVE,
    ]

