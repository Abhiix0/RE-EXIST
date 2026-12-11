"""Adversarial validation and evidence-backed opportunity rejection for BEFORELIFE."""

from __future__ import annotations

from uuid import uuid4

from pydantic import Field

from reexist.models import (
    ClaimEpistemicStatus,
    CompetitorAssessment,
    ConfidenceLevel,
    DemandAssessment,
    EvidenceRecord,
    EvidenceReliability,
    FeasibilityAssessment,
    FeasibilityStatus,
    InvestigationError,
    ReexistBaseModel,
    SourceType,
    UnifiedVerdict,
)
from reexist.tools.research import SearchRequest, WebSearchProvider, sanitize_untrusted_text


class AdversarialValidationResult(ReexistBaseModel):
    """Counter-evidence and rejection recommendation produced by BL-06."""

    counter_arguments: list[str] = Field(default_factory=list)
    contradictory_evidence: list[EvidenceRecord] = Field(default_factory=list)
    errors: list[InvestigationError] = Field(default_factory=list)
    should_reject: bool = Field(default=False)
    rejection_reasons: list[str] = Field(default_factory=list)
    recommended_verdict: UnifiedVerdict | None = Field(default=None)


class AdversarialValidator:
    """Actively challenges every opportunity to prevent weak or duplicate builds."""

    def __init__(self, *, web_search: WebSearchProvider | None = None) -> None:
        self._web_search = web_search

    async def validate(
        self,
        topic: str,
        *,
        investigation_id: str,
        demand: DemandAssessment,
        competitors: CompetitorAssessment,
        feasibility: FeasibilityAssessment | None = None,
        zero_cost_required: bool = True,
    ) -> AdversarialValidationResult:
        """Challenge demand, differentiation, alternatives, and feasibility."""
        counter_arguments: list[str] = list(competitors.adversarial_counter_arguments)
        contradictory_evidence: list[EvidenceRecord] = []
        errors: list[InvestigationError] = []
        rejection_reasons: list[str] = []

        # 1. Existing adequate alternatives
        if competitors.existing_solutions_sufficient is True:
            reason = (
                "At least one active open-source/free alternative addresses the problem "
                "without observed critical gaps."
            )
            counter_arguments.append(reason)
            rejection_reasons.append(reason)
        elif competitors.solutions_evaluated and not competitors.defensible_gaps:
            reason = "Existing solutions discovered with no verified defensible differentiation."
            counter_arguments.append(reason)
            rejection_reasons.append(reason)

        # 2. Weak or unresolved-uncertain demand
        if demand.is_unresolved is False:
            reason = "Evidence indicates the underlying problem is already resolved."
            counter_arguments.append(reason)
            rejection_reasons.append(reason)
        elif demand.demand_signal_strength == ConfidenceLevel.INSUFFICIENT:
            counter_arguments.append("Demand signal is insufficient for a build commitment.")
        elif demand.independent_reports < 2:
            counter_arguments.append(
                "Only 1 independent report observed; demand may be isolated or temporary."
            )

        if demand.contradictory_evidence_refs:
            counter_arguments.append(
                f"{len(demand.contradictory_evidence_refs)} contradictory signal(s) found."
            )

        # 3. Feasibility & cost constraints
        if feasibility is not None:
            if feasibility.status == FeasibilityStatus.INFEASIBLE:
                reason = "Technical or legal feasibility assessment is INFEASIBLE."
                counter_arguments.append(reason)
                rejection_reasons.append(reason)
            if feasibility.is_license_compatible is False:
                reason = "Incompatible licensing constraints block creation/integration."
                counter_arguments.append(reason)
                rejection_reasons.append(reason)
            if (
                zero_cost_required
                and feasibility.estimated_monthly_cost_usd is not None
                and feasibility.estimated_monthly_cost_usd > 0.0
            ):
                reason = (
                    f"Estimated monthly cost (${feasibility.estimated_monthly_cost_usd:.2f}) "
                    "violates zero-mandatory-cost constraint."
                )
                counter_arguments.append(reason)
                rejection_reasons.append(reason)

        # 4. Bounded adversarial web search for counter-evidence
        if self._web_search is not None:
            web_res = await self._web_search.search(
                SearchRequest(query=f"{topic} already solved built-in alternative", max_results=3)
            )
            errors.extend(web_res.errors)
            for hit in web_res.hits:
                clean_title, _ = sanitize_untrusted_text(hit.title, max_chars=200)
                clean_snip, _ = sanitize_untrusted_text(hit.snippet or hit.title, max_chars=500)
                lower = f"{clean_title} {clean_snip}".lower()
                if any(
                    cue in lower
                    for cue in ("built-in", "solved", "standard library", "already", "native")
                ):
                    ev = EvidenceRecord(
                        evidence_id=f"ev-adv-{uuid4().hex[:10]}",
                        investigation_id=investigation_id,
                        source_url=hit.url,
                        source_type=SourceType.WEB_PAGE,
                        retrieved_at=hit.retrieved_at,
                        claim=f"Adversarial counter-signal: {clean_title}.",
                        extract=clean_snip,
                        epistemic_status=ClaimEpistemicStatus.VERIFIED_OBSERVATION,
                        reliability=EvidenceReliability.MODERATE,
                        is_contradictory=True,
                    )
                    contradictory_evidence.append(ev)
                    counter_arguments.append(f"Counter-evidence found: {clean_title}")

        should_reject = bool(rejection_reasons)
        recommended_verdict: UnifiedVerdict | None = None
        if should_reject:
            recommended_verdict = UnifiedVerdict.PASS
        elif demand.demand_signal_strength in {ConfidenceLevel.LOW, ConfidenceLevel.INSUFFICIENT}:
            recommended_verdict = UnifiedVerdict.INVESTIGATE

        return AdversarialValidationResult(
            counter_arguments=counter_arguments,
            contradictory_evidence=contradictory_evidence,
            errors=errors,
            should_reject=should_reject,
            rejection_reasons=rejection_reasons,
            recommended_verdict=recommended_verdict,
        )
