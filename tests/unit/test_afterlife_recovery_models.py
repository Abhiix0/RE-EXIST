"""Unit tests for AFTERLIFE recovery feasibility contracts and shared adapter."""

import pytest

from reexist.afterlife.recovery import (
    BlockerCategory,
    RecoveryAssessment,
    RecoveryBlocker,
)
from reexist.models import FeasibilityStatus


@pytest.mark.unit
def test_recovery_assessment_adapts_to_shared_feasibility_contract() -> None:
    """RecoveryAssessment adapts cleanly to shared FeasibilityAssessment and Risk."""
    assessment = RecoveryAssessment(
        repository="org/dormant",
        feasibility_status=FeasibilityStatus.INFEASIBLE,
        technical_summary="Missing license blocks redistribution.",
        is_license_compatible=False,
        blockers=[
            RecoveryBlocker(
                category=BlockerCategory.MISSING_REDISTRIBUTION_RIGHTS,
                title="Missing repository license",
                description="No license grants modification or redistribution rights.",
                is_hard_blocker=True,
            )
        ],
        unknowns=["Test suite execution status unknown."],
    )

    shared = assessment.to_shared_feasibility()
    assert shared.status == FeasibilityStatus.INFEASIBLE
    assert shared.is_license_compatible is False
    assert shared.blockers == ["Missing repository license"]
    assert shared.unknown_factors == ["Test suite execution status unknown."]
    assert len(assessment.to_shared_risks()) == 1
