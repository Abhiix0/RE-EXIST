"""Dependency health and Python migration risk analysis."""

from __future__ import annotations

import asyncio
import re
from datetime import datetime
from enum import StrEnum

from pydantic import Field

from reexist.afterlife.dependencies.inventory import DependencyEntry, DependencyInventory
from reexist.intelligence.pypi import PyPIClient, PyPIClientError, PyPINotFoundError
from reexist.models import (
    ErrorSeverity,
    InvestigationError,
    ReexistBaseModel,
    Risk,
    RiskSeverity,
    utc_now,
)

_UPPER_PY_RE = re.compile(r"<(3\.\d+)")


class DependencyHealthStatus(StrEnum):
    """Health classification for a single dependency."""

    HEALTHY = "healthy"
    OUTDATED_PIN = "outdated_pin"
    UNSUPPORTED_PYTHON = "unsupported_python"
    POTENTIALLY_DISCONTINUED = "potentially_discontinued"
    UNRESOLVED = "unresolved"
    UNKNOWN = "unknown"


class DependencyHealthItem(ReexistBaseModel):
    """Health assessment for one normalized dependency entry."""

    dependency: DependencyEntry
    status: DependencyHealthStatus = DependencyHealthStatus.UNKNOWN
    latest_version: str | None = Field(default=None)
    requires_python: str | None = Field(default=None)
    notes: list[str] = Field(default_factory=list)


class DependencyHealthAssessment(ReexistBaseModel):
    """Aggregated dependency health and migration risks."""

    items: list[DependencyHealthItem] = Field(default_factory=list)
    migration_risks: list[Risk] = Field(default_factory=list)
    unknowns: list[str] = Field(default_factory=list)
    errors: list[InvestigationError] = Field(default_factory=list)


def _python_upper_bound_blocks_target(
    requires_python: str | None,
    target_minor: tuple[int, int],
) -> bool:
    if not requires_python:
        return False
    for match in _UPPER_PY_RE.finditer(requires_python):
        major, minor = (int(x) for x in match.group(1).split("."))
        if (major, minor) <= target_minor:
            return True
    return False


async def assess_dependency_health(
    inventory: DependencyInventory,
    *,
    pypi_client: PyPIClient | None = None,
    target_python_minor: tuple[int, int] = (3, 12),
    stale_release_days: int = 1095,
    reference_time: datetime | None = None,
    max_packages: int = 15,
) -> DependencyHealthAssessment:
    """Evaluate dependency health and migration risks using verified PyPI metadata."""
    now = reference_time or utc_now()
    items: list[DependencyHealthItem] = []
    risks: list[Risk] = []
    unknowns: list[str] = []
    errors: list[InvestigationError] = []

    if inventory.has_dynamic_manifests:
        unknowns.append(
            f"Dynamic manifests ({', '.join(inventory.unresolved_sources)}) may omit dependencies."
        )

    for entry in inventory.entries[:max_packages]:
        if entry.is_dynamic_unresolved:
            items.append(
                DependencyHealthItem(
                    dependency=entry,
                    status=DependencyHealthStatus.UNRESOLVED,
                    notes=["Declared in dynamic/incomplete manifest without resolved version."],
                )
            )
            continue

        if pypi_client is None:
            items.append(
                DependencyHealthItem(
                    dependency=entry,
                    status=DependencyHealthStatus.UNKNOWN,
                    notes=["PyPI client not configured; package health unverified."],
                )
            )
            continue

        try:
            pkg = await pypi_client.get_package(entry.normalized_name)
        except asyncio.CancelledError:
            raise
        except PyPINotFoundError:
            items.append(
                DependencyHealthItem(
                    dependency=entry,
                    status=DependencyHealthStatus.UNKNOWN,
                    notes=[f"Package '{entry.normalized_name}' not found on PyPI."],
                )
            )
            unknowns.append(f"Package '{entry.normalized_name}' was not found on PyPI.")
            continue
        except PyPIClientError as exc:
            errors.append(
                InvestigationError(
                    code="PYPI_HEALTH_ERROR",
                    message=str(exc),
                    component="afterlife.dependencies.health",
                    severity=ErrorSeverity.RECOVERABLE,
                )
            )
            items.append(
                DependencyHealthItem(
                    dependency=entry,
                    status=DependencyHealthStatus.UNKNOWN,
                    notes=[f"PyPI lookup failed: {exc}"],
                )
            )
            continue

        notes: list[str] = []
        status = DependencyHealthStatus.HEALTHY

        if _python_upper_bound_blocks_target(pkg.requires_python, target_python_minor):
            status = DependencyHealthStatus.UNSUPPORTED_PYTHON
            notes.append(
                f"requires-python '{pkg.requires_python}' excludes Python "
                f"{target_python_minor[0]}.{target_python_minor[1]}."
            )
            risks.append(
                Risk(
                    title=f"Python compatibility constraint on {pkg.name}",
                    description=notes[-1],
                    severity=RiskSeverity.HIGH,
                    mitigation="Upgrade or replace dependency.",
                )
            )
        elif entry.resolved_version and entry.resolved_version in pkg.yanked_versions:
            status = DependencyHealthStatus.OUTDATED_PIN
            notes.append(f"Pinned version {entry.resolved_version} is yanked on PyPI.")
            risks.append(
                Risk(
                    title=f"Yanked dependency version: {pkg.name}=={entry.resolved_version}",
                    description=notes[-1],
                    severity=RiskSeverity.HIGH,
                )
            )
        elif entry.resolved_version and entry.resolved_version != pkg.version:
            status = DependencyHealthStatus.OUTDATED_PIN
            notes.append(f"Pinned at {entry.resolved_version}; latest is {pkg.version}.")

        release_dates = [
            rel.upload_time_iso_8601 for rel in pkg.releases if rel.upload_time_iso_8601 is not None
        ]
        if release_dates:
            days_since = max(0, (now - max(release_dates)).days)
            if days_since > stale_release_days and status == DependencyHealthStatus.HEALTHY:
                status = DependencyHealthStatus.POTENTIALLY_DISCONTINUED
                notes.append(f"No PyPI release in {days_since} days.")

        items.append(
            DependencyHealthItem(
                dependency=entry,
                status=status,
                latest_version=pkg.version,
                requires_python=pkg.requires_python,
                notes=notes,
            )
        )

    return DependencyHealthAssessment(
        items=items,
        migration_risks=risks,
        unknowns=unknowns,
        errors=errors,
    )
