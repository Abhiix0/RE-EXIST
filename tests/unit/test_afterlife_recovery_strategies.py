"""Unit tests for AFTERLIFE recovery strategy tradeoff comparison."""

import pytest

from reexist.afterlife.demand import DemandAssessment, DemandStatus
from reexist.afterlife.dormancy import DormancyAssessment, MaintenanceSignals
from reexist.afterlife.recovery import (
    BlockerCategory,
    ModernizationCategory,
    ModernizationTask,
    RecoveryBlocker,
    compare_recovery_strategies,
)
from reexist.models import ConfidenceLevel, MaintenanceStatus, UnifiedVerdict


@pytest.mark.unit
def test_compare_recovery_strategies_respects_license_blockers_and_dormancy() -> None:
    """License blockers block REVIVE/MODERNIZE; permissive dormant+demand recommends MODERNIZE."""
    dormancy = DormancyAssessment(
        repository="org/tool",
        status=MaintenanceStatus.POTENTIALLY_DORMANT,
        confidence=ConfidenceLevel.MODERATE,
        signals=MaintenanceSignals(repository="org/tool"),
    )
    demand = DemandAssessment(
        repository="org/tool",
        status=DemandStatus.DEMONSTRATED,
        confidence=ConfidenceLevel.MODERATE,
    )
    tasks = [
        ModernizationTask(
            task_id="mod-01",
            category=ModernizationCategory.RUNTIME_MODERNIZATION,
            priority=1,
            title="Update Python",
            supporting_finding="Legacy syntax",
            expected_outcome="Python 3.12 support",
            validation_criteria="Tests pass",
        )
    ]

    clean_options = compare_recovery_strategies(dormancy=dormancy, demand=demand, roadmap=tasks)
    recommended_clean = [o.strategy for o in clean_options if o.recommended]
    assert recommended_clean == [UnifiedVerdict.MODERNIZE]

    blocked_options = compare_recovery_strategies(
        dormancy=dormancy,
        demand=demand,
        blockers=[
            RecoveryBlocker(
                category=BlockerCategory.MISSING_REDISTRIBUTION_RIGHTS,
                title="No license",
                description="Missing license",
                is_hard_blocker=True,
            )
        ],
        roadmap=tasks,
    )
    recommended_blocked = [o.strategy for o in blocked_options if o.recommended]
    assert recommended_blocked == [UnifiedVerdict.REIMAGINE]
