"""Typed models and configuration for the read-only deps.dev v3 API provider."""

from __future__ import annotations

from typing import Literal

from pydantic import AnyHttpUrl, AwareDatetime, BaseModel, ConfigDict, Field

from reexist import __version__
from reexist.models import ReexistBaseModel


class DepsDevConfig(ReexistBaseModel):
    """Configuration for the read-only deps.dev v3 API client."""

    base_url: AnyHttpUrl = Field(default=AnyHttpUrl("https://api.deps.dev"))
    timeout_seconds: float = Field(default=10.0, gt=0.0, le=60.0)
    request_budget: int = Field(default=30, ge=1, le=500)
    max_response_bytes: int = Field(default=2_000_000, ge=1024, le=10_000_000)
    user_agent: str = Field(default=f"reexist/{__version__}", min_length=3, max_length=200)


class DepsDevVersionSummary(BaseModel):
    """Summary of an available package version in deps.dev."""

    model_config = ConfigDict(extra="ignore", str_strip_whitespace=True)

    system: str
    name: str
    version: str
    published_at: AwareDatetime | None = Field(default=None, alias="publishedAt")
    is_default: bool = Field(default=False, alias="isDefault")


class DepsDevPackageInfo(BaseModel):
    """Package-level metadata from deps.dev."""

    model_config = ConfigDict(extra="ignore", str_strip_whitespace=True)

    system: str
    name: str
    versions: list[DepsDevVersionSummary] = Field(default_factory=list)


class DepsDevVersionDetails(BaseModel):
    """Version-level metadata including licenses and advisory identifiers."""

    model_config = ConfigDict(extra="ignore", str_strip_whitespace=True)

    system: str
    name: str
    version: str
    published_at: AwareDatetime | None = Field(default=None, alias="publishedAt")
    is_default: bool = Field(default=False, alias="isDefault")
    licenses: list[str] = Field(default_factory=list)
    advisory_ids: list[str] = Field(default_factory=list)


class DepsDevDependencyNode(BaseModel):
    """Node in a deps.dev resolved dependency graph."""

    model_config = ConfigDict(extra="ignore", str_strip_whitespace=True)

    system: str
    name: str
    version: str
    relation: str = Field(default="UNKNOWN")
    errors: list[str] = Field(default_factory=list)


class DepsDevDependencyGraph(ReexistBaseModel):
    """Reference-environment dependency graph and retrieval provenance."""

    source_url: AnyHttpUrl
    retrieved_at: AwareDatetime
    freshness: Literal["fresh", "cached", "revalidated"]
    nodes: list[DepsDevDependencyNode]
