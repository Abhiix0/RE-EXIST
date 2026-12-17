"""Eligibility and strategic recommendations from the shared assessment contracts."""

from __future__ import annotations

from reexist.evidence.references import EvidenceIndex
from reexist.models import (
    ConfidenceAssessment,
    ConfidenceLevel,
    FeasibilityStatus,
    InvestigationMode,
    InvestigationResult,
    InvestigationStatus,
    MaintenanceStatus,
    OpportunityVerdict,
    ScoreBreakdown,
    UnifiedVerdict,
)
from reexist.models.investigation import StrategyApplicability
from reexist.scoring.evidence import independent_records

_ACTIONABLE_CONFIDENCE = {ConfidenceLevel.HIGH, ConfidenceLevel.MODERATE}


class VerdictResolver:
    """Resolve a PRD verdict and show why the eligibility and evidence support it."""

    def resolve_comparison(
        self,
        result: InvestigationResult,
        confidence: ConfidenceAssessment,
    ) -> OpportunityVerdict:
        """Select by documented coverage and feasibility without comparing standalone totals."""
        strategies = {assessment.strategy: assessment for assessment in result.strategy_assessments}
        index = EvidenceIndex(result.evidence)
        eligible = {
            strategy
            for strategy, assessment in strategies.items()
            if assessment.applicability is StrategyApplicability.ELIGIBLE
            and any(index.resolve(ref) for ref in assessment.evidence_refs)
        }
        priority = (
            UnifiedVerdict.PASS,
            UnifiedVerdict.EXTEND,
            UnifiedVerdict.REVIVE,
            UnifiedVerdict.MODERNIZE,
            UnifiedVerdict.BUILD,
            UnifiedVerdict.REIMAGINE,
            UnifiedVerdict.PROTOTYPE,
            UnifiedVerdict.PRESERVE,
        )
        can_choose = (
            result.status is InvestigationStatus.COMPLETED
            and confidence.level is not ConfidenceLevel.INSUFFICIENT
            and confidence.contradiction_count == 0
        )
        selected = next(
            (candidate for candidate in priority if can_choose and candidate in eligible),
            UnifiedVerdict.INVESTIGATE,
        )
        assessment = strategies.get(selected)
        if assessment is None:
            return OpportunityVerdict(
                verdict=UnifiedVerdict.INVESTIGATE,
                rationale="The comparison has no validated strategy assessment.",
                confidence=confidence.level,
                unresolved_uncertainties=confidence.missing_information,
                eligibility_gate_passed=False,
            )
        rejected = {
            strategy: (
                f"{selected.value.upper()} takes precedence for the evaluated workflow."
                if strategy in eligible and selected is not UnifiedVerdict.INVESTIGATE
                else item.rationale
            )
            for strategy, item in strategies.items()
            if strategy is not selected
        }
        unknowns = list(dict.fromkeys([*assessment.unknowns, *confidence.missing_information]))
        return OpportunityVerdict(
            verdict=selected,
            rationale=assessment.rationale,
            confidence=confidence.level,
            key_evidence_refs=[ref for ref in assessment.evidence_refs if index.resolve(ref)][:10],
            counterevidence_refs=[
                ref for ref in assessment.counterevidence_refs if index.resolve(ref)
            ][:10],
            rejected_strategies=rejected,
            unresolved_uncertainties=unknowns,
            validation_steps=unknowns[:5],
            eligibility_gate_passed=selected
            not in {UnifiedVerdict.INVESTIGATE, UnifiedVerdict.PASS},
        )

    def resolve_verdict(
        self,
        result: InvestigationResult,
        score: ScoreBreakdown,
        confidence: ConfidenceAssessment,
    ) -> OpportunityVerdict:
        index = EvidenceIndex(result.evidence)
        assessment = result.beforelife_assessment
        feasibility = result.feasibility or (assessment.feasibility if assessment else None)
        competitors = assessment.competitors if assessment else None
        explicit_block = (
            feasibility is not None
            and (
                feasibility.is_license_compatible is False
                or feasibility.status is FeasibilityStatus.INFEASIBLE
                or bool(feasibility.blockers)
            )
        ) or any(risk.is_blocker for risk in result.risks)
        technical_known = feasibility is not None and feasibility.status in {
            FeasibilityStatus.FEASIBLE,
            FeasibilityStatus.CONDITIONALLY_FEASIBLE,
        }
        license_known = feasibility is not None and feasibility.is_license_compatible is True
        eligible = technical_known and license_known and not explicit_block
        uncertainty = list(confidence.missing_information)
        if not technical_known and not explicit_block:
            uncertainty.append("Technical feasibility remains unverified.")
        if not license_known and not explicit_block:
            uncertainty.append("License eligibility remains unverified.")
        if confidence.contradiction_count:
            uncertainty.append("The evidence includes unresolved or adverse observations.")
        if score.missing_dimensions:
            uncertainty.append(
                "Unscored dimensions: " + ", ".join(item.value for item in score.missing_dimensions)
            )
        total = score.weighted_total
        level = confidence.level
        alternatives = [
            alt for alt in result.alternatives if alt.maintenance_status is MaintenanceStatus.ACTIVE
        ]
        synthesis = result.comparison_synthesis
        strategy = result.verdict
        decisions = (
            (
                result.status in {InvestigationStatus.FAILED, InvestigationStatus.CANCELLED},
                UnifiedVerdict.INVESTIGATE,
                "Incomplete execution prevents a final strategic recommendation.",
            ),
            (
                explicit_block,
                UnifiedVerdict.PASS,
                "A documented licensing or technical blocker prevents proceeding.",
            ),
            (
                level is ConfidenceLevel.INSUFFICIENT,
                UnifiedVerdict.INVESTIGATE,
                "More reliable evidence is required to choose a strategy.",
            ),
            (
                result.mode is InvestigationMode.AFTERLIFE
                and strategy is UnifiedVerdict.PRESERVE
                and level in _ACTIONABLE_CONFIDENCE,
                UnifiedVerdict.PRESERVE,
                "The recovery assessment supports retaining stable software.",
            ),
            (
                competitors is not None and competitors.existing_solutions_sufficient is True,
                UnifiedVerdict.PASS,
                "Evaluated alternatives already meet the identified need.",
            ),
            (
                total is not None and total < 50 and len(score.missing_dimensions) <= 3,
                UnifiedVerdict.PASS,
                "The observed rubric dimensions indicate low suitability.",
            ),
            (
                eligible
                and level in _ACTIONABLE_CONFIDENCE
                and any(
                    alt.gaps and any(index.resolve(ref) for ref in alt.evidence_refs)
                    for alt in alternatives
                ),
                UnifiedVerdict.EXTEND,
                "A maintained alternative has a documented gap to address.",
            ),
            (
                eligible
                and level in _ACTIONABLE_CONFIDENCE
                and total is not None
                and total >= 70
                and score.demand_evidence_score is not None
                and score.demand_evidence_score >= 60
                and score.unmet_need_score is not None
                and score.unmet_need_score >= 70
                and result.mode
                in {
                    InvestigationMode.BEFORELIFE,
                    InvestigationMode.EXPLORE,
                    InvestigationMode.COMPARE,
                },
                UnifiedVerdict.BUILD,
                "Observed demand and unmet need support a new implementation.",
            ),
            (
                eligible
                and level in _ACTIONABLE_CONFIDENCE
                and total is not None
                and total >= 70
                and score.demand_evidence_score is not None
                and score.demand_evidence_score >= 60
                and result.mode is InvestigationMode.AFTERLIFE
                and strategy is UnifiedVerdict.REVIVE,
                UnifiedVerdict.REVIVE,
                "Surviving demand and the recovery assessment support revival.",
            ),
            (
                eligible
                and level in _ACTIONABLE_CONFIDENCE
                and total is not None
                and 50 <= total < 70
                and result.mode is InvestigationMode.AFTERLIFE
                and strategy is UnifiedVerdict.MODERNIZE,
                UnifiedVerdict.MODERNIZE,
                "The recovery assessment supports a bounded technical update.",
            ),
            (
                eligible
                and level in _ACTIONABLE_CONFIDENCE
                and result.mode in {InvestigationMode.EXPLORE, InvestigationMode.COMPARE}
                and (
                    strategy is UnifiedVerdict.REIMAGINE
                    or (
                        synthesis is not None
                        and synthesis.afterlife_verdict is UnifiedVerdict.REIMAGINE
                    )
                )
                and score.demand_evidence_score is not None
                and score.demand_evidence_score >= 60,
                UnifiedVerdict.REIMAGINE,
                "Demand supports the concept and the assessment supports redesign.",
            ),
            (
                eligible
                and total is not None
                and 50 <= total < 70
                and level in {ConfidenceLevel.LOW, ConfidenceLevel.MODERATE}
                and score.demand_evidence_score is not None
                and score.demand_evidence_score >= 55,
                UnifiedVerdict.PROTOTYPE,
                "A limited experiment can test the observed demand and gaps.",
            ),
        )
        verdict, rationale = next(
            ((action, reason) for applies, action, reason in decisions if applies),
            (
                UnifiedVerdict.INVESTIGATE,
                "The available findings leave material questions unresolved.",
            ),
        )
        preferred = [
            *(feasibility.evidence_refs if feasibility else []),
            *(competitors.evidence_refs if competitors else []),
            *(assessment.demand.supporting_evidence_refs if assessment else []),
            *(ref for alt in alternatives for ref in alt.evidence_refs),
            *(ref for risk in result.risks if risk.is_blocker for ref in risk.evidence_refs),
        ]
        selected = {
            ref.evidence_id: record.to_reference()
            for ref in preferred
            if (record := index.resolve(ref)) is not None
        }
        for record in independent_records(result.evidence):
            canonical = record.to_reference()
            if index.resolve(canonical):
                selected.setdefault(record.evidence_id, canonical)
        if not selected:
            uncertainty.append("No supporting source reference is available.")
        return OpportunityVerdict(
            verdict=verdict,
            rationale=rationale,
            confidence=level,
            key_evidence_refs=list(selected.values())[:10],
            unresolved_uncertainties=list(dict.fromkeys(uncertainty)),
            eligibility_gate_passed=eligible,
        )
