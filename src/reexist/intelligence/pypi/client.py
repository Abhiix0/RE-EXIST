"""Asynchronous, read-only PyPI JSON API client."""

from __future__ import annotations

from types import TracebackType
from typing import Any, Protocol
from urllib.parse import urlparse

import httpx

from reexist.intelligence.pypi.models import (
    PyPIConfig,
    PyPIPackageMetadata,
    PyPIReleaseSummary,
    normalize_pypi_name,
)


class PyPIClientError(Exception):
    """Base error for PyPI intelligence operations."""


class PyPINotFoundError(PyPIClientError):
    """Raised when a PyPI package does not exist."""


class PyPIBudgetExhaustedError(PyPIClientError):
    """Raised when the PyPI client request budget is exhausted."""


class PackageUsageProvider(Protocol):
    """Optional external usage/download provider interface (never fabricated)."""

    async def get_recent_downloads(self, package_name: str) -> int | None:
        """Return verified recent download count if available, else None."""
        ...


class PyPIClient:
    """Bounded, read-only client for PyPI package metadata."""

    def __init__(
        self,
        config: PyPIConfig | None = None,
        *,
        http_transport: httpx.AsyncBaseTransport | None = None,
        usage_provider: PackageUsageProvider | None = None,
    ) -> None:
        self.config = config or PyPIConfig()
        self._http_transport = http_transport
        self._usage_provider = usage_provider
        self._client: httpx.AsyncClient | None = None
        self._requests_used = 0

    @property
    def requests_used(self) -> int:
        """Total outbound PyPI requests consumed."""
        return self._requests_used

    async def __aenter__(self) -> PyPIClient:
        self._ensure_client()
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        await self.aclose()

    def _ensure_client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(
                base_url=str(self.config.base_url).rstrip("/"),
                timeout=httpx.Timeout(self.config.timeout_seconds),
                follow_redirects=False,
                transport=self._http_transport,
            )
        return self._client

    async def aclose(self) -> None:
        """Close the underlying HTTPX client if open."""
        if self._client is not None:
            await self._client.aclose()
            self._client = None

    async def get_package(self, package_name: str) -> PyPIPackageMetadata:
        """Fetch and validate PyPI JSON metadata for `package_name`."""
        normalized = normalize_pypi_name(package_name)
        if self._requests_used >= self.config.request_budget:
            raise PyPIBudgetExhaustedError(
                f"PyPI request budget exhausted ({self.config.request_budget})."
            )
        self._requests_used += 1

        client = self._ensure_client()
        try:
            response = await client.get(
                f"/pypi/{normalized}/json",
                headers={
                    "Accept": "application/json",
                    "User-Agent": self.config.user_agent,
                },
            )
        except httpx.HTTPError as exc:
            raise PyPIClientError(f"PyPI request failed: {type(exc).__name__}") from exc

        if 300 <= response.status_code < 400:
            location = response.headers.get("location", "")
            parsed = urlparse(location)
            base_host = (urlparse(str(self.config.base_url)).netloc or "").lower()
            if parsed.netloc and parsed.netloc.lower() != base_host:
                raise PyPIClientError("Rejected cross-origin PyPI redirect.")
            raise PyPIClientError(f"Unexpected PyPI redirect ({response.status_code}).")

        if response.status_code == 404:
            raise PyPINotFoundError(f"PyPI package {normalized!r} not found.")
        if response.status_code >= 400:
            raise PyPIClientError(f"PyPI API error ({response.status_code}).")
        if len(response.content) > self.config.max_response_bytes:
            raise PyPIClientError("PyPI response exceeded max_response_bytes.")

        try:
            payload: Any = response.json()
        except ValueError as exc:
            raise PyPIClientError("PyPI returned invalid JSON.") from exc

        if not isinstance(payload, dict) or not isinstance(payload.get("info"), dict):
            raise PyPIClientError("Malformed PyPI JSON payload.")

        info = payload["info"]
        version = info.get("version")
        if not isinstance(version, str) or not version.strip():
            raise PyPIClientError("PyPI response did not identify a current package version.")
        raw_releases = payload.get("releases", {})
        releases: list[PyPIReleaseSummary] = []
        yanked_versions: list[str] = []

        if isinstance(raw_releases, dict):
            for ver, files in raw_releases.items():
                if not isinstance(files, list) or not files:
                    releases.append(PyPIReleaseSummary(version=str(ver)))
                    continue
                first = files[0] if isinstance(files[0], dict) else {}
                yanked = any(isinstance(f, dict) and bool(f.get("yanked")) for f in files)
                if yanked:
                    yanked_versions.append(str(ver))
                releases.append(
                    PyPIReleaseSummary(
                        version=str(ver),
                        upload_time_iso_8601=first.get("upload_time_iso_8601"),
                        yanked=yanked,
                        yanked_reason=first.get("yanked_reason"),
                        requires_python=first.get("requires_python"),
                    )
                )

        recent_downloads: int | None = None
        if self._usage_provider is not None:
            recent_downloads = await self._usage_provider.get_recent_downloads(normalized)

        return PyPIPackageMetadata.model_validate(
            {
                "name": info.get("name", normalized),
                "version": version,
                "summary": info.get("summary"),
                "license": info.get("license"),
                "requires_python": info.get("requires_python"),
                "requires_dist": info.get("requires_dist") or [],
                "project_urls": info.get("project_urls") or {},
                "home_page": info.get("home_page"),
                "package_url": info.get("package_url"),
                "releases": releases,
                "yanked_versions": yanked_versions,
                "recent_downloads": recent_downloads,
            }
        )
