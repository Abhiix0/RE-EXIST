"""Deterministic PRD rubric, independent confidence and all nine verdicts."""

from datetime import UTC, datetime

import pytest

from reexist.models import (
    AlternativeSolution,
    ClaimEpistemicStatus,
    CompetitorAssessment,
    ConfidenceAssessment,
    ConfidenceLevel,
    DemandAssessment,
    EvidenceRecord,
    EvidenceReliability,
    FeasibilityAssessment,
    FeasibilityStatus,
    InvestigationMode,
    InvestigationResult,
    InvestigationStatus,
    MaintenanceStatus,
    OpportunityAssessment,
    ProblemCluster,
    Risk,
    ScoreBreakdown,
    ScoreDimension,
    SourceMetadata,
    SourceType,
    UnifiedVerdict,
)
from reexist.scoring import ConfidenceEvaluator, OpportunityScorer, VerdictResolver

_START = datetime(2026, 10, 1, tzinfo=UTC)


def _evidence(index: int, **kwargs):
    data = {
        "evidence_id": f"e-{index}",
        "investigation_id": "inv",
        "source_url": f"https://example.com/items/{index}",
        "source_type": SourceType.GITHUB_ISSUE if index % 2 else SourceType.FORUM,
        "reliability": EvidenceReliability.HIGH,
        "claim": f"Observed workaround report {index}.",
        "extract": f"Developer {index} reports a workaround for the failing workflow.",
        "published_at": _START,
        "retrieved_at": _START,
    } | kwargs
    return EvidenceRecord.model_validate(data)


def _result(
    *,
    mode=InvestigationMode.BEFORELIFE,
    verdict=UnifiedVerdict.INVESTIGATE,
    evidence=None,
    **kwargs,
):
    return InvestigationResult(
        request_id="req",
        mode=mode,
        verdict=verdict,
        summary="Scoring fixture",
        status=InvestigationStatus.COMPLETED,
        started_at=_START,
        completed_at=_START,
        evidence=evidence or [],
        **kwargs,
    )


def _feasibility(**kwargs):
    return FeasibilityAssessment.model_validate(
        {
            "status": FeasibilityStatus.FEASIBLE,
            "technical_summary": "Bounded implementation.",
            "is_license_compatible": True,
            "estimated_effort": "1-3 weeks",
        }
        | kwargs
    )


def _assessment(evidence, *, sufficient=False):
    refs = [item.to_reference() for item in evidence]
    return OpportunityAssessment(
        primary_cluster=ProblemCluster(
            cluster_id="cluster",
            canonical_title="CLI portability",
            summary="CLI portability remains a recurring problem.",
            member_problem_ids=["one"],
            independent_source_count=1,
        ),
        demand=DemandAssessment(
            cluster_id="cluster",
            independent_reports=len(refs),
            evidence_diversity_count=2,
            recency_summary="Current reports.",
            latest_evidence_at=_START,
            demand_signal_strength=ConfidenceLevel.HIGH,
            demand_rationale="Repeated reports from independent developers.",
            supporting_evidence_refs=refs,
            is_unresolved=True,
        ),
        competitors=CompetitorAssessment(
            market_saturation_summary="Compared available replacements.",
            defensible_gaps=["Windows support"],
            existing_solutions_sufficient=sufficient,
            evidence_refs=refs,
        ),
    )


@pytest.mark.parametrize(
    ("field", "expected"),
    [
        ("demand_evidence_score", 90),
        ("unmet_need_score", 85),
        ("technical_feasibility_score", 90),
        ("competitive_differentiation_score", 85),
        ("effort_feasibility_score", 80),
        ("long_term_usefulness_score", 80),
        ("weighted_total", 86),
    ],
)
def test_beforelife_dimensions(field: str, expected: int) -> None:
    evidence = [_evidence(i) for i in range(5)]
    result = _result(
        evidence=evidence, beforelife_assessment=_assessment(evidence), feasibility=_feasibility()
    )
    scored = OpportunityScorer().score_opportunity(result)
    assert getattr(scored, field) == expected
    assert not scored.missing_dimensions
    assert "e-0" in scored.dimension_rationales[ScoreDimension.DEMAND_EVIDENCE]


