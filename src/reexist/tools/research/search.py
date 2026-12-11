"""Bounded, replaceable web search provider backed by DDGS."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from typing import Any

from pydantic import AnyHttpUrl, TypeAdapter, ValidationError

from reexist.models import ErrorSeverity, InvestigationError, PartialResultInfo
from reexist.tools.budget import RequestBudgetExhaustedError, RequestBudgetTracker
from reexist.tools.research.contracts import (
    ProviderAvailability,
    ProviderAvailabilityStatus,
    ResearchDiagnostic,
    SearchHit,
    SearchRequest,
    SearchResult,
)

_URL_ADAPTER = TypeAdapter(AnyHttpUrl)
SearchRunnerFn = Callable[[SearchRequest], list[dict[str, Any]]]


def _default_ddgs_search(request: SearchRequest) -> list[dict[str, Any]]:
    from ddgs import DDGS

    with DDGS(timeout=int(max(1.0, request.timeout_seconds))) as client:
        results = client.text(
            request.query,
            region=request.region,
            max_results=request.max_results,
        )
    return list(results) if results else []


class DDGSWebSearchProvider:
    """Bounded DDGS search provider with logical request-budget accounting.

    Note: `ddgs` performs opaque internal HTTP requests, so exact per-HTTP-hop
    accounting is not possible. Each search invocation consumes 1 logical query
    unit from `RequestBudgetTracker` and marks `exact_http_accounting=False`.
    """

    def __init__(
        self,
        *,
        budget_tracker: RequestBudgetTracker | None = None,
        search_fn: SearchRunnerFn | None = None,
        enabled: bool = True,
    ) -> None:
        self._budget_tracker = budget_tracker
        self._search_fn = search_fn or _default_ddgs_search
        self._enabled = enabled

    @property
    def provider_name(self) -> str:
        """Return unique identifier for this search provider."""
        return "ddgs"

    def availability(self) -> ProviderAvailability:
        """Report readiness and exact-accounting limitation."""
        if not self._enabled:
            return ProviderAvailability(
                provider_name=self.provider_name,
                status=ProviderAvailabilityStatus.DISABLED,
                reason="DDGS search provider disabled by configuration.",
                requires_credentials=False,
                supports_exact_http_accounting=False,
            )
        return ProviderAvailability(
            provider_name=self.provider_name,
            status=ProviderAvailabilityStatus.AVAILABLE,
            reason=(
                "DDGS performs opaque internal HTTP calls; 1 logical query unit is "
                "consumed per search rather than exact HTTP attempt counts."
            ),
            requires_credentials=False,
            supports_exact_http_accounting=False,
        )

    async def search(self, request: SearchRequest) -> SearchResult:
        """Execute a bounded search returning hits, diagnostics, and errors."""
        avail = self.availability()
        if not self._enabled:
            return SearchResult(
                query=request.query,
                provider_name=self.provider_name,
                availability=avail,
                exact_http_accounting=False,
            )

        diagnostics = [
            ResearchDiagnostic(
                provider_name=self.provider_name,
                stage="search",
                message=(
                    "DDGS performs opaque internal HTTP requests; budget accounts "
                    "for 1 logical search query."
                ),
            )
        ]

        if self._budget_tracker is not None:
            try:
                await self._budget_tracker.consume(
                    component=f"research.search.{self.provider_name}"
                )
            except RequestBudgetExhaustedError as exc:
                return SearchResult(
                    query=request.query,
                    provider_name=self.provider_name,
                    availability=avail,
                    diagnostics=diagnostics,
                    errors=[
                        InvestigationError(
                            code=exc.code,
                            message=str(exc),
                            component=f"research.search.{self.provider_name}",
                            severity=ErrorSeverity.RECOVERABLE,
                            retryable=False,
                        )
                    ],
                    partial_info=PartialResultInfo(
                        is_partial=True,
                        incomplete_stages=["web_search"],
                        reason=str(exc),
                        budget_exhausted=True,
                    ),
                    exact_http_accounting=False,
                )

        try:
            async with asyncio.timeout(request.timeout_seconds):
                raw_items = await asyncio.to_thread(self._search_fn, request)
        except TimeoutError:
            return SearchResult(
                query=request.query,
                provider_name=self.provider_name,
                availability=ProviderAvailability(
                    provider_name=self.provider_name,
                    status=ProviderAvailabilityStatus.DEGRADED,
                    reason="Search request timed out.",
                    supports_exact_http_accounting=False,
                ),
                diagnostics=diagnostics,
                errors=[
                    InvestigationError(
                        code="WEB_SEARCH_TIMEOUT",
                        message=f"DDGS search timed out after {request.timeout_seconds}s.",
                        component=f"research.search.{self.provider_name}",
                        severity=ErrorSeverity.RECOVERABLE,
                        retryable=True,
                    )
                ],
                partial_info=PartialResultInfo(
                    is_partial=True,
                    incomplete_stages=["web_search"],
                    reason="Search timeout",
                ),
                exact_http_accounting=False,
            )
        except Exception as exc:
            return SearchResult(
                query=request.query,
                provider_name=self.provider_name,
                availability=ProviderAvailability(
                    provider_name=self.provider_name,
                    status=ProviderAvailabilityStatus.DEGRADED,
                    reason=f"Search failed: {type(exc).__name__}",
                    supports_exact_http_accounting=False,
                ),
                diagnostics=diagnostics,
                errors=[
                    InvestigationError(
                        code="WEB_SEARCH_FAILED",
                        message=f"DDGS search error: {type(exc).__name__}",
                        component=f"research.search.{self.provider_name}",
                        severity=ErrorSeverity.RECOVERABLE,
                        retryable=True,
                    )
                ],
                partial_info=PartialResultInfo(
                    is_partial=True,
                    incomplete_stages=["web_search"],
                    reason=f"Provider error: {type(exc).__name__}",
                ),
                exact_http_accounting=False,
            )

        hits: list[SearchHit] = []
        for idx, item in enumerate(raw_items[: request.max_results], start=1):
            raw_url = str(item.get("href") or item.get("url") or "").strip()
            raw_title = str(item.get("title") or "").strip()
            raw_body = str(item.get("body") or item.get("snippet") or "").strip()
            if not raw_url or not raw_title:
                diagnostics.append(
                    ResearchDiagnostic(
                        provider_name=self.provider_name,
                        stage="normalize",
                        message=f"Skipped search item #{idx} missing title or URL.",
                    )
                )
                continue
            try:
                validated_url = _URL_ADAPTER.validate_python(raw_url)
                hits.append(
                    SearchHit(
                        title=raw_title[:500],
                        url=validated_url,
                        snippet=raw_body[:2000],
                        rank=len(hits) + 1,
                        source_provider=self.provider_name,
                    )
                )
            except ValidationError:
                diagnostics.append(
                    ResearchDiagnostic(
                        provider_name=self.provider_name,
                        stage="normalize",
                        message=f"Skipped search item #{idx} with invalid URL.",
                    )
                )

        return SearchResult(
            query=request.query,
            provider_name=self.provider_name,
            hits=hits,
            availability=avail,
            diagnostics=diagnostics,
            exact_http_accounting=False,
        )
