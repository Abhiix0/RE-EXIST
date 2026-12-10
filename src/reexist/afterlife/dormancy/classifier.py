"""Explainable, configurable dormancy classification policy for AFTERLIFE."""

from __future__ import annotations

from reexist.afterlife.dormancy.models import (
    DormancyAssessment,
    DormancyThresholds,
    ExplicitLifecycleSignal,
    MaintenanceSignals,
    ReasoningFactor,
)
from reexist.models import (
    ConfidenceLevel,
    EvidenceRecord,
    MaintenanceStatus,
)


def detect_maintenance_contradictions(
    signals: MaintenanceSignals,
    cfg: DormancyThresholds,
) -> tuple[list[str], list[ReasoningFactor]]:
    """Identify contradictory maintenance signals without hiding uncertainty."""
    contradictions: list[str] = []
    factors: list[ReasoningFactor] = []
    recency_days = (
        signals.days_since_last_commit
        if signals.days_since_last_commit is not None
        else signals.days_since_last_push
    )

    if (
        recency_days is not None
        and recency_days > cfg.dormant_commit_days
        and (signals.maintainer_issue_responses_180d > 0 or signals.recent_pr_merges_180d > 0)
    ):
        msg = (
            f"Old commit history ({recency_days}d) conflicts with recent maintainer "
            f"engagement (responses={signals.maintainer_issue_responses_180d}, "
            f"merges={signals.recent_pr_merges_180d})."
        )
        contradictions.append(msg)
        factors.append(
            ReasoningFactor(
                signal_name="old_code_active_support",
                direction="contradictory",
                explanation=msg,
            )
        )

    if signals.automated_commits_365d > 0 and signals.meaningful_commits_365d == 0:
        msg = (
            f"Recent commits ({signals.automated_commits_365d}) appear automated/bot-authored "
            "with zero meaningful maintainer commits."
        )
        contradictions.append(msg)
        factors.append(
            ReasoningFactor(
                signal_name="bot_only_commits",
                direction="contradictory",
                explanation=msg,
            )
        )

    if signals.is_archived and signals.successor_reference:
        msg = f"Archived repository points to successor '{signals.successor_reference}'."
        contradictions.append(msg)
        factors.append(
            ReasoningFactor(
                signal_name="archived_with_successor",
                direction="contradictory",
                explanation=msg,
            )
        )

    if (
        signals.explicit_signal
        in {
            ExplicitLifecycleSignal.EXPLICITLY_DISCONTINUED,
            ExplicitLifecycleSignal.MOVED_TO_SUCCESSOR,
        }
        and recency_days is not None
        and recency_days <= cfg.active_commit_days
    ):
        msg = (
            f"Explicit discontinuation notice conflicts with recent push/commit ({recency_days}d)."
        )
        contradictions.append(msg)
        factors.append(
            ReasoningFactor(
                signal_name="discontinued_with_recent_push",
                direction="contradictory",
                explanation=msg,
            )
        )

    return contradictions, factors


