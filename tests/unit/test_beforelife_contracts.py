"""Unit tests for extended and BEFORELIFE shared Pydantic v2 contracts."""

from datetime import UTC, datetime

import pytest
from pydantic import AnyUrl, ValidationError
from tests.fixtures import make_evidence_record

from reexist.models import (
    DEFAULT_SCORE_WEIGHTS,
    AlternativeSolution,
    CompetitorAssessment,
    ConfidenceAssessment,
    ConfidenceLevel,
    DemandAssessment,
    EvidenceRecord,
    FeasibilityAssessment,
    FeasibilityStatus,
    InvestigationMode,
    InvestigationResult,
    InvestigationStatus,
    MaintenanceStatus,
    MVPPlan,
    OpportunityAssessment,
    OpportunityVerdict,
    ProblemCluster,
    ProblemSeverity,
    ProblemStatement,
    ScoreBreakdown,
    ScoreDimension,
    SolutionType,
    SourceMetadata,
    SourceType,
    UnifiedVerdict,
)


def _sample_source_metadata() -> SourceMetadata:
    return SourceMetadata(
        source_type=SourceType.FORUM,
        source_url=AnyUrl("https://news.ycombinator.com/item?id=12345"),
        platform_item_id="12345",
        community_or_repo="Hacker News",
        author_handle="dev_user",
        published_at=datetime(2026, 12, 1, 9, 0, tzinfo=UTC),
        engagement_score=42,
        comment_count=15,
        content_hash="a" * 64,
    )


def _sample_opportunity_assessment() -> OpportunityAssessment:
    ev = make_evidence_record(
        metadata=_sample_source_metadata(),
        is_contradictory=False,
    )
    ref = ev.to_reference("Primary developer complaint")
    cluster = ProblemCluster(
        cluster_id="cl-001",
        canonical_title="Local Python environment drift across contributors",
        summary="Developers report inconsistent local tooling setups across OSes.",
        member_problem_ids=["prob-001", "prob-002"],
        membership_confidences={"prob-001": 0.92, "prob-002": 0.85},
        duplicate_count=1,
        independent_source_count=2,
        representative_evidence_refs=[ref],
    )
    demand = DemandAssessment(
        cluster_id="cl-001",
        independent_reports=2,
        evidence_diversity_count=2,
        recency_summary="2 independent reports in the last 30 days.",
        latest_evidence_at=datetime(2026, 12, 1, 9, 0, tzinfo=UTC),
        severity=ProblemSeverity.HIGH,
        workaround_prevalence="Manual shell scripts",
        is_unresolved=True,
        demand_signal_strength=ConfidenceLevel.MODERATE,
        demand_rationale="Multiple independent developers describe manual workarounds.",
        supporting_evidence_refs=[ref],
    )
    competitors = CompetitorAssessment(
        solutions_evaluated=[
            AlternativeSolution(
                name="existing-cli",
                url=AnyUrl("https://github.com/example-org/existing-cli"),
                maintenance_status=MaintenanceStatus.ACTIVE,
                solution_type=SolutionType.CLI_TOOL,
                pricing_summary="Free / OSS",
                summary="Addresses partial config sync.",
                strengths=["Fast CLI"],
                gaps=["No Windows support"],
                evidence_refs=[ref],
            )
        ],
        market_saturation_summary="Partial tools exist, none cover cross-platform verification.",
        defensible_gaps=["Cross-platform deterministic lock verification"],
        adoption_barriers=["Migration from existing Makefiles"],
        adversarial_counter_arguments=["Teams may prefer Docker despite overhead"],
        existing_solutions_sufficient=False,
        evidence_refs=[ref],
    )
    feasibility = FeasibilityAssessment(
        status=FeasibilityStatus.FEASIBLE,
        technical_summary="Implementable in pure Python 3.12 with zero paid services.",
        is_license_compatible=True,
        license_name="MIT",
        required_technologies=["Python 3.12", "Pydantic"],
        security_considerations=["No untrusted code execution"],
        estimated_monthly_cost_usd=0.0,
        evidence_refs=[ref],
    )
    mvp = MVPPlan(
        problem_statement="Verify local Python tooling parity without containers.",
        target_users=["Python open-source maintainers"],
        core_functionality=["Read-only environment parity check"],
        non_goals=["Container orchestration"],
        suggested_stack=["Python 3.12", "Typer"],
        architecture_overview="Single CLI binary reading lockfiles and Python metadata.",
        milestones=["M1: Lockfile parser", "M2: Parity reporter"],
        estimated_complexity="Small (1-2 weeks)",
        risks=["OS-specific path quirks"],
        assumptions=["Developers use pyproject.toml"],
        acceptance_criteria=["Detects version mismatch on Windows and Linux"],
        future_improvements=["CI action integration"],
    )
    return OpportunityAssessment(
        primary_cluster=cluster,
        demand=demand,
        competitors=competitors,
        feasibility=feasibility,
        mvp_plan=mvp,
        key_assumptions=["Target users prefer lightweight CLI over Docker"],
    )


