"""Typed models and configuration for the read-only PyPI metadata provider."""

from __future__ import annotations

import re

from pydantic import AnyHttpUrl, AwareDatetime, BaseModel, ConfigDict, Field

from reexist import __version__
from reexist.models import ReexistBaseModel

_PYPI_NAME_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?$")


def normalize_pypi_name(name: str) -> str:
    """Validate and PEP-503-normalize a PyPI package name."""
    cleaned = name.strip()
    if not cleaned or not _PYPI_NAME_RE.match(cleaned):
        raise ValueError(f"Invalid PyPI package name {name!r}.")
    return re.sub(r"[-_.]+", "-", cleaned).lower()


class PyPIConfig(ReexistBaseModel):
    """Configuration for the read-only PyPI JSON API client."""

    base_url: AnyHttpUrl = Field(default=AnyHttpUrl("https://pypi.org"))
    timeout_seconds: float = Field(default=10.0, gt=0.0, le=60.0)
    request_budget: int = Field(default=30, ge=1, le=500)
    max_response_bytes: int = Field(default=2_000_000, ge=1024, le=10_000_000)
    user_agent: str = Field(default=f"reexist/{__version__}", min_length=3, max_length=200)


class PyPIReleaseSummary(BaseModel):
    """Metadata summary for a single PyPI release version."""

    model_config = ConfigDict(extra="ignore", str_strip_whitespace=True)

    version: str = Field(min_length=1)
    upload_time_iso_8601: AwareDatetime | None = Field(default=None)
    yanked: bool = Field(default=False)
    yanked_reason: str | None = Field(default=None)
    requires_python: str | None = Field(default=None)


class PyPIPackageMetadata(BaseModel):
    """Typed PyPI project metadata parsed from `/pypi/<package>/json`."""

    model_config = ConfigDict(extra="ignore", str_strip_whitespace=True)

    name: str = Field(min_length=1)
    version: str = Field(min_length=1)
    summary: str | None = Field(default=None)
    license: str | None = Field(default=None)
    requires_python: str | None = Field(default=None)
    requires_dist: list[str] = Field(default_factory=list)
    project_urls: dict[str, str] = Field(default_factory=dict)
    home_page: str | None = Field(default=None)
    package_url: AnyHttpUrl | None = Field(default=None)
    releases: list[PyPIReleaseSummary] = Field(default_factory=list)
    yanked_versions: list[str] = Field(default_factory=list)
    recent_downloads: int | None = Field(default=None, ge=0)

    def matches_github_repository(self, full_name: str) -> bool:
        """Return True only if project_urls or home_page explicitly references `owner/repo`."""
        target = full_name.strip().lower()
        candidates = [self.home_page or "", *self.project_urls.values()]
        return any(f"github.com/{target}" in url.lower() for url in candidates)
