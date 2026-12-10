"""AFTERLIFE dependency, vulnerability, and health intelligence package."""

from reexist.afterlife.dependencies.health import (
    DependencyHealthAssessment,
    DependencyHealthItem,
    DependencyHealthStatus,
    assess_dependency_health,
)
from reexist.afterlife.dependencies.inventory import (
    DependencyEntry,
    DependencyInventory,
    build_dependency_inventory,
)
from reexist.afterlife.dependencies.vulnerabilities import (
    DependencyVulnerabilityItem,
    VulnerabilityAssessment,
    VulnerabilityExposureStatus,
    assess_dependency_vulnerabilities,
)

__all__ = [
    "DependencyEntry",
    "DependencyHealthAssessment",
    "DependencyHealthItem",
    "DependencyHealthStatus",
    "DependencyInventory",
    "DependencyVulnerabilityItem",
    "VulnerabilityAssessment",
    "VulnerabilityExposureStatus",
    "assess_dependency_health",
    "assess_dependency_vulnerabilities",
    "build_dependency_inventory",
]
