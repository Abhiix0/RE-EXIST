"""Integration tests verifying BEFORELIFE and AFTERLIFE contract compatibility."""

from datetime import UTC, datetime

import pytest
from tests.fixtures import make_completed_result, make_evidence_record, make_request

from reexist.models import (
    CompetitorAssessment,
    ConfidenceAssessment,
    ConfidenceLevel,
    DemandAssessment,
    InvestigationMode,
    InvestigationResult,
    InvestigationStatus,
    OpportunityAssessment,
    OpportunityVerdict,
    ProblemCluster,
    ProblemSeverity,
    ScoreBreakdown,
    UnifiedVerdict,
)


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


@pytest.mark.integration
def test_rich_beforelife_and_afterlife_results_coexist_in_shared_contract() -> None:
    """BEFORELIFE nested assessments and AFTERLIFE results share InvestigationResult."""
    ev = make_evidence_record()
    ref = ev.to_reference("Shared evidence")

    beforelife_result = InvestigationResult(
        investigation_id="inv-bl-cross",
        request_id="req-bl-cross",
        mode=InvestigationMode.BEFORELIFE,
        status=InvestigationStatus.COMPLETED,
        summary="Validated new CLI opportunity.",
        verdict=UnifiedVerdict.BUILD,
        confidence=ConfidenceLevel.MODERATE,
        opportunity_score=78.0,
        evidence=[ev],
        beforelife_assessment=OpportunityAssessment(
            primary_cluster=ProblemCluster(
                cluster_id="cl-cross",
                canonical_title="Cross-platform Python env parity",
                summary="Users need lightweight parity checks.",
                member_problem_ids=["p-1"],
                independent_source_count=1,
                representative_evidence_refs=[ref],
            ),
            demand=DemandAssessment(
                cluster_id="cl-cross",
                independent_reports=1,
                evidence_diversity_count=1,
                recency_summary="Recent report",
                severity=ProblemSeverity.MEDIUM,
                demand_rationale="Clear developer friction.",
                supporting_evidence_refs=[ref],
            ),
            competitors=CompetitorAssessment(
                market_saturation_summary="No lightweight CLI covers this.",
                existing_solutions_sufficient=False,
            ),
        ),
        score_breakdown=ScoreBreakdown(weighted_total=78.0),
        confidence_assessment=ConfidenceAssessment(
            level=ConfidenceLevel.MODERATE,
            source_reliability_summary="Verified GitHub issue",
            independent_evidence_count=1,
            rationale="Clear single-source report.",
        ),
        opportunity_verdict=OpportunityVerdict(
            verdict=UnifiedVerdict.BUILD,
            rationale="Feasible zero-cost build opportunity.",
            confidence=ConfidenceLevel.MODERATE,
            key_evidence_refs=[ref],
        ),
        started_at=datetime(2026, 12, 10, 9, 0, tzinfo=UTC),
        completed_at=datetime(2026, 12, 10, 9, 3, tzinfo=UTC),
    )

    afterlife_result = make_completed_result(mode=InvestigationMode.AFTERLIFE)

    rehydrated = [
        InvestigationResult.model_validate_json(beforelife_result.model_dump_json()),
        InvestigationResult.model_validate_json(afterlife_result.model_dump_json()),
    ]
    assert rehydrated[0].beforelife_assessment is not None
    assert rehydrated[1].beforelife_assessment is None
    assert rehydrated[0].verdict == UnifiedVerdict.BUILD
    assert rehydrated[1].verdict == UnifiedVerdict.REVIVE