@pytest.mark.unit
def test_new_contracts_valid_construction_and_defaults() -> None:
    """New BEFORELIFE and scoring contracts construct with expected defaults."""
    meta = _sample_source_metadata()
    assert meta.retrieved_at.tzinfo is not None

    problem = ProblemStatement(
        title="Slow CI feedback loop on monorepos",
        description="Developers wait 25 minutes for full test runs on single-file edits.",
        source_metadata=meta,
    )
    assert problem.severity == ProblemSeverity.UNKNOWN
    assert problem.evidence_refs == []

    score = ScoreBreakdown()
    assert score.weights == DEFAULT_SCORE_WEIGHTS
    assert score.weighted_total is None

    confidence = ConfidenceAssessment(
        source_reliability_summary="2 high-reliability sources",
        independent_evidence_count=2,
        rationale="Consistent reports across HN and GitHub.",
    )
    assert confidence.level == ConfidenceLevel.INSUFFICIENT
    assert confidence.contradiction_count == 0


@pytest.mark.unit
def test_required_fields_and_extra_forbid_enforced() -> None:
    """Contracts reject missing required fields and unexpected extra fields."""
    with pytest.raises(ValidationError):
        ProblemStatement.model_validate({"title": "Too short desc", "description": "short"})

    with pytest.raises(ValidationError):
        ProblemCluster.model_validate(
            {
                "canonical_title": "Valid title",
                "summary": "Valid summary text here",
                "member_problem_ids": [],
                "independent_source_count": 1,
            }
        )

    with pytest.raises(ValidationError):
        MVPPlan.model_validate(
            {
                "problem_statement": "Valid problem statement text",
                "target_users": ["   "],
                "core_functionality": ["Core feature"],
                "architecture_overview": "Simple CLI architecture overview.",
                "estimated_complexity": "Small",
            }
        )

    with pytest.raises(ValidationError):
        SourceMetadata.model_validate(
            {
                "source_type": SourceType.FORUM,
                "source_url": "https://news.ycombinator.com/item?id=1",
                "unexpected": "forbidden",
            }
        )


@pytest.mark.unit
def test_invalid_enums_and_score_weights_rejected() -> None:
    """Invalid enum strings and invalid score weights raise ValidationError."""
    with pytest.raises(ValidationError):
        ProblemStatement.model_validate(
            {
                "title": "Valid problem title",
                "description": "Valid detailed description of the issue.",
                "severity": "extreme_invalid",
            }
        )

    with pytest.raises(ValidationError):
        AlternativeSolution.model_validate(
            {
                "name": "tool",
                "summary": "A summary",
                "solution_type": "invalid_type",
            }
        )

    bad_weights = dict(DEFAULT_SCORE_WEIGHTS)
    bad_weights[ScoreDimension.DEMAND_EVIDENCE] = 0.90
    with pytest.raises(ValidationError):
        ScoreBreakdown(weights=bad_weights)

    with pytest.raises(ValidationError):
        ProblemCluster(
            canonical_title="Cluster title",
            summary="Detailed cluster summary text.",
            member_problem_ids=["p1"],
            membership_confidences={"p1": 1.5},
            independent_source_count=1,
        )