@pytest.mark.parametrize("mode", list(InvestigationMode))
def test_no_evidence_leaves_dimensions_unknown(mode: InvestigationMode) -> None:
    score = OpportunityScorer().score_opportunity(_result(mode=mode))
    assert score.weighted_total is None
    assert set(score.missing_dimensions) == set(ScoreDimension)


@pytest.mark.parametrize(
    ("status", "expected", "total"),
    [
        (FeasibilityStatus.INFEASIBLE, 15, 43),
        (FeasibilityStatus.CONDITIONALLY_FEASIBLE, 65, 53),
        (FeasibilityStatus.FEASIBLE, 90, 58),
        (FeasibilityStatus.UNKNOWN, None, None),
    ],
)
def test_neutral_imputation(status, expected, total) -> None:
    scored = OpportunityScorer().score_opportunity(
        _result(feasibility=_feasibility(status=status, estimated_effort=None))
    )
    assert scored.technical_feasibility_score == expected
    assert scored.weighted_total == total


@pytest.mark.parametrize(
    ("estimate", "value"), [("5 days", 90), ("3-6 weeks", 65), ("3+ weeks", 45), ("unknown", None)]
)
def test_effort_bands(estimate, value) -> None:
    score = OpportunityScorer().score_opportunity(
        _result(feasibility=_feasibility(estimated_effort=estimate))
    )
    assert score.effort_feasibility_score == value


@pytest.mark.parametrize(
    ("evidence", "demand"),
    [
        ([_evidence(0), _evidence(1), _evidence(2)], 85),
        ([_evidence(0), _evidence(1)], 75),
        ([_evidence(0, published_at=datetime(2020, 1, 1, tzinfo=UTC))], 60),
        ([_evidence(0, is_contradictory=True)], 25),
        ([_evidence(0), _evidence(1, is_contradictory=True)], 55),
        ([_evidence(0, source_type=SourceType.PYPI_PACKAGE)], None),
    ],
)
def test_afterlife_uses_surviving_demand_signals(evidence, demand) -> None:
    scored = OpportunityScorer().score_opportunity(
        _result(mode=InvestigationMode.AFTERLIFE, evidence=evidence)
    )
    assert scored.demand_evidence_score == demand


@pytest.mark.parametrize(
    ("count", "expected"),
    [
        (0, ConfidenceLevel.INSUFFICIENT),
        (1, ConfidenceLevel.LOW),
        (2, ConfidenceLevel.MODERATE),
        (4, ConfidenceLevel.MODERATE),
        (5, ConfidenceLevel.HIGH),
    ],
)
def test_confidence_bands_and_score_independence(count, expected) -> None:
    evidence = [_evidence(i) for i in range(count)]
    evaluator = ConfidenceEvaluator()
    a = evaluator.evaluate_confidence(_result(evidence=evidence, opportunity_score=0))
    b = evaluator.evaluate_confidence(_result(evidence=evidence, opportunity_score=100))
    assert a == b
    assert a.level is expected
    assert a.independent_evidence_count == count


@pytest.mark.parametrize(
    ("records", "expected", "count"),
    [
        ([_evidence(0), _evidence(1, is_contradictory=True)], ConfidenceLevel.LOW, 2),
        (
            [
                _evidence(0),
                _evidence(1, is_contradictory=True),
                _evidence(2, is_contradictory=True),
            ],
            ConfidenceLevel.INSUFFICIENT,
            3,
        ),
        (
            [_evidence(0, is_contradictory=True), _evidence(1, is_contradictory=True)],
            ConfidenceLevel.MODERATE,
            2,
        ),
        (
            [_evidence(0), _evidence(1, source_url="https://example.com/items/0")],
            ConfidenceLevel.LOW,
            1,
        ),
        (
            [_evidence(0), _evidence(1, extract=_evidence(0).extract)],
            ConfidenceLevel.LOW,
            1,
        ),
        (
            [_evidence(0, epistemic_status=ClaimEpistemicStatus.UNVERIFIED_ASSUMPTION)],
            ConfidenceLevel.INSUFFICIENT,
            0,
        ),
        (
            [
                _evidence(0, reliability=EvidenceReliability.UNKNOWN),
                _evidence(1, reliability=EvidenceReliability.LOW),
            ],
            ConfidenceLevel.LOW,
            2,
        ),
        (
            [_evidence(i, source_type=SourceType.GITHUB_ISSUE) for i in range(5)],
            ConfidenceLevel.MODERATE,
            5,
        ),
    ],
)
def test_confidence_discounts_weak_duplicated_or_conflicting_evidence(
    records, expected, count
) -> None:
    confidence = ConfidenceEvaluator().evaluate_confidence(_result(evidence=records))
    assert confidence.level is expected
    assert confidence.independent_evidence_count == count


