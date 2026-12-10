"""Unit tests for explainable dormancy classification policy."""

import pytest

from reexist.afterlife.dormancy import (
    ExplicitLifecycleSignal,
    MaintenanceSignals,
    classify_dormancy,
)
from reexist.models import ConfidenceLevel, MaintenanceStatus


@pytest.mark.unit
def test_explicit_discontinuation_outweighs_recent_bot_activity() -> None:
    """Explicit maintainer discontinuation yields DISCONTINUED even with recent bot commits."""
    signals = MaintenanceSignals(
        repository="org/discontinued",
        days_since_last_commit=5,
        automated_commits_365d=12,
        meaningful_commits_365d=0,
        explicit_signal=ExplicitLifecycleSignal.EXPLICITLY_DISCONTINUED,
        explicit_evidence_quotes=["no longer maintained"],
    )
    assessment = classify_dormancy(signals)
    assert assessment.status == MaintenanceStatus.DISCONTINUED
    assert assessment.confidence == ConfidenceLevel.HIGH


@pytest.mark.unit
def test_old_code_with_maintainer_issue_support_is_not_classified_dormant() -> None:
    """Old commits with active maintainer responses classify as LOW_ACTIVITY, not dormant."""
    signals = MaintenanceSignals(
        repository="org/supported",
        days_since_last_commit=500,
        maintainer_issue_responses_180d=4,
    )
    assessment = classify_dormancy(signals)
    assert assessment.status == MaintenanceStatus.LOW_ACTIVITY


@pytest.mark.unit
def test_missing_history_yields_unknown_with_insufficient_confidence() -> None:
    """Missing metadata/history produces UNKNOWN rather than false dormancy."""
    signals = MaintenanceSignals(
        repository="org/unknown",
        missing_signals=["repository_metadata", "commits"],
    )
    assessment = classify_dormancy(signals)
    assert assessment.status == MaintenanceStatus.UNKNOWN
    assert assessment.confidence == ConfidenceLevel.INSUFFICIENT


@pytest.mark.unit
def test_contradictions_are_surfaced_for_bot_commits_and_old_code_support() -> None:
    """Contradictory maintenance signals are recorded explicitly in DormancyAssessment."""
    bot_only = MaintenanceSignals(
        repository="org/bot-only",
        days_since_last_commit=15,
        automated_commits_365d=8,
        meaningful_commits_365d=0,
    )
    bot_assessment = classify_dormancy(bot_only)
    assert any("automated/bot-authored" in c for c in bot_assessment.contradictions)

    supported_old = MaintenanceSignals(
        repository="org/supported-old",
        days_since_last_commit=500,
        maintainer_issue_responses_180d=3,
    )
    supported_assessment = classify_dormancy(supported_old)
    assert any("Old commit history" in c for c in supported_assessment.contradictions)
    assert any(f.direction == "contradictory" for f in supported_assessment.reasoning_factors)
