"""Asynchronous, read-only OSV v1 vulnerability query provider."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from types import TracebackType
from typing import Any

import httpx
from pydantic import AnyHttpUrl

from reexist.intelligence.osv.models import OSVConfig, OSVQueryResult, OSVVulnerability
from reexist.models import utc_now

SleepFn = Callable[[float], Awaitable[None]]


class OSVClientError(Exception):
    """Base error for OSV client operations."""


class OSVBudgetExhaustedError(OSVClientError):
    """Raised when the OSV request budget is exhausted."""


def _extract_fixed_versions(raw_vuln: dict[str, Any], package_name: str) -> list[str]:
    fixed: list[str] = []
    for affected in raw_vuln.get("affected", []):
        if not isinstance(affected, dict):
            continue
        pkg = affected.get("package", {})
        if isinstance(pkg, dict) and pkg.get("name", "").lower() != package_name.lower():
            continue
        for rng in affected.get("ranges", []):
            if not isinstance(rng, dict):
                continue
            for ev in rng.get("events", []):
                if isinstance(ev, dict) and "fixed" in ev:
                    fixed.append(str(ev["fixed"]))
    return fixed


class OSVClient:
    """Bounded, read-only client for OSV v1 vulnerability queries."""

    def __init__(
        self,
        config: OSVConfig | None = None,
        *,
        http_transport: httpx.AsyncBaseTransport | None = None,
        sleep_fn: SleepFn = asyncio.sleep,
    ) -> None:
        self.config = config or OSVConfig()
        self._http_transport = http_transport
        self._sleep_fn = sleep_fn
        self._client: httpx.AsyncClient | None = None
        self._requests_used = 0

    @property
    def requests_used(self) -> int:
        """Total outbound OSV requests consumed."""
        return self._requests_used

    async def __aenter__(self) -> OSVClient:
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
        """Close the underlying HTTPX client."""
        if self._client is not None:
            await self._client.aclose()
            self._client = None

    async def query_package(
        self,
        package_name: str,
        *,
        ecosystem: str = "PyPI",
        version: str | None = None,
    ) -> OSVQueryResult:
        """Query OSV `/v1/query` for a package (and optional exact version)."""
        cleaned_name = package_name.strip()
        if not cleaned_name:
            raise ValueError("package_name must not be empty.")

        body: dict[str, Any] = {"package": {"ecosystem": ecosystem, "name": cleaned_name}}
        if version is not None and version.strip():
            body["version"] = version.strip()

        client = self._ensure_client()
        for attempt in range(self.config.max_retries + 1):
            if self._requests_used >= self.config.request_budget:
                raise OSVBudgetExhaustedError(
                    f"OSV request budget exhausted ({self.config.request_budget})."
                )
            self._requests_used += 1
            try:
                response = await client.post(
                    "/v1/query",
                    json=body,
                    headers={"Accept": "application/json", "User-Agent": self.config.user_agent},
                )
            except asyncio.CancelledError:
                raise
            except httpx.HTTPError as exc:
                if attempt < self.config.max_retries:
                    await self._sleep_fn(0.2 * (2**attempt))
                    continue
                raise OSVClientError(f"OSV request failed: {type(exc).__name__}") from exc

            if 300 <= response.status_code < 400:
                raise OSVClientError(f"Rejected OSV redirect ({response.status_code}).")
            if response.status_code >= 500 and attempt < self.config.max_retries:
                await self._sleep_fn(0.2 * (2**attempt))
                continue
            if response.status_code >= 400:
                raise OSVClientError(f"OSV API error ({response.status_code}).")
            if len(response.content) > self.config.max_response_bytes:
                raise OSVClientError("OSV response exceeded max_response_bytes.")

            try:
                payload = response.json()
            except ValueError as exc:
                raise OSVClientError("OSV returned invalid JSON.") from exc

            if not isinstance(payload, dict):
                raise OSVClientError("Malformed OSV JSON response.")

            vulns: list[OSVVulnerability] = []
            for raw in payload.get("vulns", []):
                if not isinstance(raw, dict) or not raw.get("id"):
                    continue
                vuln_id = str(raw["id"])
                vulns.append(
                    OSVVulnerability(
                        id=vuln_id,
                        summary=raw.get("summary"),
                        details=raw.get("details"),
                        aliases=[str(a) for a in raw.get("aliases", [])],
                        published=raw.get("published"),
                        modified=raw.get("modified"),
                        fixed_versions=_extract_fixed_versions(raw, cleaned_name),
                        advisory_url=AnyHttpUrl(f"https://osv.dev/vulnerability/{vuln_id}"),
                    )
                )

            return OSVQueryResult(
                ecosystem=ecosystem,
                package_name=cleaned_name,
                version=version,
                vulnerabilities=vulns,
                retrieved_at=utc_now(),
            )

        raise OSVClientError("OSV request failed after exhausting retries.")
