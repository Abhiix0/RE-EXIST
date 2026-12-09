"""Unit tests for RE:EXIST shared Pydantic v2 contracts."""

from datetime import UTC, datetime, timedelta, timezone

import pytest
from pydantic import ValidationError

from reexist.models import (
    ClaimEpistemicStatus,
    ErrorSeverity,
    EvidenceRecord,
    FeasibilityAssessment,
    FeasibilityStatus,
    InvestigationBudget,
    InvestigationError,
    InvestigationMode,
    InvestigationRequest,
    InvestigationResult,
    InvestigationStatus,
    PartialResultInfo,
    SourceType,
    UnifiedVerdict,
)
from tests.fixtures import (
    make_completed_result,
    make_evidence_record,
    make_partial_result,
    make_request,
)


@pytest.mark.unit
def test_investigation_request_serialization_round_trip(
    sample_beforelife_request: InvestigationRequest,
) -> None:
    """InvestigationRequest supports dict and JSON round-trip serialization."""
    dumped = sample_beforelife_request.model_dump()
    restored_from_dict = InvestigationRequest.model_validate(dumped)
    assert restored_from_dict == sample_beforelife_request

    json_payload = sample_beforelife_request.model_dump_json()
    restored_from_json = InvestigationRequest.model_validate_json(json_payload)
    assert restored_from_json == sample_beforelife_request


@pytest.mark.unit
def test_investigation_result_json_round_trip(
    sample_completed_result: InvestigationResult,
) -> None:
    """Completed InvestigationResult serializes and deserializes losslessly."""
    json_payload = sample_completed_result.model_dump_json()
    restored = InvestigationResult.model_validate_json(json_payload)
    assert restored == sample_completed_result
    assert restored.verdict == UnifiedVerdict.REVIVE


@pytest.mark.unit
def test_timestamps_require_timezone_awareness() -> None:
    """Naive datetimes and naive ISO strings must be rejected."""
    naive_dt = datetime(2026, 12, 9, 12, 0, 0)

    with pytest.raises(ValidationError):
        make_request(created_at=naive_dt)

    with pytest.raises(ValidationError):
        make_evidence_record(retrieved_at="2026-12-09T12:00:00")

    offset_tz = timezone(timedelta(hours=5, minutes=30))
    aware_record = make_evidence_record(retrieved_at=datetime(2026, 12, 9, 12, 0, tzinfo=offset_tz))
    assert aware_record.retrieved_at.tzinfo is not None


@pytest.mark.unit
def test_evidence_record_traceability_and_reference(
    sample_evidence_record: EvidenceRecord,
) -> None:
    """EvidenceRecord produces traceable references and rejects invalid URLs."""
    ref = sample_evidence_record.to_reference(relevance_note="Primary user demand signal")
    assert ref.evidence_id == sample_evidence_record.evidence_id
    assert ref.source_url == sample_evidence_record.source_url
    assert ref.source_type == SourceType.GITHUB_ISSUE
    assert ref.relevance_note == "Primary user demand signal"

    with pytest.raises(ValidationError):
        make_evidence_record(source_url="not-a-valid-url")


@pytest.mark.unit
@pytest.mark.parametrize(
    "invalid_kwargs",
    [
        {"max_duration_seconds": 0},
        {"max_duration_seconds": 3601},
        {"max_requests": 0},
        {"max_requests": 1001},
        {"max_tokens": 999},
        {"max_candidates": 0},
    ],
)
def test_investigation_budget_rejects_out_of_bounds(invalid_kwargs: dict[str, int]) -> None:
    """InvestigationBudget enforces positive, bounded resource limits."""
    with pytest.raises(ValidationError):
        InvestigationBudget.model_validate(invalid_kwargs)


@pytest.mark.unit
def test_unknown_is_distinguishable_from_negative_findings() -> None:
    """Unknown feasibility, license, and epistemic states must stay distinct from negatives."""
    unknown_feasibility = FeasibilityAssessment(
        status=FeasibilityStatus.UNKNOWN,
        technical_summary="Build system not yet inspected.",
        is_license_compatible=None,
        unknown_factors=["License file missing"],
    )
    negative_feasibility = FeasibilityAssessment(
        status=FeasibilityStatus.INFEASIBLE,
        technical_summary="Proprietary dependency prohibits redistribution.",
        is_license_compatible=False,
        blockers=["Incompatible license"],
    )

    assert unknown_feasibility.status != negative_feasibility.status
    assert unknown_feasibility.is_license_compatible is None
    assert negative_feasibility.is_license_compatible is False

    missing_claim = make_evidence_record(
        epistemic_status=ClaimEpistemicStatus.MISSING_INFORMATION,
    )
    assert missing_claim.epistemic_status != ClaimEpistemicStatus.VERIFIED_OBSERVATION


@pytest.mark.unit
def test_partial_investigation_result_preserves_findings_and_errors(
    sample_partial_result: InvestigationResult,
) -> None:
    """Partial results preserve collected evidence alongside structured errors."""
    assert sample_partial_result.status == InvestigationStatus.PARTIAL
    assert sample_partial_result.partial_info.is_partial is True
    assert sample_partial_result.partial_info.budget_exhausted is True
    assert len(sample_partial_result.evidence) == 1
    assert len(sample_partial_result.errors) == 1

    restored = InvestigationResult.model_validate_json(sample_partial_result.model_dump_json())
    assert restored == sample_partial_result


@pytest.mark.unit
def test_invalid_inputs_and_inconsistent_result_states_rejected() -> None:
    """Contracts reject extra fields, blank list items, and inconsistent result states."""
    with pytest.raises(ValidationError):
        InvestigationRequest.model_validate(
            {
                "mode": InvestigationMode.BEFORELIFE,
                "objective": "Valid objective",
                "unexpected_field": "should fail",
            }
        )

    with pytest.raises(ValidationError):
        make_request(languages=["python", "   "])

    with pytest.raises(ValidationError):
        make_completed_result(verdict=None)

    with pytest.raises(ValidationError):
        make_completed_result(completed_at=None)

    with pytest.raises(ValidationError):
        make_completed_result(
            started_at=datetime(2026, 12, 9, 10, 5, tzinfo=UTC),
            completed_at=datetime(2026, 12, 9, 10, 0, tzinfo=UTC),
        )

    with pytest.raises(ValidationError):
        make_partial_result(partial_info=PartialResultInfo(is_partial=False))

    with pytest.raises(ValidationError):
        InvestigationResult(
            request_id="req-fail",
            mode=InvestigationMode.AFTERLIFE,
            status=InvestigationStatus.FAILED,
            summary="Failed without error details.",
            errors=[],
        )

    valid_failed = InvestigationResult(
        request_id="req-fail",
        mode=InvestigationMode.AFTERLIFE,
        status=InvestigationStatus.FAILED,
        summary="Failed due to unreachable GitHub API.",
        errors=[
            InvestigationError(
                code="GITHUB_UNREACHABLE",
                message="Connection refused.",
                component="intelligence.github",
                severity=ErrorSeverity.FATAL,
            )
        ],
    )
    assert valid_failed.status == InvestigationStatus.FAILED

