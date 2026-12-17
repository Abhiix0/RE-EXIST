"""Deterministic projection from investigation products to a dossier."""

from __future__ import annotations

from reexist.dossiers.models import (
    DossierDiagnostic,
    DossierFinding,
    DossierRecommendation,
    OpportunityDossier,
)
from reexist.models import ClaimEpistemicStatus, InvestigationMode, InvestigationResult
from reexist.models.enums import InvestigationStatus


def _recommendation(result: InvestigationResult) -> DossierRecommendation | None:
    if result.opportunity_verdict is not None:
        assessment = result.opportunity_verdict
        return DossierRecommendation(
            strategy=assessment.verdict,
            basis="shared_agent",
            rationale=assessment.rationale,
            assessment=assessment,
        )
    if result.verdict is None:
        return None
    return DossierRecommendation(
        strategy=result.verdict,
        basis="preliminary",
        rationale=result.verdict_rationale,
    )


def _next_actions(result: InvestigationResult, unknowns: list[str]) -> list[str]:
    actions: list[str] = []
    if result.status is not InvestigationStatus.COMPLETED or result.partial_info.is_partial:
        actions.append(
            "Review the incomplete investigation stages before committing to a strategy."
        )
    if result.feasibility is not None:
        actions.extend(f"Resolve blocker: {blocker}" for blocker in result.feasibility.blockers)
    actions.extend(
        risk.mitigation for risk in result.risks if risk.is_blocker and risk.mitigation is not None
    )
    actions.extend(f"Verify: {issue}" for issue in unknowns[:3])
    return list(dict.fromkeys(actions))


def assemble_dossier(
    result: InvestigationResult,
    *,
    objective: str | None = None,
    target_repository: str | None = None,
) -> OpportunityDossier:
    """Assemble a report from published findings without running research or scoring."""
    feasibility = result.feasibility
    assessment = result.beforelife_assessment
    opportunity_id = (
        assessment.opportunity_id
        if result.mode is InvestigationMode.BEFORELIFE and assessment is not None
        else result.investigation_id
    )
    unknowns = list(
        dict.fromkeys(
            [
                *result.unknowns,
                *(feasibility.unknown_factors if feasibility else ()),
            ]
        )
    )
    return OpportunityDossier(
        investigation_id=result.investigation_id,
        request_id=result.request_id,
        opportunity_id=opportunity_id,
        mode=result.mode,
        status=result.status,
        objective=objective,
        target_repository=target_repository,
        executive_summary=result.summary,
        started_at=result.started_at,
        completed_at=result.completed_at,
        partial_info=result.partial_info,
        recommendation=_recommendation(result),
        confidence=result.confidence,
        confidence_assessment=result.confidence_assessment,
        opportunity_score=result.opportunity_score,
        score_breakdown=result.score_breakdown,
        feasibility=feasibility,
        alternatives=result.alternatives,
        risks=result.risks,
        assumptions=[
            DossierFinding(
                label="Unverified assumption",
                detail=record.claim,
                evidence_refs=[record.to_reference()],
            )
            for record in result.evidence
            if record.epistemic_status is ClaimEpistemicStatus.UNVERIFIED_ASSUMPTION
        ],
        unknowns=unknowns,
        next_actions=_next_actions(result, unknowns),
        evidence=result.evidence,
        diagnostics=[
            DossierDiagnostic(code=error.code, component=error.component, retryable=error.retryable)
            for error in result.errors
        ],
    ).model_copy(deep=True)
