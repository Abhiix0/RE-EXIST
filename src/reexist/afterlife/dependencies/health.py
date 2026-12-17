"""Dependency health and Python migration risk analysis."""

from __future__ import annotations

import asyncio
import re
from datetime import datetime
from enum import StrEnum
from hashlib import sha256

from pydantic import AnyUrl, Field, ValidationError

from reexist.afterlife.dependencies.inventory import DependencyEntry, DependencyInventory
from reexist.intelligence.depsdev import (
    DepsDevBudgetExhaustedError,
    DepsDevClient,
    DepsDevClientError,
    DepsDevDependencyNode,
    DepsDevNotFoundError,
)
from reexist.intelligence.pypi import (
    PyPIBudgetExhaustedError,
    PyPIClient,
    PyPIClientError,
    PyPINotFoundError,
    normalize_pypi_name,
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
    observed_dependency_nodes: list[DepsDevDependencyNode] = Field(default_factory=list)


class DependencyHealthAssessment(ReexistBaseModel):
    """Aggregated dependency health and migration risks."""

    items: list[DependencyHealthItem] = Field(default_factory=list)
    migration_risks: list[Risk] = Field(default_factory=list)
    unknowns: list[str] = Field(default_factory=list)
    errors: list[InvestigationError] = Field(default_factory=list)
    evidence: list[EvidenceRecord] = Field(default_factory=list)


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
    depsdev_client: DepsDevClient | None = None,
    investigation_id: str | None = None,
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
    evidence: list[EvidenceRecord] = []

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
        except (PyPIClientError, ValidationError, ValueError) as exc:
            errors.append(
                InvestigationError(
                    code="PYPI_HEALTH_ERROR",
                    details={"budget_limited": "true"}
                    if isinstance(exc, PyPIBudgetExhaustedError)
                    else {},
                    message=f"PyPI package lookup failed: {type(exc).__name__}.",
                    component="afterlife.dependencies.health",
                    severity=ErrorSeverity.RECOVERABLE,
                )
            )
            items.append(
                DependencyHealthItem(
                    dependency=entry,
                    status=DependencyHealthStatus.UNKNOWN,
                    notes=[f"PyPI lookup failed: {type(exc).__name__}."],
                )
            )
            continue

        notes: list[str] = []
        status = DependencyHealthStatus.HEALTHY
        if investigation_id is not None:
            name = normalize_pypi_name(entry.normalized_name)
            pypi_url = f"{str(pypi_client.config.base_url).rstrip('/')}/pypi/{name}/json"
            token = sha256(f"{pypi_url}:{pkg.version}:{pkg.requires_python}".encode()).hexdigest()
            evidence.append(
                EvidenceRecord(
                    evidence_id=f"pypi-dependency-{token}",
                    investigation_id=investigation_id,
                    source_url=AnyUrl(pypi_url),
                    source_type=SourceType.PYPI_PACKAGE,
                    claim=f"PyPI returned package metadata for {name}.",
                    extract=(
                        f"Reported current version: {pkg.version[:100]}. "
                        f"Requires-Python: {(pkg.requires_python or 'unspecified')[:200]}."
                    ),
                    reliability=EvidenceReliability.HIGH,
                )
            )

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

    if depsdev_client is not None:
        graphs: dict[tuple[str, str], list[DepsDevDependencyNode]] = {}
        for item in items:
            entry = item.dependency
            version = entry.resolved_version
            if version is None or entry.is_dynamic_unresolved:
                continue
            try:
                name = normalize_pypi_name(entry.normalized_name)
            except ValueError:
                unknowns.append(
                    "A dependency declaration could not be identified as a PyPI package."
                )
                continue
            key = (name, version)
            if key in graphs:
                item.observed_dependency_nodes = graphs[key]
                continue
            graphs[key] = []
            try:
                graph = await depsdev_client.get_dependency_graph("pypi", *key)
            except DepsDevNotFoundError:
                unknowns.append(f"No usable deps.dev dependency graph for {key[0]} {version}.")
                continue
            except (DepsDevClientError, ValidationError, ValueError) as exc:
                errors.append(
                    InvestigationError(
                        code="DEPS_DEV_GRAPH_ERROR",
                        details={"budget_limited": "true"}
                        if isinstance(exc, DepsDevBudgetExhaustedError)
                        else {},
                        message=f"deps.dev dependency graph lookup failed: {type(exc).__name__}.",
                        component="afterlife.dependencies.health",
                        severity=ErrorSeverity.RECOVERABLE,
                    )
                )
                continue

            nodes = graph.nodes
            if not any(node.relation == "SELF" for node in nodes):
                unknowns.append(f"No usable deps.dev dependency graph for {key[0]} {version}.")
                continue
            graphs[key] = nodes
            item.observed_dependency_nodes = nodes
            if any(node.errors for node in nodes):
                unknowns.append(f"deps.dev reported resolution errors for {key[0]} {version}.")
            if investigation_id is not None:
                url = str(graph.source_url)
                evidence.append(
                    EvidenceRecord(
                        evidence_id=f"depsdev-graph-{sha256(url.encode()).hexdigest()}",
                        investigation_id=investigation_id,
                        source_url=AnyUrl(url),
                        source_type=SourceType.DEPS_DEV,
                        retrieved_at=graph.retrieved_at,
                        notes=f"Provider response freshness: {graph.freshness}.",
                        claim=(f"deps.dev returned a dependency graph for {key[0]} {version}."),
                        extract=(
                            f"{len(nodes)} nodes including the root. The graph describes a "
                            "reference environment. The repository installation was not run."
                        ),
                        epistemic_status=ClaimEpistemicStatus.VERIFIED_OBSERVATION,
                        reliability=EvidenceReliability.HIGH,
                    )
                )

    return DependencyHealthAssessment(
        items=items,
        migration_risks=risks,
        unknowns=unknowns,
        errors=errors,
        evidence=evidence,
    )
