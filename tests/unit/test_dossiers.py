"""Dossier contracts and deterministic assembly."""

import pytest
from pydantic import ValidationError

from reexist.dossiers import OpportunityDossier
from reexist.models import InvestigationMode


@pytest.mark.parametrize("mode", list(InvestigationMode))
def test_dossier_contract_accepts_each_mode_with_absent_assessments(mode) -> None:
    data = {
        "investigation_id": "inv-1",
        "request_id": "req-1",
        "mode": mode,
        "status": "partial",
        "executive_summary": "Partial investigation.",
        "started_at": "2026-12-17T10:00:00Z",
        "confidence": "insufficient",
    }
    dossier = OpportunityDossier.model_validate(data)
    assert dossier.mode is mode
    assert dossier.opportunity_score is None
    assert dossier.recommendation is None
    assert OpportunityDossier.model_validate_json(dossier.model_dump_json()) == dossier
    with pytest.raises(ValidationError, match="schema_version"):
        OpportunityDossier.model_validate({**data, "schema_version": 2})
