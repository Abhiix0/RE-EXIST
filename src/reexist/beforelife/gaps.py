"""Evidence-backed competitive gap analysis and differentiation assessment."""

from __future__ import annotations

from reexist.models import (
    AlternativeSolution,
    CompetitorAssessment,
    DemandAssessment,
    EvidenceReference,
    MaintenanceStatus,
    ProblemCluster,
    SolutionType,
)


class CompetitiveGapAnalyzer:
    """Compares validated problem demand against observed AlternativeSolutions."""

    def analyze(
        self,
        cluster: ProblemCluster,
        demand: DemandAssessment,
        solutions: list[AlternativeSolution],
    ) -> CompetitorAssessment:
        """Build a CompetitorAssessment without inventing undocumented gaps."""
        if not solutions:
            return CompetitorAssessment(
                solutions_evaluated=[],
                market_saturation_summary=(
                    "No direct existing alternatives discovered in queried sources; "
                    "coverage remains unverified rather than confirmed empty."
                ),
                defensible_gaps=[],
                adoption_barriers=[],
                existing_solutions_sufficient=None,
                evidence_refs=list(demand.supporting_evidence_refs[:3]),
            )

        active_solutions = [
            s for s in solutions if s.maintenance_status == MaintenanceStatus.ACTIVE
        ]
        dormant_or_archived = [
            s
            for s in solutions
            if s.maintenance_status
            in {
                MaintenanceStatus.ARCHIVED,
                MaintenanceStatus.DISCONTINUED,
                MaintenanceStatus.POTENTIALLY_DORMANT,
            }
        ]
        unknown_status = [s for s in solutions if s.maintenance_status == MaintenanceStatus.UNKNOWN]

        defensible_gaps: list[str] = []
        adoption_barriers: list[str] = []
        evidence_refs: list[EvidenceReference] = []

        for sol in solutions:
            evidence_refs.extend(sol.evidence_refs[:2])
            for gap in sol.gaps:
                tagged = f"{sol.name}: {gap}"
                if tagged not in defensible_gaps:
                    defensible_gaps.append(tagged)
            if sol.solution_type == SolutionType.COMMERCIAL_SAAS:
                barrier = f"{sol.name} is commercial SaaS ({sol.pricing_summary or 'paid'})."
                if barrier not in adoption_barriers:
                    adoption_barriers.append(barrier)
            if sol in dormant_or_archived:
                barrier = f"{sol.name} is {sol.maintenance_status.value.replace('_', ' ')}."
                if barrier not in adoption_barriers:
                    adoption_barriers.append(barrier)

        if dormant_or_archived and not active_solutions:
            gap_note = (
                f"Discovered {len(dormant_or_archived)} dormant/archived solution(s) "
                "with no active maintained equivalent observed."
            )
            if gap_note not in defensible_gaps:
                defensible_gaps.append(gap_note)

        active_without_gaps = [
            s
            for s in active_solutions
            if not s.gaps and s.solution_type != SolutionType.COMMERCIAL_SAAS
        ]

        sufficient: bool | None
        if active_without_gaps:
            sufficient = True
        elif solutions and (
            len(defensible_gaps) > 0 or (len(active_solutions) == 0 and len(unknown_status) == 0)
        ):
            sufficient = False
        else:
            sufficient = None

        summary = (
            f"Evaluated {len(solutions)} alternative(s): "
            f"{len(active_solutions)} active, "
            f"{len(dormant_or_archived)} dormant/archived, "
            f"{len(unknown_status)} unknown maintenance status."
        )

        return CompetitorAssessment(
            solutions_evaluated=solutions,
            market_saturation_summary=summary,
            defensible_gaps=defensible_gaps,
            adoption_barriers=adoption_barriers,
            existing_solutions_sufficient=sufficient,
            evidence_refs=evidence_refs[:10],
        )
