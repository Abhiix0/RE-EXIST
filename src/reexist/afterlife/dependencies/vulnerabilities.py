"""Dependency vulnerability exposure assessment using OSV observations."""

from __future__ import annotations

import asyncio
from enum import StrEnum
from hashlib import sha256

from pydantic import AnyUrl, Field

from reexist.afterlife.dependencies.inventory import DependencyEntry, DependencyInventory
from reexist.intelligence.osv import (
    OSVBudgetExhaustedError,
    OSVClient,
    OSVClientError,
    OSVVulnerability,
)
from reexist.models import (
    ClaimEpistemicStatus,
    ErrorSeverity,
    EvidenceRecord,
    EvidenceReliability,
    InvestigationError,
    ReexistBaseModel,
    Risk,
    RiskSeverity,
    SourceType,
)


class VulnerabilityExposureStatus(StrEnum):
    """Distinguishes confirmed exposure, unresolved ranges, and provider-empty results."""

    CONFIRMED_AFFECTED = "confirmed_affected"
    POTENTIALLY_AFFECTED_UNRESOLVED = "potentially_affected_unresolved"
    NO_KNOWN_VULNERABILITIES_RETURNED = "no_known_vulnerabilities_returned"
    UNKNOWN = "unknown"


class DependencyVulnerabilityItem(ReexistBaseModel):
    """Vulnerability exposure finding for a single dependency entry."""

    dependency: DependencyEntry
    status: VulnerabilityExposureStatus
    advisories: list[OSVVulnerability] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


class VulnerabilityAssessment(ReexistBaseModel):
    """Aggregated dependency vulnerability assessment preserving unknowns."""

    items: list[DependencyVulnerabilityItem] = Field(default_factory=list)
    security_risks: list[Risk] = Field(default_factory=list)
    evidence: list[EvidenceRecord] = Field(default_factory=list)
    unknowns: list[str] = Field(default_factory=list)
    errors: list[InvestigationError] = Field(default_factory=list)


async def assess_dependency_vulnerabilities(
    inventory: DependencyInventory,
    *,
    osv_client: OSVClient | None = None,
    investigation_id: str,
    max_packages: int = 15,
) -> VulnerabilityAssessment:
    """Assess known OSV vulnerability exposure without equating empty results to security proof."""
    items: list[DependencyVulnerabilityItem] = []
    risks: list[Risk] = []
    evidence: list[EvidenceRecord] = []
    unknowns: list[str] = []
    errors: list[InvestigationError] = []

    if osv_client is None:
        unknowns.append("OSV client not configured; vulnerability exposure is unknown.")
        for entry in inventory.entries[:max_packages]:
            items.append(
                DependencyVulnerabilityItem(
                    dependency=entry,
                    status=VulnerabilityExposureStatus.UNKNOWN,
                    notes=["OSV provider not configured."],
                )
            )
        return VulnerabilityAssessment(items=items, unknowns=unknowns)

    for entry in inventory.entries[:max_packages]:
        try:
            result = await osv_client.query_package(
                entry.normalized_name,
                ecosystem="PyPI",
                version=entry.resolved_version,
            )
        except asyncio.CancelledError:
            raise
        except OSVClientError as exc:
            errors.append(
                InvestigationError(
                    code="OSV_QUERY_ERROR",
                    details={"budget_limited": "true"}
                    if isinstance(exc, OSVBudgetExhaustedError)
                    else {},
                    message=str(exc),
                    component="afterlife.dependencies.vulnerabilities",
                    severity=ErrorSeverity.RECOVERABLE,
                )
            )
            items.append(
                DependencyVulnerabilityItem(
                    dependency=entry,
                    status=VulnerabilityExposureStatus.UNKNOWN,
                    notes=[f"OSV lookup failed: {exc}"],
                )
            )
            continue

        if not result.vulnerabilities:
            items.append(
                DependencyVulnerabilityItem(
                    dependency=entry,
                    status=VulnerabilityExposureStatus.NO_KNOWN_VULNERABILITIES_RETURNED,
                    notes=[
                        "No known vulnerabilities returned by OSV for queried scope "
                        "(not proof of absence of vulnerabilities)."
                    ],
                )
            )
            continue

        is_resolved = entry.resolved_version is not None
        status = (
            VulnerabilityExposureStatus.CONFIRMED_AFFECTED
            if is_resolved
            else VulnerabilityExposureStatus.POTENTIALLY_AFFECTED_UNRESOLVED
        )
        notes = [
            f"OSV returned {len(result.vulnerabilities)} advisory/advisories for "
            f"{entry.normalized_name}"
            + (f"=={entry.resolved_version}." if is_resolved else " (version unresolved).")
        ]

        for vuln in result.vulnerabilities[:5]:
            adv_url = vuln.advisory_url or AnyUrl(f"https://osv.dev/vulnerability/{vuln.id}")
            version = entry.resolved_version or "unresolved"
            identity = f"{entry.normalized_name}:{version}:{vuln.id}"
            evidence.append(
                EvidenceRecord(
                    evidence_id=f"osv-{sha256(identity.encode()).hexdigest()}",
                    investigation_id=investigation_id,
                    source_url=adv_url,
                    source_type=SourceType.OSV_ADVISORY,
                    retrieved_at=result.retrieved_at,
                    claim=(
                        f"{entry.normalized_name} advisory {vuln.id}: "
                        f"{vuln.summary or 'OSV advisory'}"
                    ),
                    extract=(
                        f"version={entry.resolved_version or 'unresolved'}, "
                        f"fixed={', '.join(vuln.fixed_versions) or 'unknown'}"
                    ),
                    epistemic_status=(
                        ClaimEpistemicStatus.VERIFIED_OBSERVATION
                        if is_resolved
                        else ClaimEpistemicStatus.REASONABLE_INFERENCE
                    ),
                    reliability=EvidenceReliability.HIGH,
                )
            )

        risks.append(
            Risk(
                title=f"OSV advisories for {entry.normalized_name}",
                description=notes[0],
                severity=RiskSeverity.HIGH if is_resolved else RiskSeverity.MEDIUM,
                mitigation=(
                    "Upgrade to fixed version(s): "
                    f"{', '.join(result.vulnerabilities[0].fixed_versions)}"
                    if result.vulnerabilities[0].fixed_versions
                    else "Review OSV advisory details and pin a patched release."
                ),
            )
        )
        items.append(
            DependencyVulnerabilityItem(
                dependency=entry,
                status=status,
                advisories=result.vulnerabilities,
                notes=notes,
            )
        )

    return VulnerabilityAssessment(
        items=items,
        security_risks=risks,
        evidence=evidence,
        unknowns=unknowns,
        errors=errors,
    )
