"""Adapter mapping AFTERLIFE outputs into the shared InvestigationResult contract."""

from __future__ import annotations

from reexist.afterlife.history import ForkClassification
from reexist.afterlife.investigation.evidence import aggregate_evidence
from reexist.afterlife.investigation.models import AfterlifeInvestigationOutput
from reexist.models import (
    AlternativeSolution,
    ConfidenceLevel,
    InvestigationRequest,
    InvestigationResult,
    InvestigationStatus,
    MaintenanceStatus,
    UnifiedVerdict,
    utc_now,
)


def to_shared_investigation_result(
    request: InvestigationRequest,
    output: AfterlifeInvestigationOutput,
) -> InvestigationResult:
    """Adapt AfterlifeInvestigationOutput into shared InvestigationResult without fake scores."""
    primary = output.candidate_reports[0] if output.candidate_reports else None

    feasibility = primary.recovery.to_shared_feasibility() if primary and primary.recovery else None
    risks = primary.recovery.to_shared_risks() if primary and primary.recovery else []

    alternatives: list[AlternativeSolution] = []
    if primary and primary.history:
        for fork in primary.history.successors.candidates:
            if fork.classification in {
                ForkClassification.EXPLICIT_SUCCESSOR,
                ForkClassification.POTENTIALLY_MAINTAINED_FORK,
            }:
                alternatives.append(
                    AlternativeSolution(
                        name=fork.full_name,
                        url=fork.html_url,
                        maintenance_status=MaintenanceStatus.ACTIVE
                        if fork.classification == ForkClassification.EXPLICIT_SUCCESSOR
                        else MaintenanceStatus.LOW_ACTIVITY,
                        summary=fork.rationale,
                    )
                )

    evidence, _ = aggregate_evidence(
        output.evidence,
        *(rep.evidence for rep in output.candidate_reports),
    )

    verdict: UnifiedVerdict | None = None
    verdict_rationale: str | None = None
    if output.status == InvestigationStatus.COMPLETED:
        if primary and primary.recovery:
            rec_opt = next(
                (opt for opt in primary.recovery.strategy_options if opt.recommended),
                None,
            )
            verdict = rec_opt.strategy if rec_opt else UnifiedVerdict.INVESTIGATE
        else:
            verdict = UnifiedVerdict.INVESTIGATE
        verdict_rationale = (
            "Provisional AFTERLIFE recommendation; global scoring and final verdict "
            "await shared scoring/agent modules."
        )

    summary_parts = [f"AFTERLIFE investigation ({output.status.value})"]
    if primary is not None:
        summary_parts.append(f"primary={primary.repository}")
        if primary.dormancy is not None:
            summary_parts.append(f"maintenance={primary.dormancy.status.value}")
        if primary.demand is not None:
            summary_parts.append(f"demand={primary.demand.status.value}")
        if primary.recovery is not None:
            summary_parts.append(f"feasibility={primary.recovery.feasibility_status.value}")

    completed_at = output.completed_at
    if output.status == InvestigationStatus.COMPLETED and completed_at is None:
        completed_at = utc_now()

    return InvestigationResult(
        investigation_id=output.investigation_id,
        request_id=request.request_id,
        mode=request.mode,
        status=output.status,
        summary="; ".join(summary_parts) + ".",
        verdict=verdict,
        verdict_rationale=verdict_rationale,
        confidence=ConfidenceLevel.INSUFFICIENT,
        opportunity_score=None,
        feasibility=feasibility,
        alternatives=alternatives,
        risks=risks,
        evidence=evidence,
        unknowns=list(output.unknowns),
        errors=list(output.errors),
        partial_info=output.partial_info,
        started_at=output.started_at,
        completed_at=completed_at,
    )
