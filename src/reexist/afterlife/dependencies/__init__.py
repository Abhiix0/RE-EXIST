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

__all__ = [
    "DependencyEntry",
    "DependencyHealthAssessment",
    "DependencyHealthItem",
    "DependencyHealthStatus",
    "DependencyInventory",
    "assess_dependency_health",
    "build_dependency_inventory",
]
