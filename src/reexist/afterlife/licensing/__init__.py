"""AFTERLIFE evidence-backed license assessment package."""

from reexist.afterlife.licensing.assessor import (
    LicenseAssessment,
    LicenseEligibilityStatus,
    assess_repository_license,
)

__all__ = [
    "LicenseAssessment",
    "LicenseEligibilityStatus",
    "assess_repository_license",
]
