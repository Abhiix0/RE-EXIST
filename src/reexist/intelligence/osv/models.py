"""Typed models and configuration for the read-only OSV vulnerability provider."""

from __future__ import annotations

from pydantic import AnyHttpUrl, AwareDatetime, BaseModel, ConfigDict, Field

from reexist import __version__
from reexist.models import ReexistBaseModel


class OSVConfig(ReexistBaseModel):
    """Configuration for the read-only OSV v1 API client."""

    base_url: AnyHttpUrl = Field(default=AnyHttpUrl("https://api.osv.dev"))
    timeout_seconds: float = Field(default=10.0, gt=0.0, le=60.0)
    max_retries: int = Field(default=2, ge=0, le=5)
    request_budget: int = Field(default=30, ge=1, le=500)
    max_response_bytes: int = Field(default=2_000_000, ge=1024, le=10_000_000)
    user_agent: str = Field(default=f"reexist/{__version__}", min_length=3, max_length=200)


class OSVVulnerability(BaseModel):
    """Normalized OSV vulnerability advisory record."""

    model_config = ConfigDict(extra="ignore", str_strip_whitespace=True)

    id: str = Field(min_length=1)
    summary: str | None = Field(default=None)
    details: str | None = Field(default=None)
    aliases: list[str] = Field(default_factory=list)
    published: AwareDatetime | None = Field(default=None)
    modified: AwareDatetime | None = Field(default=None)
    fixed_versions: list[str] = Field(default_factory=list)
    advisory_url: AnyHttpUrl | None = Field(default=None)


class OSVQueryResult(ReexistBaseModel):
    """Result of querying OSV for one package (and optional version)."""

    ecosystem: str
    package_name: str
    version: str | None = Field(default=None)
    vulnerabilities: list[OSVVulnerability] = Field(default_factory=list)
    retrieved_at: AwareDatetime
