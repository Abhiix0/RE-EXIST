from reexist.agent.synthesis import reconcile_evidence
from reexist.models import EvidenceRecord


def test_source_collisions_are_quarantined_and_counterevidence_is_preserved() -> None:
    evidence = EvidenceRecord(
        evidence_id="claim",
        investigation_id="run",
        source_url="https://example.org/original",
        source_type="web_page",
        claim="Integration is currently supported.",
        extract="The latest release includes integration support.",
    )
    adverse = evidence.model_copy(update={"is_contradictory": True})
    unrelated = EvidenceRecord.model_validate(
        {**evidence.model_dump(), "source_url": "https://example.org/different"}
    )
    assert reconcile_evidence([[evidence], [adverse]]) == ([adverse], [])
    records, unknowns = reconcile_evidence([[evidence], [unrelated]])
    assert records == []
    assert unknowns == ["Evidence identifier claim has conflicting source attribution."]


def test_comparison_preserves_all_strategies_even_without_recovery_findings() -> None:
    from test_repository_search import problem_result

    from reexist.agent.strategy_assessments import evaluate_strategies
    from reexist.models import InvestigationResult, UnifiedVerdict
    from reexist.models.investigation import StrategyApplicability

    beforelife = problem_result()
    afterlife = InvestigationResult.model_validate(
        {
            "request_id": "run",
            "mode": "afterlife",
            "status": "partial",
            "summary": "No repository was verified.",
            "partial_info": {"is_partial": True},
        }
    )
    merged = beforelife.model_copy(update={"mode": "compare"})
    assessments = {
        item.strategy: item for item in evaluate_strategies(merged, beforelife, afterlife)
    }
    assert set(assessments) == set(UnifiedVerdict)
    assert assessments[UnifiedVerdict.BUILD].applicability is StrategyApplicability.INSUFFICIENT
    assert assessments[UnifiedVerdict.BUILD].demand == beforelife.beforelife_assessment.demand
    assert assessments[UnifiedVerdict.REVIVE].applicability is StrategyApplicability.NOT_APPLICABLE
    assert assessments[UnifiedVerdict.REVIVE].score is None
    assert assessments[UnifiedVerdict.INVESTIGATE].applicability is StrategyApplicability.ELIGIBLE


def test_recovery_does_not_treat_unknown_or_denied_license_as_permission() -> None:
    from test_repository_search import problem_result

    from reexist.agent.strategy_assessments import evaluate_strategies
    from reexist.models import InvestigationResult, UnifiedVerdict
    from reexist.models.investigation import StrategyApplicability

    beforelife = problem_result()
    record = beforelife.evidence[0]
    merged = beforelife.model_copy(update={"mode": "compare"})
    payload = {
        "request_id": "run",
        "mode": "afterlife",
        "status": "completed",
        "summary": "Dormant software could be technically recovered.",
        "verdict": "revive",
        "started_at": "2026-01-01T00:00:00Z",
        "completed_at": "2026-01-02T00:00:00Z",
        "evidence": [record],
        "opportunity_verdict": {
            "verdict": "revive",
            "rationale": "The current findings suggest technical recovery.",
            "confidence": "moderate",
            "key_evidence_refs": [record.to_reference()],
        },
    }
    for permission, expected in (
        (None, StrategyApplicability.INSUFFICIENT),
        (False, StrategyApplicability.BLOCKED),
        (True, StrategyApplicability.ELIGIBLE),
    ):
        afterlife = InvestigationResult.model_validate(
            {
                **payload,
                "feasibility": {
                    "status": "feasible",
                    "technical_summary": "Technical recovery is feasible.",
                    "is_license_compatible": permission,
                },
            }
        )
        assessed = next(
            item
            for item in evaluate_strategies(merged, beforelife, afterlife)
            if item.strategy is UnifiedVerdict.REVIVE
        )
        assert assessed.applicability is expected


def test_comparative_verdict_prefers_adequate_existing_solution_over_higher_score() -> None:
    from reexist.models import (
        ConfidenceAssessment,
        InvestigationResult,
        ScoreBreakdown,
        UnifiedVerdict,
    )
    from reexist.models.investigation import StrategyApplicability, StrategyAssessment
    from reexist.scoring import VerdictResolver

    result = InvestigationResult.model_validate(
        {
            "request_id": "run",
            "mode": "compare",
            "status": "completed",
            "summary": "Both foundations compared viable options.",
            "verdict": "investigate",
            "completed_at": "2026-01-02T00:00:00Z",
            "started_at": "2026-01-01T00:00:00Z",
        }
    )
    result.strategy_assessments = [
        StrategyAssessment(
            strategy=UnifiedVerdict.BUILD,
            applicability=StrategyApplicability.ELIGIBLE,
            rationale="Building is technically feasible.",
            score=ScoreBreakdown(weighted_total=93),
        ),
        StrategyAssessment(
            strategy=UnifiedVerdict.PASS,
            applicability=StrategyApplicability.ELIGIBLE,
            rationale="An evaluated maintained solution meets the need.",
        ),
        StrategyAssessment(
            strategy=UnifiedVerdict.INVESTIGATE,
            applicability=StrategyApplicability.ELIGIBLE,
            rationale="Review remaining evidence and uncertainties.",
        ),
    ]
    confidence = ConfidenceAssessment.model_validate(
        {
            "level": "moderate",
            "source_reliability_summary": "Two independent sources.",
            "independent_evidence_count": 2,
            "rationale": "Coverage and support were verified.",
        }
    )
    resolver = VerdictResolver()
    verdict = resolver.resolve_comparison(result, confidence)
    assert verdict.verdict is UnifiedVerdict.PASS
    assert UnifiedVerdict.BUILD in verdict.rejected_strategies
    disputed = confidence.model_copy(update={"contradiction_count": 1})
    assert resolver.resolve_comparison(result, disputed).verdict is UnifiedVerdict.INVESTIGATE