@pytest.mark.unit
def test_unknown_vs_negative_findings_preserved() -> None:
    """Unknown states remain None/UNKNOWN rather than collapsing to False or 0.0."""
    demand = DemandAssessment(
        cluster_id="cl-unknown",
        independent_reports=1,
        evidence_diversity_count=1,
        recency_summary="Single recent report.",
        is_unresolved=None,
        severity=ProblemSeverity.UNKNOWN,
        demand_rationale="Insufficient follow-up to confirm resolution.",
    )
    competitors = CompetitorAssessment(
        market_saturation_summary="Only one unverified tool found.",
        existing_solutions_sufficient=None,
    )
    score = ScoreBreakdown(
        demand_evidence_score=60.0,
        missing_dimensions=[ScoreDimension.TECHNICAL_FEASIBILITY],
    )

    assert demand.is_unresolved is None
    assert demand.severity == ProblemSeverity.UNKNOWN
    assert competitors.existing_solutions_sufficient is None
    assert score.technical_feasibility_score is None
    assert score.weighted_total is None


@pytest.mark.unit
def test_naive_datetimes_rejected_in_new_contracts() -> None:
    """SourceMetadata and DemandAssessment reject naive datetimes."""
    naive = datetime(2026, 12, 10, 9, 0, 0)
    with pytest.raises(ValidationError):
        SourceMetadata(
            source_type=SourceType.FORUM,
            source_url=AnyUrl("https://news.ycombinator.com/item?id=1"),
            published_at=naive,
        )

    with pytest.raises(ValidationError):
        DemandAssessment(
            cluster_id="cl-1",
            independent_reports=1,
            evidence_diversity_count=1,
            recency_summary="Recent",
            latest_evidence_at=naive,
            demand_rationale="Naive timestamp should fail.",
        )


@pytest.mark.unit
def test_backward_compatibility_with_legacy_payloads() -> None:
    """Legacy Phase 00 payloads without new optional fields still validate cleanly."""
    legacy_evidence = {
        "evidence_id": "ev-legacy",
        "investigation_id": "inv-legacy",
        "source_url": "https://github.com/org/repo/issues/1",
        "source_type": "github_issue",
        "retrieved_at": "2026-12-09T10:00:00Z",
        "claim": "Legacy claim",
        "extract": "Legacy extract",
    }
    ev = EvidenceRecord.model_validate(legacy_evidence)
    assert ev.metadata is None
    assert ev.is_contradictory is False

    legacy_result = {
        "investigation_id": "inv-legacy",
        "request_id": "req-legacy",
        "mode": "afterlife",
        "status": "completed",
        "summary": "Legacy completed result",
        "verdict": "revive",
        "started_at": "2026-12-09T10:00:00Z",
        "completed_at": "2026-12-09T10:05:00Z",
    }
    res = InvestigationResult.model_validate(legacy_result)
    assert res.beforelife_assessment is None
    assert res.score_breakdown is None
    assert res.confidence_assessment is None
    assert res.opportunity_verdict is None