def test_same_author_on_one_platform_counts_once() -> None:
    records = [
        _evidence(
            i,
            metadata=SourceMetadata(
                source_url=f"https://example.com/items/{i}",
                source_type=SourceType.GITHUB_ISSUE,
                author_handle="same-user",
            ),
        )
        for i in range(4)
    ]
    assert (
        ConfidenceEvaluator()
        .evaluate_confidence(_result(evidence=records))
        .independent_evidence_count
        == 1
    )


@pytest.mark.parametrize(
    ("mode", "hint", "total", "level", "expected"),
    [
        ("beforelife", "build", 85, "moderate", "build"),
        ("afterlife", "revive", 82, "high", "revive"),
        ("afterlife", "modernize", 64, "moderate", "modernize"),
        ("compare", "reimagine", 68, "moderate", "reimagine"),
        ("explore", "reimagine", 68, "high", "reimagine"),
        ("beforelife", "build", 62, "low", "prototype"),
        ("beforelife", "build", 62, "moderate", "prototype"),
        ("beforelife", "build", 95, "insufficient", "investigate"),
        ("afterlife", "preserve", 45, "high", "preserve"),
        ("afterlife", "revive", 49, "high", "pass"),
        ("afterlife", "revive", 75, "low", "investigate"),
        ("afterlife", "revive", 69, "moderate", "prototype"),
        ("afterlife", "modernize", 70, "moderate", "investigate"),
    ],
)
def test_strategy_matrix(mode, hint, total, level, expected) -> None:
    evidence = [_evidence(0)]
    result = _result(
        mode=InvestigationMode(mode),
        verdict=UnifiedVerdict(hint),
        evidence=evidence,
        feasibility=_feasibility(evidence_refs=[evidence[0].to_reference()]),
    )
    # COMPARE redesign is tested with a modest effective unmet-need signal.
    score = ScoreBreakdown(
        demand_evidence_score=80,
        unmet_need_score=85 if expected == "build" else 60,
        weighted_total=total,
    )
    confidence = ConfidenceAssessment(
        level=ConfidenceLevel(level),
        source_reliability_summary="Fixture.",
        independent_evidence_count=1,
        rationale="Controlled confidence fixture.",
    )
    verdict = VerdictResolver().resolve_verdict(result, score, confidence)
    assert verdict.verdict is UnifiedVerdict(expected)
    assert verdict.confidence is confidence.level
    assert verdict.key_evidence_refs[0].evidence_id == "e-0"
    assert verdict.eligibility_gate_passed
    assert verdict.rationale


@pytest.mark.parametrize(
    ("feasibility", "expected", "eligible"),
    [
        (_feasibility(is_license_compatible=False), UnifiedVerdict.PASS, False),
        (_feasibility(is_license_compatible=None), UnifiedVerdict.INVESTIGATE, False),
        (_feasibility(status=FeasibilityStatus.INFEASIBLE), UnifiedVerdict.PASS, False),
        (_feasibility(blockers=["Known blocker"]), UnifiedVerdict.PASS, False),
        (_feasibility(status=FeasibilityStatus.UNKNOWN), UnifiedVerdict.INVESTIGATE, False),
        (_feasibility(), UnifiedVerdict.EXTEND, True),
    ],
)
def test_gates_and_maintained_alternative(feasibility, expected, eligible) -> None:
    evidence = [_evidence(i) for i in range(5)]
    result = _result(
        evidence=evidence,
        feasibility=feasibility,
        unknowns=["Adoption barriers require confirmation."],
        alternatives=[
            AlternativeSolution(
                name="Maintained",
                maintenance_status=MaintenanceStatus.ACTIVE,
                summary="A maintained replacement.",
                gaps=["Windows integration"],
                evidence_refs=[evidence[1].to_reference()],
            )
        ],
    )
    confidence = ConfidenceEvaluator().evaluate_confidence(result)
    score = OpportunityScorer().score_opportunity(result)
    verdict = VerdictResolver().resolve_verdict(result, score, confidence)
    assert verdict.verdict is expected
    assert verdict.eligibility_gate_passed is eligible
    assert {ref.evidence_id for ref in verdict.key_evidence_refs} <= {
        item.evidence_id for item in evidence
    }
    assert verdict.unresolved_uncertainties


