"""Unit tests for AFTERLIFE maintenance signal and dormancy contracts."""

import pytest
from pydantic import ValidationError

from reexist.afterlife.dormancy import (
    DormancyAssessment,
    DormancyThresholds,
    ExplicitLifecycleSignal,
    MaintenanceSignals,
    ReasoningFactor,
)
from reexist.models import ConfidenceLevel, MaintenanceStatus


@pytest.mark.unit
def test_dormancy_assessment_reuses_shared_maintenance_status() -> None:
    """DormancyAssessment uses shared MaintenanceStatus and provisional thresholds."""
    signals = MaintenanceSignals(
        repository="org/dormant",
        days_since_last_commit=500,
        explicit_signal=ExplicitLifecycleSignal.NONE_OBSERVED,
        missing_signals=["releases"],
    )
    assessment = DormancyAssessment(
        repository="org/dormant",
        status=MaintenanceStatus.POTENTIALLY_DORMANT,
        confidence=ConfidenceLevel.MODERATE,
        signals=signals,
        reasoning_factors=[
            ReasoningFactor(
                signal_name="commit_recency",
                direction="supports_dormant",
                explanation="No meaningful commits in 500 days.",
            )
        ],
        unknowns=["Release history was not available."],
    )
    assert assessment.status == MaintenanceStatus.POTENTIALLY_DORMANT
    assert assessment.thresholds_used.is_provisional is True

    restored = DormancyAssessment.model_validate_json(assessment.model_dump_json())
    assert restored == assessment


@pytest.mark.unit
def test_dormancy_thresholds_reject_invalid_bounds() -> None:
    """DormancyThresholds rejects non-positive day thresholds."""
    with pytest.raises(ValidationError):
        DormancyThresholds(active_commit_days=0)
