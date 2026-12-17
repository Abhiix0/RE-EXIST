"""Evidence-backed demand validation and contradictory-signal analysis for BEFORELIFE."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from reexist.beforelife.clustering import ClusteredProblemGroup
from reexist.beforelife.discovery.models import ProblemObservation
from reexist.models import (
    ConfidenceLevel,
    DemandAssessment,
    EvidenceRecord,
    EvidenceReference,
    ProblemSeverity,
)
from reexist.models.evidence import CURRENT_DEMAND_WINDOW

_RESOLUTION_CUES = (
    "fixed in",
    "resolved in",
    "no longer an issue",
    "solved by",
    "already supported",
    "built-in",
    "native support added",
    "not needed anymore",
)

_SEVERITY_ORDER = {
    ProblemSeverity.CRITICAL: 4,
    ProblemSeverity.HIGH: 3,
    ProblemSeverity.MEDIUM: 2,
    ProblemSeverity.LOW: 1,
    ProblemSeverity.UNKNOWN: 0,
}


def _is_contradictory_observation(obs: ProblemObservation) -> bool:
    if obs.source_evidence.is_contradictory:
        return True
    text = f"{obs.title} {obs.problem_description}".lower()
    return any(cue in text for cue in _RESOLUTION_CUES)


class DemandValidator:
    """Assesses genuine demand vs. noise, staleness, and contradictory evidence."""

    def assess(
        self,
        group: ClusteredProblemGroup,
        *,
        extra_evidence: list[EvidenceRecord] | None = None,
        reference_time: datetime | None = None,
    ) -> DemandAssessment:
        """Produce a shared DemandAssessment for a ClusteredProblemGroup."""
        now = reference_time or datetime.now(UTC)
        observations = group.observations
        independent_reports = group.cluster.independent_source_count
        source_types = {obs.source_evidence.source_type for obs in observations}
        diversity = len(source_types)

        timestamps = [obs.published_at for obs in observations if obs.published_at is not None]
        latest_at = max(timestamps) if timestamps else None
        recent_count = sum(
            1 for ts in timestamps if timedelta(0) <= now - ts <= CURRENT_DEMAND_WINDOW
        )
        stale_only = bool(timestamps) and recent_count == 0

        if not timestamps:
            recency_summary = "Publication timestamps unavailable; recency cannot be verified."
        elif stale_only:
            recency_summary = (
                f"All {len(timestamps)} dated report(s) are older than 180 days (stale)."
            )
        else:
            recency_summary = (
                f"{recent_count} of {len(timestamps)} dated report(s) occurred within 180 days."
            )

        severities = [
            obs.severity for obs in observations if obs.severity != ProblemSeverity.UNKNOWN
        ]
        top_severity = (
            max(severities, key=lambda s: _SEVERITY_ORDER[s])
            if severities
            else ProblemSeverity.UNKNOWN
        )

        workaround_count = sum(1 for obs in observations if obs.existing_workarounds)
        workaround_summary = (
            f"{workaround_count} of {len(observations)} report(s) describe active workarounds."
            if workaround_count > 0
            else None
        )

        supporting_refs: list[EvidenceReference] = []
        contradictory_refs: list[EvidenceReference] = []
        for obs in observations:
            if _is_contradictory_observation(obs):
                contradictory_refs.append(
                    obs.source_evidence.to_reference("Indicates resolved/contradictory status")
                )
            else:
                supporting_refs.append(
                    obs.source_evidence.to_reference("Supports unresolved problem demand")
                )

        for ev in extra_evidence or []:
            if ev.is_contradictory:
                contradictory_refs.append(ev.to_reference("Contradictory demand evidence"))

        if contradictory_refs and not supporting_refs:
            is_unresolved: bool | None = False
        elif contradictory_refs and supporting_refs:
            is_unresolved = None
        elif supporting_refs and not stale_only:
            is_unresolved = True
        else:
            is_unresolved = None

        if independent_reports == 0 or not supporting_refs:
            strength = ConfidenceLevel.INSUFFICIENT
        elif stale_only or (contradictory_refs and len(contradictory_refs) >= len(supporting_refs)):
            strength = ConfidenceLevel.LOW
        elif independent_reports >= 3 and diversity >= 2 and not contradictory_refs:
            strength = ConfidenceLevel.HIGH
        elif independent_reports >= 2 and (not contradictory_refs or len(supporting_refs) > 1):
            strength = ConfidenceLevel.MODERATE if not contradictory_refs else ConfidenceLevel.LOW
        else:
            strength = ConfidenceLevel.LOW

        rationale_parts = [
            f"{independent_reports} independent report(s) across {diversity} source type(s).",
            recency_summary,
        ]
        if workaround_summary:
            rationale_parts.append(workaround_summary)
        if contradictory_refs:
            rationale_parts.append(
                f"{len(contradictory_refs)} contradictory or resolution signal(s) detected."
            )

        return DemandAssessment(
            cluster_id=group.cluster.cluster_id,
            independent_reports=independent_reports,
            evidence_diversity_count=diversity,
            recency_summary=recency_summary[:500],
            latest_evidence_at=latest_at,
            severity=top_severity,
            workaround_prevalence=workaround_summary,
            is_unresolved=is_unresolved,
            demand_signal_strength=strength,
            demand_rationale=" ".join(rationale_parts)[:2000],
            supporting_evidence_refs=supporting_refs,
            contradictory_evidence_refs=contradictory_refs,
        )
