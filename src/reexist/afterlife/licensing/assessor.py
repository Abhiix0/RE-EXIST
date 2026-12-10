"""Evidence-backed license eligibility assessment for AFTERLIFE."""

from __future__ import annotations

from enum import StrEnum
from hashlib import sha256

from pydantic import AnyUrl, Field

from reexist.intelligence.github import GitHubLicenseInfo, GitHubRepository
from reexist.models import EvidenceRecord, EvidenceReliability, ReexistBaseModel, SourceType

_PERMISSIVE_SPDX = {
    "MIT",
    "APACHE-2.0",
    "BSD-2-CLAUSE",
    "BSD-3-CLAUSE",
    "ISC",
    "UNLICENSE",
    "CC0-1.0",
    "MPL-2.0",
}
_COPYLEFT_SPDX = {"GPL-2.0", "GPL-3.0", "GPL-2.0-ONLY", "GPL-3.0-ONLY", "AGPL-3.0", "LGPL-3.0"}


class LicenseEligibilityStatus(StrEnum):
    """Distinguishes permissive, copyleft, missing, custom, and conflicting licenses."""

    PERMISSIVE_COMPATIBLE = "permissive_compatible"
    COPYLEFT_OBLIGATIONS = "copyleft_obligations"
    MISSING_LICENSE = "missing_license"
    CUSTOM_OR_UNRECOGNIZED = "custom_or_unrecognized"
    CONFLICTING = "conflicting"
    UNKNOWN = "unknown"


class LicenseAssessment(ReexistBaseModel):
    """Structured license assessment separating rights, obligations, and legal uncertainty."""

    repository: str = Field(min_length=3)
    status: LicenseEligibilityStatus
    spdx_id: str | None = Field(default=None)
    source_available: bool = Field(default=True)
    permission_to_modify: bool | None = Field(default=None)
    permission_to_redistribute: bool | None = Field(default=None)
    obligations: list[str] = Field(default_factory=list)
    legal_questions: list[str] = Field(default_factory=list)
    conflicts: list[str] = Field(default_factory=list)
    disclaimer: str = Field(
        default="Informational assessment only; not legal advice or a legal guarantee."
    )
    evidence: list[EvidenceRecord] = Field(default_factory=list)


def assess_repository_license(
    repo: GitHubRepository | None,
    *,
    repository_name: str,
    license_info: GitHubLicenseInfo | None = None,
    dependency_licenses: dict[str, list[str]] | None = None,
    investigation_id: str | None = None,
    license_lookup_failed: bool = False,
) -> LicenseAssessment:
    """Assess repository and dependency licenses while preserving legal uncertainty."""
    target = repo.full_name if repo is not None else repository_name
    repo_spdx = repo.license.spdx_id if repo and repo.license else None
    file_spdx = license_info.license.spdx_id if license_info and license_info.license else None

    conflicts: list[str] = []
    if (
        repo_spdx
        and file_spdx
        and repo_spdx.upper() != "NOASSERTION"
        and file_spdx.upper() != "NOASSERTION"
        and repo_spdx.upper() != file_spdx.upper()
    ):
        conflicts.append(
            f"Repository metadata SPDX ({repo_spdx}) conflicts with LICENSE file ({file_spdx})."
        )

    evidence: list[EvidenceRecord] = []
    if investigation_id is not None and repo is not None:
        observations = [
            ("metadata", str(repo.html_url), repo_spdx),
        ]
        if license_info is not None:
            url = license_info.html_url or AnyUrl(f"https://api.github.com/repos/{target}/license")
            observations.append(("license endpoint", str(url), file_spdx))
        for source, url_text, identifier in observations:
            token = sha256(f"{target}:{source}:{identifier}".encode()).hexdigest()
            evidence.append(
                EvidenceRecord(
                    evidence_id=f"github-license-{token}",
                    investigation_id=investigation_id,
                    source_type=SourceType.GITHUB_REPO,
                    source_url=AnyUrl(url_text),
                    claim=f"GitHub {source} returned license metadata for {target}.",
                    extract=f"Reported SPDX identifier: {identifier or 'unavailable'}.",
                    reliability=EvidenceReliability.HIGH,
                    is_contradictory=bool(conflicts),
                )
            )
    if license_lookup_failed:
        return LicenseAssessment(
            repository=target,
            status=LicenseEligibilityStatus.UNKNOWN,
            spdx_id=repo_spdx,
            source_available=False,
            legal_questions=["GitHub's license endpoint could not be verified."],
            evidence=evidence,
        )

    effective_spdx = file_spdx or repo_spdx
    legal_questions: list[str] = []
    obligations: list[str] = []

    if conflicts:
        return LicenseAssessment(
            repository=target,
            status=LicenseEligibilityStatus.CONFLICTING,
            spdx_id=effective_spdx,
            permission_to_modify=None,
            permission_to_redistribute=None,
            conflicts=conflicts,
            legal_questions=["Resolve conflicting license declarations before redistribution."],
            evidence=evidence,
        )

    if effective_spdx is None and license_info is None and repo is None:
        return LicenseAssessment(
            repository=target,
            status=LicenseEligibilityStatus.UNKNOWN,
            legal_questions=["Repository and license metadata were not retrieved."],
            evidence=evidence,
        )

    if effective_spdx is None and license_info is None:
        return LicenseAssessment(
            repository=target,
            status=LicenseEligibilityStatus.MISSING_LICENSE,
            permission_to_modify=False,
            permission_to_redistribute=False,
            legal_questions=[
                "No license detected; public source availability does not grant "
                "redistribution rights."
            ],
            evidence=evidence,
        )

    if effective_spdx is None or effective_spdx.upper() == "NOASSERTION":
        return LicenseAssessment(
            repository=target,
            status=LicenseEligibilityStatus.CUSTOM_OR_UNRECOGNIZED,
            spdx_id=effective_spdx,
            permission_to_modify=None,
            permission_to_redistribute=None,
            legal_questions=[
                "License text is custom or unrecognized (NOASSERTION); "
                "manual legal review required."
            ],
            evidence=evidence,
        )

    upper = effective_spdx.upper()
    if upper in _PERMISSIVE_SPDX:
        status = LicenseEligibilityStatus.PERMISSIVE_COMPATIBLE
        can_mod: bool | None = True
        can_redist: bool | None = True
        obligations.append("Retain copyright notice and license text.")
    elif any(upper.startswith(prefix) for prefix in _COPYLEFT_SPDX):
        status = LicenseEligibilityStatus.COPYLEFT_OBLIGATIONS
        can_mod = True
        can_redist = True
        obligations.append(
            f"Copyleft ({effective_spdx}) requires source disclosure/license parity."
        )
        legal_questions.append("Verify compatibility with downstream project licensing.")
    else:
        status = LicenseEligibilityStatus.CUSTOM_OR_UNRECOGNIZED
        can_mod = None
        can_redist = None
        legal_questions.append(f"Review terms of SPDX identifier '{effective_spdx}'.")

    for dep_name, dep_lics in (dependency_licenses or {}).items():
        for lic in dep_lics:
            if (
                any(lic.upper().startswith(cp) for cp in _COPYLEFT_SPDX)
                and upper in _PERMISSIVE_SPDX
            ):
                legal_questions.append(
                    f"Dependency '{dep_name}' uses copyleft license '{lic}' "
                    f"alongside '{effective_spdx}'."
                )

    return LicenseAssessment(
        repository=target,
        status=status,
        spdx_id=effective_spdx,
        permission_to_modify=can_mod,
        permission_to_redistribute=can_redist,
        obligations=obligations,
        legal_questions=legal_questions,
        evidence=evidence,
    )