def classify_dormancy(
    signals: MaintenanceSignals,
    *,
    thresholds: DormancyThresholds | None = None,
    evidence_records: list[EvidenceRecord] | None = None,
) -> DormancyAssessment:
    """Classify repository maintenance status with explicit reasoning and unknowns."""
    cfg = thresholds or DormancyThresholds()
    records = list(evidence_records or [])
    refs = [rec.to_reference() for rec in records]
    contradictions, contradiction_factors = detect_maintenance_contradictions(signals, cfg)
    factors: list[ReasoningFactor] = list(contradiction_factors)
    unknowns: list[str] = []

    if signals.missing_signals:
        unknowns.append(f"Missing maintenance signals: {', '.join(signals.missing_signals)}.")

    recency_days = (
        signals.days_since_last_commit
        if signals.days_since_last_commit is not None
        else signals.days_since_last_push
    )
    has_recent_engagement = (
        signals.maintainer_issue_responses_180d > 0 or signals.recent_pr_merges_180d > 0
    )

    # 1. Explicit archive status
    if signals.is_archived or signals.explicit_signal == ExplicitLifecycleSignal.ARCHIVED:
        factors.append(
            ReasoningFactor(
                signal_name="archive_status",
                direction="supports_archived",
                explanation="Repository is marked archived on GitHub.",
            )
        )
        if signals.successor_reference:
            factors.append(
                ReasoningFactor(
                    signal_name="successor_reference",
                    direction="supports_discontinued",
                    explanation=f"Maintainer referenced successor: {signals.successor_reference}.",
                )
            )
        return DormancyAssessment(
            repository=signals.repository,
            status=MaintenanceStatus.ARCHIVED,
            confidence=ConfidenceLevel.HIGH,
            signals=signals,
            thresholds_used=cfg,
            reasoning_factors=factors,
            contradictions=contradictions,
            unknowns=unknowns,
            evidence_refs=refs,
            evidence_records=records,
        )

    # 2. Explicit discontinuation or migration outweighs weak activity heuristics
    if signals.explicit_signal in {
        ExplicitLifecycleSignal.EXPLICITLY_DISCONTINUED,
        ExplicitLifecycleSignal.MOVED_TO_SUCCESSOR,
    }:
        factors.append(
            ReasoningFactor(
                signal_name="explicit_lifecycle_statement",
                direction="supports_discontinued",
                explanation=(
                    "Maintainer statement indicates discontinuation or migration "
                    f"({', '.join(signals.explicit_evidence_quotes) or signals.explicit_signal})."
                ),
            )
        )
        return DormancyAssessment(
            repository=signals.repository,
            status=MaintenanceStatus.DISCONTINUED,
            confidence=ConfidenceLevel.HIGH,
            signals=signals,
            thresholds_used=cfg,
            reasoning_factors=factors,
            contradictions=contradictions,
            unknowns=unknowns,
            evidence_refs=refs,
            evidence_records=records,
        )

    # 3. Explicit stable/complete declaration
    if signals.explicit_signal == ExplicitLifecycleSignal.STABLE_COMPLETE:
        factors.append(
            ReasoningFactor(
                signal_name="explicit_stable_statement",
                direction="supports_stable",
                explanation="Maintainer documentation describes the project as stable/complete.",
            )
        )
        return DormancyAssessment(
            repository=signals.repository,
            status=MaintenanceStatus.STABLE_COMPLETE,
            confidence=ConfidenceLevel.HIGH,
            signals=signals,
            thresholds_used=cfg,
            reasoning_factors=factors,
            contradictions=contradictions,
            unknowns=unknowns,
            evidence_refs=refs,
            evidence_records=records,
        )

    # 4. Insufficient history -> UNKNOWN
    if "repository_metadata" in signals.missing_signals or (
        recency_days is None and not has_recent_engagement
    ):
        factors.append(
            ReasoningFactor(
                signal_name="missing_history",
                direction="unknown",
                explanation="Insufficient commit/push/maintainer history to classify.",
            )
        )
        return DormancyAssessment(
            repository=signals.repository,
            status=MaintenanceStatus.UNKNOWN,
            confidence=ConfidenceLevel.INSUFFICIENT,
            signals=signals,
            thresholds_used=cfg,
            reasoning_factors=factors,
            contradictions=contradictions,
            unknowns=unknowns,
            evidence_refs=refs,
            evidence_records=records,
        )

    assert recency_days is not None or has_recent_engagement

    # 5. Active: recent meaningful commits or recent PR merges + commits
    if (
        recency_days is not None
        and recency_days <= cfg.active_commit_days
        and (signals.meaningful_commits_365d > 0 or signals.recent_pr_merges_180d > 0)
    ):
        factors.append(
            ReasoningFactor(
                signal_name="recent_meaningful_activity",
                direction="supports_active",
                explanation=f"Meaningful commit/merge activity within {recency_days} days.",
            )
        )
        return DormancyAssessment(
            repository=signals.repository,
            status=MaintenanceStatus.ACTIVE,
            confidence=ConfidenceLevel.HIGH
            if not signals.missing_signals
            else ConfidenceLevel.MODERATE,
            signals=signals,
            thresholds_used=cfg,
            reasoning_factors=factors,
            contradictions=contradictions,
            unknowns=unknowns,
            evidence_refs=refs,
            evidence_records=records,
        )

    # 6. Low activity: within low_activity window OR old commits with active maintainer engagement
    if (
        recency_days is not None and recency_days <= cfg.low_activity_commit_days
    ) or has_recent_engagement:
        reason = (
            f"Old code ({recency_days}d) but active maintainer engagement "
            f"(responses={signals.maintainer_issue_responses_180d}, "
            f"merges={signals.recent_pr_merges_180d})."
            if has_recent_engagement
            and (recency_days is None or recency_days > cfg.low_activity_commit_days)
            else f"Infrequent commits within {recency_days} days."
        )
        factors.append(
            ReasoningFactor(
                signal_name="low_activity_or_support",
                direction="supports_low_activity",
                explanation=reason,
            )
        )
        return DormancyAssessment(
            repository=signals.repository,
            status=MaintenanceStatus.LOW_ACTIVITY,
            confidence=ConfidenceLevel.MODERATE,
            signals=signals,
            thresholds_used=cfg,
            reasoning_factors=factors,
            contradictions=contradictions,
            unknowns=unknowns,
            evidence_refs=refs,
            evidence_records=records,
        )

    # 7. Stable/complete heuristic (mature releases + low open issue pressure)
    if (
        signals.total_releases is not None
        and signals.total_releases >= 2
        and signals.open_issues_count <= 5
        and recency_days is not None
        and recency_days > cfg.dormant_commit_days
    ):
        factors.append(
            ReasoningFactor(
                signal_name="mature_low_issue_pressure",
                direction="supports_stable",
                explanation=(
                    f"{signals.total_releases} releases with only {signals.open_issues_count} "
                    "open issues suggests a potentially stable/complete project."
                ),
            )
        )
        unknowns.append("No explicit maintainer statement confirming feature-complete status.")
        return DormancyAssessment(
            repository=signals.repository,
            status=MaintenanceStatus.STABLE_COMPLETE,
            confidence=ConfidenceLevel.LOW,
            signals=signals,
            thresholds_used=cfg,
            reasoning_factors=factors,
            contradictions=contradictions,
            unknowns=unknowns,
            evidence_refs=refs,
            evidence_records=records,
        )

    # 8. Potentially dormant (never "confirmed abandoned" from inactivity alone)
    factors.append(
        ReasoningFactor(
            signal_name="prolonged_inactivity",
            direction="supports_dormant",
            explanation=(
                f"No meaningful commits or maintainer engagement observed for {recency_days} days."
            ),
        )
    )
    unknowns.append("Maintainer intent is unconfirmed (no explicit discontinuation notice).")
    return DormancyAssessment(
        repository=signals.repository,
        status=MaintenanceStatus.POTENTIALLY_DORMANT,
        confidence=ConfidenceLevel.MODERATE
        if "commits" not in signals.missing_signals
        else ConfidenceLevel.LOW,
        signals=signals,
        thresholds_used=cfg,
        reasoning_factors=factors,
        contradictions=contradictions,
        unknowns=unknowns,
        evidence_refs=refs,
        evidence_records=records,
    )