@pytest.mark.unit
def test_full_beforelife_investigation_result_json_round_trip() -> None:
    """InvestigationResult with full BEFORELIFE assessment round-trips via JSON."""
    assessment = _sample_opportunity_assessment()
    ev = make_evidence_record(metadata=_sample_source_metadata())
    ref = ev.to_reference("Supports BUILD verdict")
    result = InvestigationResult(
        investigation_id="inv-bl-001",
        request_id="req-bl-001",
        mode=InvestigationMode.BEFORELIFE,
        status=InvestigationStatus.COMPLETED,
        summary="Validated cross-platform Python parity gap.",
        verdict=UnifiedVerdict.BUILD,
        verdict_rationale="Two independent sources, clear gap, ₹0 operational cost.",
        confidence=ConfidenceLevel.MODERATE,
        opportunity_score=76.5,
        evidence=[ev],
        beforelife_assessment=assessment,
        score_breakdown=ScoreBreakdown(
            demand_evidence_score=75.0,
            unmet_need_score=80.0,
            technical_feasibility_score=90.0,
            competitive_differentiation_score=70.0,
            effort_feasibility_score=80.0,
            long_term_usefulness_score=65.0,
            weighted_total=76.5,
        ),
        confidence_assessment=ConfidenceAssessment(
            level=ConfidenceLevel.MODERATE,
            source_reliability_summary="HN + GitHub issue",
            independent_evidence_count=2,
            contradiction_count=0,
            rationale="Consistent reports with minor adoption risk.",
        ),
        opportunity_verdict=OpportunityVerdict(
            verdict=UnifiedVerdict.BUILD,
            rationale="Clear unmet need with feasible zero-cost MVP.",
            confidence=ConfidenceLevel.MODERATE,
            key_evidence_refs=[ref],
            eligibility_gate_passed=True,
        ),
        started_at=datetime(2026, 12, 10, 9, 0, tzinfo=UTC),
        completed_at=datetime(2026, 12, 10, 9, 5, tzinfo=UTC),
    )

    payload = result.model_dump_json()
    restored = InvestigationResult.model_validate_json(payload)
    assert restored == result
    assert restored.beforelife_assessment is not None
    assert restored.beforelife_assessment.mvp_plan is not None
    assert restored.score_breakdown is not None
    assert restored.score_breakdown.weighted_total == 76.5


@pytest.mark.unit
def test_backward_compatible_import_paths_and_consistency_guards() -> None:
    """Legacy import paths remain valid and mismatched verdict/confidence are rejected."""
    from reexist.models.investigation import (
        AlternativeSolution as LegacyAlt,
    )
    from reexist.models.investigation import (
        FeasibilityAssessment as LegacyFeas,
    )

    assert LegacyAlt is AlternativeSolution
    assert LegacyFeas is FeasibilityAssessment

    with pytest.raises(ValidationError):
        ScoreBreakdown(demand_evidence_score=float("nan"))

    with pytest.raises(ValidationError):
        InvestigationResult(
            request_id="req-mismatch-1",
            mode=InvestigationMode.BEFORELIFE,
            status=InvestigationStatus.COMPLETED,
            summary="Mismatched verdict test",
            verdict=UnifiedVerdict.BUILD,
            confidence=ConfidenceLevel.MODERATE,
            opportunity_verdict=OpportunityVerdict(
                verdict=UnifiedVerdict.PASS,
                rationale="Should fail because top-level verdict is BUILD.",
                confidence=ConfidenceLevel.MODERATE,
            ),
            started_at=datetime(2026, 12, 10, 9, 0, tzinfo=UTC),
            completed_at=datetime(2026, 12, 10, 9, 5, tzinfo=UTC),
        )

    with pytest.raises(ValidationError):
        InvestigationResult(
            request_id="req-mismatch-2",
            mode=InvestigationMode.BEFORELIFE,
            status=InvestigationStatus.COMPLETED,
            summary="Mismatched confidence test",
            verdict=UnifiedVerdict.BUILD,
            confidence=ConfidenceLevel.HIGH,
            confidence_assessment=ConfidenceAssessment(
                level=ConfidenceLevel.LOW,
                source_reliability_summary="Single source",
                independent_evidence_count=1,
                rationale="Should fail because top-level confidence is HIGH.",
            ),
            started_at=datetime(2026, 12, 10, 9, 0, tzinfo=UTC),
            completed_at=datetime(2026, 12, 10, 9, 5, tzinfo=UTC),
        )
