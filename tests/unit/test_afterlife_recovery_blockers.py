"""Unit tests for AFTERLIFE recovery blocker detection."""

import pytest

from reexist.afterlife.licensing import LicenseAssessment, LicenseEligibilityStatus
from reexist.afterlife.recovery import BlockerCategory, detect_recovery_blockers


@pytest.mark.unit
def test_detect_recovery_blockers_distinguishes_hard_blockers() -> None:
    """Missing license and missing technical evidence produce hard blockers."""
    lic = LicenseAssessment(
        repository="org/nolic",
        status=LicenseEligibilityStatus.MISSING_LICENSE,
        permission_to_modify=False,
        permission_to_redistribute=False,
    )
    blockers = detect_recovery_blockers(license_assessment=lic, archaeology=None)
    categories = {b.category for b in blockers}
    assert BlockerCategory.MISSING_REDISTRIBUTION_RIGHTS in categories
    assert BlockerCategory.INSUFFICIENT_EVIDENCE in categories
    assert all(b.is_hard_blocker for b in blockers)
