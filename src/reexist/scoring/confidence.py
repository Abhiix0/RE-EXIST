"""Epistemic confidence independent of suitability."""

from datetime import timedelta

from reexist.evidence.references import EvidenceIndex
from reexist.models import (
    ClaimEpistemicStatus,
    ConfidenceAssessment,
    ConfidenceLevel,
    InvestigationResult,
    InvestigationStatus,
)
from reexist.models.evidence import CURRENT_DEMAND_WINDOW
from reexist.scoring.evidence import independent_records, reliable_observation


class ConfidenceEvaluator:
    """Assess provenance, adequacy and contradictions according to PRD section 15."""

    def evaluate_confidence(self, result: InvestigationResult) -> ConfidenceAssessment:
        index = EvidenceIndex(result.evidence)
        independent = independent_records(result.evidence)
        reliable = [record for record in independent if reliable_observation(record)]
        contradictions = independent_records(
            item for item in result.evidence if item.is_contradictory
        )
        if result.comparison_synthesis and result.comparison_synthesis.contradictory_evidence:
            disputed = {
                ref.evidence_id
                for ref in result.comparison_synthesis.contradictory_evidence
                if index.resolve(ref) is not None
            }
            # If the merge identifies a dispute with no individually flagged
            # item, retain that uncertainty as one unresolved conflict.
            contradiction_count = max(len(contradictions), int(bool(disputed)))
        else:
            contradiction_count = len(contradictions)
        missing = list(result.unknowns)
        if result.feasibility is not None:
            missing.extend(result.feasibility.unknown_factors)
        if result.comparison_synthesis is not None:
            missing.extend(result.comparison_synthesis.uncertainties)
        if result.status is not InvestigationStatus.COMPLETED:
            missing.append(f"Investigation status is {result.status.value}.")
        if result.partial_info.incomplete_stages:
            missing.append("One or more investigation stages are incomplete.")

        refs = []
        if result.beforelife_assessment is not None:
            demand_refs = result.beforelife_assessment.demand.supporting_evidence_refs
            refs.extend(demand_refs)
            reference_time = result.completed_at or result.started_at
            publication_dates = [
                record.published_at or (record.metadata.published_at if record.metadata else None)
                for ref in demand_refs
                if (record := index.resolve(ref)) is not None
            ]
            if demand_refs and not any(
                date is not None and timedelta(0) <= reference_time - date <= CURRENT_DEMAND_WINDOW
                for date in publication_dates
            ):
                missing.append("Independent demand observations lack a recent publication date.")
        if result.feasibility is not None:
            refs.extend(result.feasibility.evidence_refs)
        missing_refs = any(
            (record := index.resolve(ref)) is None
            or record.epistemic_status
            not in {
                ClaimEpistemicStatus.VERIFIED_OBSERVATION,
                ClaimEpistemicStatus.REASONABLE_INFERENCE,
            }
            for ref in refs
        )
        if result.comparison_synthesis:
            missing_refs |= any(
                index.resolve(ref) is None
                for ref in result.comparison_synthesis.contradictory_evidence
            )
        if missing_refs:
            missing.append("One or more assessment references lack source-backed evidence.")

        diverse = len({record.source_type for record in reliable})
        positive = independent_records(
            item for item in result.evidence if not item.is_contradictory
        )
        if not independent:
            level = ConfidenceLevel.INSUFFICIENT
            reason = "No independent observation or source-backed inference is available."
            missing.append("Source-backed evidence is required.")
        elif missing_refs or (contradiction_count >= 2 and positive):
            level = ConfidenceLevel.INSUFFICIENT
            reason = "Missing assessment sources or unresolved conflicts prevent a recommendation."
        elif contradiction_count and positive:
            level = ConfidenceLevel.LOW
            reason = "Independent evidence conflicts or requires reconciliation."
        elif len(reliable) >= 5 and diverse >= 2 and not missing:
            level = ConfidenceLevel.HIGH
            reason = (
                "Multiple source types and reliable independent observations corroborate findings."
            )
        elif len(reliable) >= 2:
            level = ConfidenceLevel.MODERATE
            reason = "Relevant reliable observations exist with limited coverage or open questions."
        else:
            level = ConfidenceLevel.LOW
            reason = "The available evidence is limited, indirect, or has low source reliability."
        return ConfidenceAssessment(
            level=level,
            source_reliability_summary=(
                f"{len(reliable)} reliable independent observations across {diverse} source types."
            ),
            independent_evidence_count=len(independent),
            contradiction_count=contradiction_count,
            missing_information=list(dict.fromkeys(missing)),
            rationale=reason,
        )
