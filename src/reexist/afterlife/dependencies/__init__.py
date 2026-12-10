"""AFTERLIFE dependency, vulnerability, and health intelligence package."""

from reexist.afterlife.dependencies.inventory import (
    DependencyEntry,
    DependencyInventory,
    build_dependency_inventory,
)

__all__ = [
    "DependencyEntry",
    "DependencyInventory",
    "build_dependency_inventory",
]
