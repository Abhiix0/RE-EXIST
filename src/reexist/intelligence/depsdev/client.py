"""Asynchronous, read-only deps.dev v3 ecosystem provider."""

from __future__ import annotations

from types import TracebackType
from typing import Any
from urllib.parse import quote

import httpx

from reexist.intelligence.depsdev.models import (
    DepsDevConfig,
    DepsDevDependencyNode,
    DepsDevPackageInfo,
    DepsDevVersionDetails,
    DepsDevVersionSummary,
)


class DepsDevClientError(Exception):
    """Base error for deps.dev client operations."""


class DepsDevNotFoundError(DepsDevClientError):
    """Raised when a package or version is not found in deps.dev."""


class DepsDevBudgetExhaustedError(DepsDevClientError):
    """Raised when the deps.dev request budget is exhausted."""


class DepsDevClient:
    """Bounded, read-only client for the deps.dev v3 REST API."""

    def __init__(
        self,
        config: DepsDevConfig | None = None,
        *,
        http_transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.config = config or DepsDevConfig()
        self._http_transport = http_transport
        self._client: httpx.AsyncClient | None = None
        self._requests_used = 0

    @property
    def requests_used(self) -> int:
        """Total outbound deps.dev requests consumed."""
        return self._requests_used

    async def __aenter__(self) -> DepsDevClient:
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

    async def _get_json(self, path: str) -> Any:
        if self._requests_used >= self.config.request_budget:
            raise DepsDevBudgetExhaustedError(
                f"deps.dev request budget exhausted ({self.config.request_budget})."
            )
        self._requests_used += 1
        client = self._ensure_client()
        try:
            response = await client.get(
                path,
                headers={"Accept": "application/json", "User-Agent": self.config.user_agent},
            )
        except httpx.HTTPError as exc:
            raise DepsDevClientError(f"deps.dev request failed: {type(exc).__name__}") from exc

        if 300 <= response.status_code < 400:
            raise DepsDevClientError(f"Rejected deps.dev redirect ({response.status_code}).")
        if response.status_code == 404:
            raise DepsDevNotFoundError(f"deps.dev resource not found: {path}")
        if response.status_code >= 400:
            raise DepsDevClientError(f"deps.dev API error ({response.status_code}).")
        if len(response.content) > self.config.max_response_bytes:
            raise DepsDevClientError("deps.dev response exceeded max_response_bytes.")
        try:
            return response.json()
        except ValueError as exc:
            raise DepsDevClientError("deps.dev returned invalid JSON.") from exc

    async def get_package(self, system: str, name: str) -> DepsDevPackageInfo:
        """Fetch package metadata and available versions from deps.dev."""
        sys_q = quote(system.strip().lower(), safe="")
        name_q = quote(name.strip(), safe="")
        payload = await self._get_json(f"/v3/systems/{sys_q}/packages/{name_q}")
        if not isinstance(payload, dict):
            raise DepsDevClientError("Expected JSON object from deps.dev package endpoint.")

        versions: list[DepsDevVersionSummary] = []
        for raw_ver in payload.get("versions", []):
            if not isinstance(raw_ver, dict):
                continue
            vk = raw_ver.get("versionKey", {})
            if isinstance(vk, dict) and vk.get("version"):
                versions.append(
                    DepsDevVersionSummary(
                        system=str(vk.get("system", system)),
                        name=str(vk.get("name", name)),
                        version=str(vk["version"]),
                        publishedAt=raw_ver.get("publishedAt"),
                        isDefault=bool(raw_ver.get("isDefault", False)),
                    )
                )

        pkg_key = payload.get("packageKey", {})
        return DepsDevPackageInfo(
            system=str(pkg_key.get("system", system)),
            name=str(pkg_key.get("name", name)),
            versions=versions,
        )

    async def get_version(self, system: str, name: str, version: str) -> DepsDevVersionDetails:
        """Fetch version metadata, licenses, and advisory keys from deps.dev."""
        sys_q = quote(system.strip().lower(), safe="")
        name_q = quote(name.strip(), safe="")
        ver_q = quote(version.strip(), safe="")
        payload = await self._get_json(f"/v3/systems/{sys_q}/packages/{name_q}/versions/{ver_q}")
        if not isinstance(payload, dict):
            raise DepsDevClientError("Expected JSON object from deps.dev version endpoint.")

        vk = payload.get("versionKey", {})
        advisories: list[str] = []
        for adv in payload.get("advisoryKeys", []):
            if isinstance(adv, dict) and adv.get("id"):
                advisories.append(str(adv["id"]))

        return DepsDevVersionDetails(
            system=str(vk.get("system", system)),
            name=str(vk.get("name", name)),
            version=str(vk.get("version", version)),
            publishedAt=payload.get("publishedAt"),
            isDefault=bool(payload.get("isDefault", False)),
            licenses=[str(lic) for lic in payload.get("licenses", [])],
            advisory_ids=advisories,
        )

    async def get_dependencies(
        self,
        system: str,
        name: str,
        version: str,
    ) -> list[DepsDevDependencyNode]:
        """Fetch resolved dependency graph nodes from deps.dev."""
        sys_q = quote(system.strip().lower(), safe="")
        name_q = quote(name.strip(), safe="")
        ver_q = quote(version.strip(), safe="")
        payload = await self._get_json(
            f"/v3/systems/{sys_q}/packages/{name_q}/versions/{ver_q}:dependencies"
        )
        if not isinstance(payload, dict):
            raise DepsDevClientError("Expected JSON object from deps.dev dependencies endpoint.")

        raw_nodes = payload.get("nodes", [])
        if not isinstance(raw_nodes, list):
            raise DepsDevClientError("Invalid node list from deps.dev dependencies endpoint.")
        nodes: list[DepsDevDependencyNode] = []
        for raw_node in raw_nodes:
            if not isinstance(raw_node, dict):
                continue
            vk = raw_node.get("versionKey", {})
            if isinstance(vk, dict) and vk.get("name"):
                nodes.append(
                    DepsDevDependencyNode(
                        system=str(vk.get("system", system)),
                        name=str(vk["name"]),
                        version=str(vk.get("version", "")),
                        relation=str(raw_node.get("relation", "UNKNOWN")),
                        errors=raw_node.get("errors", []),
                    )
                )
        return nodes