@pytest.mark.parametrize("status", [InvestigationStatus.FAILED, InvestigationStatus.CANCELLED])
def test_terminated_execution_takes_precedence_over_positive_findings(status) -> None:
    evidence = [_evidence(i) for i in range(5)]
    complete = _result(
        verdict=UnifiedVerdict.BUILD,
        evidence=evidence,
        feasibility=_feasibility(),
        beforelife_assessment=_assessment(evidence),
    )
    from reexist.models import InvestigationError

    result = InvestigationResult.model_validate(
        {
            **complete.model_dump(),
            "status": status,
            "errors": [
                InvestigationError(
                    code="FOUNDATION_STOPPED", component="fixture", message="Investigation stopped."
                ).model_dump()
            ],
        }
    )
    confidence = ConfidenceEvaluator().evaluate_confidence(result)
    score = OpportunityScorer().score_opportunity(result)
    verdict = VerdictResolver().resolve_verdict(result, score, confidence)

    assert confidence.independent_evidence_count == 5
    assert confidence.level is ConfidenceLevel.MODERATE
    assert score.weighted_total is not None and score.weighted_total >= 70
    assert verdict.verdict is UnifiedVerdict.INVESTIGATE
    assert verdict.key_evidence_refs


def test_high_confidence_pass_is_possible() -> None:
    evidence = [_evidence(i) for i in range(5)]
    result = _result(
        evidence=evidence,
        feasibility=_feasibility(),
        beforelife_assessment=_assessment(evidence, sufficient=True),
        risks=[Risk(title="Maintenance burden", description="High ongoing maintenance.")],
    )
    confidence = ConfidenceEvaluator().evaluate_confidence(result)
    score = OpportunityScorer().score_opportunity(result)
    verdict = VerdictResolver().resolve_verdict(result, score, confidence)
    assert score.long_term_usefulness_score == 35
    assert verdict.verdict is UnifiedVerdict.PASS
    assert verdict.confidence is ConfidenceLevel.HIGH


@pytest.mark.parametrize("missing", [False, True])
def test_unsupported_critical_claim_caps_confidence(missing: bool) -> None:
    reliable = [_evidence(i) for i in range(5)]
    assumption = _evidence(8, epistemic_status=ClaimEpistemicStatus.UNVERIFIED_ASSUMPTION)
    result = _result(
        evidence=reliable if missing else [*reliable, assumption],
        feasibility=_feasibility(evidence_refs=[assumption.to_reference()]),
    )
    confidence = ConfidenceEvaluator().evaluate_confidence(result)
    assert confidence.level is ConfidenceLevel.INSUFFICIENT
    assert confidence.independent_evidence_count == 5
    assert any("lack source-backed evidence" in item for item in confidence.missing_information)


