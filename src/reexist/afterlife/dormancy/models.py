"""Contracts for AFTERLIFE repository maintenance signals and dormancy classification."""

from __future__ import annotations

from enum import StrEnum
from typing import Literal

from pydantic import AwareDatetime, Field

from reexist.models import (
    ConfidenceLevel,
    EvidenceRecord,
    EvidenceReference,
    MaintenanceStatus,
    ReexistBaseModel,
    utc_now,
)


class ExplicitLifecycleSignal(StrEnum):
    """Explicit maintainer-authored lifecycle declarations."""

    NONE_OBSERVED = "none_observed"
    ARCHIVED = "archived"
    EXPLICITLY_DISCONTINUED = "explicitly_discontinued"
    STABLE_COMPLETE = "stable_complete"
    MOVED_TO_SUCCESSOR = "moved_to_successor"


class DormancyThresholds(ReexistBaseModel):
    """Configurable, provisional thresholds for dormancy classification."""

    active_commit_days: int = Field(default=90, ge=1, le=365)
    low_activity_commit_days: int = Field(default=365, ge=30, le=1095)
    dormant_commit_days: int = Field(default=365, ge=90, le=1825)
    active_issue_response_days: int = Field(default=180, ge=7, le=730)
    stable_release_days: int = Field(default=730, ge=90, le=3650)
    is_provisional: bool = Field(default=True)


class MaintenanceSignals(ReexistBaseModel):
    """Deterministic maintenance observations extracted from repository history."""

    repository: str = Field(min_length=3)
    observed_at: AwareDatetime = Field(default_factory=utc_now)
    is_archived: bool = Field(default=False)
    is_disabled: bool = Field(default=False)
    days_since_last_push: int | None = Field(default=None, ge=0)
    days_since_last_commit: int | None = Field(default=None, ge=0)
    days_since_last_release: int | None = Field(default=None, ge=0)
    days_since_last_pr_merge: int | None = Field(default=None, ge=0)
    recent_commits_90d: int = Field(default=0, ge=0)
    recent_commits_365d: int = Field(default=0, ge=0)
    automated_commits_365d: int = Field(default=0, ge=0)
    meaningful_commits_365d: int = Field(default=0, ge=0)
    maintainer_issue_responses_180d: int = Field(default=0, ge=0)
    recent_pr_merges_180d: int = Field(default=0, ge=0)
    open_issues_count: int = Field(default=0, ge=0)
    total_releases: int | None = Field(default=None, ge=0)
    explicit_signal: ExplicitLifecycleSignal = Field(default=ExplicitLifecycleSignal.NONE_OBSERVED)
    successor_reference: str | None = Field(default=None, max_length=300)
    explicit_evidence_quotes: list[str] = Field(default_factory=list)
    missing_signals: list[str] = Field(default_factory=list)


class ReasoningFactor(ReexistBaseModel):
    """Single explainable factor contributing to a dormancy classification."""

    signal_name: str = Field(min_length=1, max_length=100)
    direction: Literal[
        "supports_active",
        "supports_low_activity",
        "supports_stable",
        "supports_dormant",
        "supports_discontinued",
        "supports_archived",
        "contradictory",
        "unknown",
    ]
    explanation: str = Field(min_length=1, max_length=500)


class DormancyAssessment(ReexistBaseModel):
    """Explainable, evidence-backed repository maintenance classification."""

    repository: str = Field(min_length=3)
    status: MaintenanceStatus
    confidence: ConfidenceLevel
    signals: MaintenanceSignals
    thresholds_used: DormancyThresholds = Field(default_factory=DormancyThresholds)
    reasoning_factors: list[ReasoningFactor] = Field(default_factory=list)
    contradictions: list[str] = Field(default_factory=list)
    unknowns: list[str] = Field(default_factory=list)
    evidence_refs: list[EvidenceReference] = Field(default_factory=list)
    evidence_records: list[EvidenceRecord] = Field(default_factory=list)
