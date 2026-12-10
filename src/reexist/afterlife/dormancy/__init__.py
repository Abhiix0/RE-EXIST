"""AFTERLIFE dormancy classification package."""

from reexist.afterlife.dormancy.analyzer import (
    detect_explicit_lifecycle_signal,
    extract_maintenance_signals,
    is_automated_commit,
)
from reexist.afterlife.dormancy.classifier import classify_dormancy
from reexist.afterlife.dormancy.models import (
    DormancyAssessment,
    DormancyThresholds,
    ExplicitLifecycleSignal,
    MaintenanceSignals,
    ReasoningFactor,
)

__all__ = [
    "DormancyAssessment",
    "DormancyThresholds",
    "ExplicitLifecycleSignal",
    "MaintenanceSignals",
    "ReasoningFactor",
    "classify_dormancy",
    "detect_explicit_lifecycle_signal",
    "extract_maintenance_signals",
    "is_automated_commit",
]