def test_weight_sensitivity_preserves_strong_creation_over_solved_problem() -> None:
    scorer = OpportunityScorer()
    records = [_evidence(index) for index in range(1, 6)]
    strong = _result(evidence=records, beforelife_assessment=_assessment(records))
    solved = _result(evidence=records, beforelife_assessment=_assessment(records, sufficient=True))
    scores = [scorer.score_opportunity(result) for result in (strong, solved)]

    def adjusted_total(score: ScoreBreakdown, demand_shift: float) -> float:
        weights = dict(score.weights)
        weights[ScoreDimension.DEMAND_EVIDENCE] += demand_shift
        weights[ScoreDimension.UNMET_NEED] -= demand_shift
        measurements = {
            ScoreDimension.DEMAND_EVIDENCE: score.demand_evidence_score,
            ScoreDimension.UNMET_NEED: score.unmet_need_score,
            ScoreDimension.TECHNICAL_FEASIBILITY: score.technical_feasibility_score,
            ScoreDimension.COMPETITIVE_DIFFERENTIATION: score.competitive_differentiation_score,
            ScoreDimension.EFFORT_FEASIBILITY: score.effort_feasibility_score,
            ScoreDimension.LONG_TERM_USEFULNESS: score.long_term_usefulness_score,
        }
        return sum(
            weights[dimension] * (50 if value is None else value)
            for dimension, value in measurements.items()
        )

    for shift in (-0.05, 0.0, 0.05):
        assert adjusted_total(scores[0], shift) > adjusted_total(scores[1], shift)
    assert scorer.score_opportunity(_result()).weighted_total is None


def test_stale_demand_limits_high_confidence_without_downgrading_technical_evidence() -> None:
    updated = [_evidence(index) for index in range(1, 6)]
    older = datetime(2025, 1, 1, tzinfo=UTC)
    stale = [record.model_copy(update={"published_at": older}) for record in updated]
    evaluator = ConfidenceEvaluator()
    assert (
        evaluator.evaluate_confidence(
            _result(evidence=updated, beforelife_assessment=_assessment(updated))
        ).level
        is ConfidenceLevel.HIGH
    )
    uncertain = evaluator.evaluate_confidence(
        _result(evidence=stale, beforelife_assessment=_assessment(stale))
    )
    assert uncertain.level is ConfidenceLevel.MODERATE
    assert any("recent publication date" in item for item in uncertain.missing_information)
    technical_confidence = evaluator.evaluate_confidence(
        _result(mode=InvestigationMode.AFTERLIFE, evidence=stale)
    )
    assert technical_confidence.level is ConfidenceLevel.HIGH


def test_unattributed_alternative_gap_cannot_justify_extend() -> None:
    evidence = _evidence(1)
    fake_reference = evidence.to_reference().model_copy(
        update={"source_url": _evidence(2).source_url}
    )
    alternative = AlternativeSolution(
        name="Lockfile tool",
        summary="Actively maintained lockfile checker.",
        maintenance_status=MaintenanceStatus.ACTIVE,
        gaps=["Windows support"],
        evidence_refs=[fake_reference],
    )
    result = _result(evidence=[evidence], alternatives=[alternative], feasibility=_feasibility())
    confidence = ConfidenceAssessment(
        level=ConfidenceLevel.MODERATE,
        source_reliability_summary="One relevant source was verified.",
        independent_evidence_count=1,
        rationale="The technical context supports a limited assessment.",
    )
    verdict = VerdictResolver().resolve_verdict(result, ScoreBreakdown(), confidence)
    assert verdict.verdict is UnifiedVerdict.INVESTIGATE


def test_comparison_preserves_tradeoffs_from_an_unselected_recovery_option() -> None:
    from reexist.afterlife.investigation.models import AfterlifeCandidateReport
    from reexist.agent.strategy_assessments import evaluate_strategies

    evidence = _evidence(1)
    beforelife = _result(evidence=[evidence])
    afterlife = _result(mode=InvestigationMode.AFTERLIFE, evidence=[evidence])
    result = _result(mode=InvestigationMode.COMPARE, evidence=[evidence])
    report = AfterlifeCandidateReport.model_validate(
        {
            "repository": "org/tool",
            "recovery": {
                "repository": "org/tool",
                "technical_summary": "The current runtime requires changes.",
                "strategy_options": [
                    {
                        "strategy": "modernize",
                        "suitability_summary": "Repair an outdated integration before deployment.",
                        "pros": ["Removes legacy runtime dependence."],
                        "cons": ["Requires compatibility tests."],
                    }
                ],
            },
        }
    )
    options = evaluate_strategies(result, beforelife, afterlife, recovery_report=report)
    modernization = next(item for item in options if item.strategy is UnifiedVerdict.MODERNIZE)
    assert modernization.repository == "org/tool"
    assert modernization.score is None
    assert modernization.tradeoffs == [
        "Removes legacy runtime dependence.",
        "Requires compatibility tests.",
    ]
