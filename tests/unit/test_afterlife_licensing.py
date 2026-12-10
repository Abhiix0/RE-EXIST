"""Unit tests for AFTERLIFE evidence-backed license assessment."""

import pytest

from reexist.afterlife.licensing import LicenseEligibilityStatus, assess_repository_license
from reexist.intelligence.github import GitHubLicenseInfo, GitHubLicenseSummary, GitHubRepository


@pytest.mark.unit
def test_license_assessment_separates_missing_custom_copyleft_and_permissive() -> None:
    """Missing license denies redistribution; NOASSERTION stays unknown; MIT is permissive."""
    no_lic_repo = GitHubRepository.model_validate(
        {
            "id": 1,
            "name": "nolic",
            "full_name": "org/nolic",
            "owner": {"login": "org"},
            "html_url": "https://github.com/org/nolic",
            "default_branch": "main",
            "created_at": "2020-01-01T00:00:00Z",
            "updated_at": "2024-01-01T00:00:00Z",
            "license": None,
        }
    )
    missing = assess_repository_license(no_lic_repo, repository_name="org/nolic")
    assert missing.status == LicenseEligibilityStatus.MISSING_LICENSE
    assert missing.permission_to_redistribute is False

    custom_info = GitHubLicenseInfo.model_validate(
        {
            "name": "LICENSE",
            "path": "LICENSE",
            "sha": "1234567",
            "size": 100,
            "license": {"key": "other", "name": "Other", "spdx_id": "NOASSERTION"},
        }
    )
    custom = assess_repository_license(
        no_lic_repo,
        repository_name="org/nolic",
        license_info=custom_info,
    )
    assert custom.status == LicenseEligibilityStatus.CUSTOM_OR_UNRECOGNIZED
    assert custom.permission_to_redistribute is None

    mit_repo = no_lic_repo.model_copy(
        update={"license": GitHubLicenseSummary(key="mit", name="MIT", spdx_id="MIT")}
    )
    mit = assess_repository_license(
        mit_repo,
        repository_name="org/nolic",
        dependency_licenses={"gpldep": ["GPL-3.0"]},
    )
    assert mit.status == LicenseEligibilityStatus.PERMISSIVE_COMPATIBLE
    assert mit.permission_to_redistribute is True
    assert any("gpldep" in q for q in mit.legal_questions)

    conflicting = custom_info.model_copy(
        update={"license": GitHubLicenseSummary(key="gpl", name="GPL", spdx_id="GPL-3.0")}
    )
    result = assess_repository_license(
        mit_repo,
        repository_name="org/nolic",
        license_info=conflicting,
        investigation_id="fixture",
    )
    assert result.status == LicenseEligibilityStatus.CONFLICTING
    assert len({record.evidence_id for record in result.evidence}) == 2
    assert all(record.is_contradictory for record in result.evidence)
    assert result.permission_to_redistribute is None

    unavailable = assess_repository_license(
        no_lic_repo,
        repository_name="org/nolic",
        license_lookup_failed=True,
        investigation_id="fixture",
    )
    assert unavailable.status == LicenseEligibilityStatus.UNKNOWN
    assert unavailable.permission_to_redistribute is None
