"""Foundation routing and orchestration for RE:EXIST shared agent.

Routes investigation requests to BEFORELIFE and/or AFTERLIFE foundations based
on investigation mode, enforces per-foundation budget splitting, merges evidence
and errors, and preserves partial results on failure or cancellation.

Design principles:
- Mode routing is explicit and exhaustive (no default fallthrough)
- Each foundation receives its own budget tracker (no double-counting)
- EXPLORE runs both foundations; COMPARE runs both + cross-links evidence
- Failures in one foundation do not block the other in multi-foundation modes
- Cancellation propagates but preserves partial results collected so far
- No cross-foundation internal imports (only published entry points)
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from contextlib import AbstractAsyncContextManager
from typing import TYPE_CHECKING

from reexist.agent.exceptions import OrchestrationError
from reexist.agent.synthesis import CrossEvidenceSynthesizer
from reexist.models import (
    ConfidenceLevel,
    ErrorSeverity,
    InvestigationError,
    InvestigationMode,
    InvestigationRequest,
    InvestigationResult,
    InvestigationStatus,
    PartialResultInfo,
    UnifiedVerdict,
    utc_now,
)

if TYPE_CHECKING:
    from reexist.afterlife import AfterlifePipeline
    from reexist.beforelife import BeforelifePipeline

# Type aliases for pipeline factory functions (async context managers)
BeforelifeFactory = Callable[
    [InvestigationRequest], AbstractAsyncContextManager["BeforelifePipeline"]
]
AfterlifeFactory = Callable[
    [InvestigationRequest], AbstractAsyncContextManager["AfterlifePipeline"]
]


class AgentOrchestrator:
    """Routes investigation requests to published foundation entry points.

    Responsibilities:
    - Mode-based routing to BEFORELIFE, AFTERLIFE, or both
    - Per-foundation budget enforcement (each foundation gets own tracker)
    - Evidence and error aggregation for EXPLORE/COMPARE modes
    - Partial result preservation on failure or cancellation
    - Execution metadata collection

    Not responsible for:
    - Creating pipeline instances (caller provides factory functions)
    - Reasoning stage execution (delegated to foundations)
    - LLM provider selection (delegated to foundations)
    - Cross-foundation internal access (enforced by import boundaries)
    """

    async def investigate(
        self,
        request: InvestigationRequest,
        *,
        beforelife_factory: BeforelifeFactory | None = None,
        afterlife_factory: AfterlifeFactory | None = None,
    ) -> InvestigationResult:
        """Execute investigation by routing to foundation(s) based on mode.

        Args:
            request: Validated investigation request with mode, objective, and budget.
            beforelife_factory: Async context manager factory for BEFORELIFE pipeline.
            afterlife_factory: Async context manager factory for AFTERLIFE pipeline.

        Returns:
            Unified investigation result with mode-specific foundation outputs.

        Raises:
            OrchestrationError: Mode is unsupported, required foundation unavailable,
                or routing logic failed.
        """
        mode = request.mode

        if mode == InvestigationMode.BEFORELIFE:
            return await self._route_beforelife(request, beforelife_factory)
        if mode == InvestigationMode.AFTERLIFE:
            return await self._route_afterlife(request, afterlife_factory)
        if mode == InvestigationMode.EXPLORE:
            return await self._route_explore(request, beforelife_factory, afterlife_factory)
        if mode == InvestigationMode.COMPARE:
            return await self._route_compare(request, beforelife_factory, afterlife_factory)

        raise OrchestrationError(
            f"Unsupported investigation mode: {mode!r}. "
            "Supported modes: BEFORELIFE, AFTERLIFE, EXPLORE, COMPARE.",
            code="UNSUPPORTED_INVESTIGATION_MODE",
        )

    async def _route_beforelife(
        self,
        request: InvestigationRequest,
        factory: BeforelifeFactory | None,
    ) -> InvestigationResult:
        """Route single-foundation BEFORELIFE investigation."""
        if factory is None:
            raise OrchestrationError(
                "BEFORELIFE foundation not available.",
                code="BEFORELIFE_UNAVAILABLE",
            )

        try:
            async with factory(request) as pipeline:
                return await pipeline.investigate(request)
        except asyncio.CancelledError as exc:
            if isinstance(partial := getattr(exc, "result", None), InvestigationResult):
                return partial
            return self._partial_result_from_cancellation(request, foundation="BEFORELIFE")
        except Exception as exc:
            return self._failed_result_from_exception(request, exc, foundation="BEFORELIFE")

    async def _route_afterlife(
        self,
        request: InvestigationRequest,
        factory: AfterlifeFactory | None,
    ) -> InvestigationResult:
        """Route single-foundation AFTERLIFE investigation."""
        if factory is None:
            raise OrchestrationError(
                "AFTERLIFE foundation not available.",
                code="AFTERLIFE_UNAVAILABLE",
            )

        try:
            async with factory(request) as pipeline:
                return await pipeline.investigate(request)
        except asyncio.CancelledError as exc:
            if isinstance(partial := getattr(exc, "result", None), InvestigationResult):
                return partial
            return self._partial_result_from_cancellation(request, foundation="AFTERLIFE")
        except Exception as exc:
            return self._failed_result_from_exception(request, exc, foundation="AFTERLIFE")

    async def _route_explore(
        self,
        request: InvestigationRequest,
        beforelife_factory: BeforelifeFactory | None,
        afterlife_factory: AfterlifeFactory | None,
    ) -> InvestigationResult:
        """Run both foundations in parallel, merge results, preserve partial on failure."""
        if beforelife_factory is None or afterlife_factory is None:
            raise OrchestrationError(
                "EXPLORE mode requires both BEFORELIFE and AFTERLIFE foundations.",
                code="EXPLORE_MISSING_FOUNDATION",
            )

        return await self._run_foundations(request, beforelife_factory, afterlife_factory)

    async def _route_compare(
        self,
        request: InvestigationRequest,
        beforelife_factory: BeforelifeFactory | None,
        afterlife_factory: AfterlifeFactory | None,
    ) -> InvestigationResult:
        """Run both foundations, merge evidence with cross-links, and synthesize verdict."""
        if beforelife_factory is None or afterlife_factory is None:
            raise OrchestrationError(
                "COMPARE mode requires both BEFORELIFE and AFTERLIFE foundations.",
                code="COMPARE_MISSING_FOUNDATION",
            )

        return await self._run_foundations(request, beforelife_factory, afterlife_factory)

    async def _run_foundations(
        self,
        request: InvestigationRequest,
        beforelife_factory: BeforelifeFactory,
        afterlife_factory: AfterlifeFactory,
    ) -> InvestigationResult:
        """Run independently managed foundation contexts, preserving either result."""
        if request.budget.max_requests < 2 or request.budget.max_tokens < 2000:
            # The shared budget contract requires at least one request and 1000
            # tokens per runnable foundation.
            beforelife = await self._route_beforelife(
                request.model_copy(update={"mode": InvestigationMode.BEFORELIFE}),
                beforelife_factory,
            )
            afterlife = InvestigationResult(
                request_id=request.request_id,
                mode=InvestigationMode.AFTERLIFE,
                status=InvestigationStatus.PARTIAL,
                summary="AFTERLIFE did not start because the budget could not be split.",
                partial_info=PartialResultInfo(
                    is_partial=True, budget_exhausted=True, incomplete_stages=["afterlife"]
                ),
            )
            return self._merge_results(request, beforelife, afterlife)

        bl_task = asyncio.create_task(
            self._route_beforelife(
                self._split_budget(request, InvestigationMode.BEFORELIFE), beforelife_factory
            )
        )
        al_task = asyncio.create_task(
            self._route_afterlife(
                self._split_budget(request, InvestigationMode.AFTERLIFE), afterlife_factory
            )
        )
        cancelled = False
        try:
            beforelife, afterlife = await asyncio.gather(bl_task, al_task)
        except asyncio.CancelledError:
            cancelled = True
            beforelife = (
                bl_task.result()
                if bl_task.done() and not bl_task.cancelled()
                else self._partial_result_from_cancellation(request, "BEFORELIFE")
            )
            afterlife = (
                al_task.result()
                if al_task.done() and not al_task.cancelled()
                else self._partial_result_from_cancellation(request, "AFTERLIFE")
            )
        return self._merge_results(request, beforelife, afterlife, cancelled=cancelled)

    def _split_budget(
        self,
        request: InvestigationRequest,
        mode: InvestigationMode,
    ) -> InvestigationRequest:
        """Create a copy of request with budget scaled by ratio for one foundation."""
        scaled_budget = request.budget.model_copy(deep=True)
        scaled_budget.max_duration_seconds = max(1, scaled_budget.max_duration_seconds // 2)
        scaled_budget.max_requests //= 2
        scaled_budget.max_tokens //= 2
        return request.model_copy(update={"budget": scaled_budget, "mode": mode})

    def _merge_results(
        self,
        request: InvestigationRequest,
        bl_result: InvestigationResult,
        al_result: InvestigationResult,
        *,
        cancelled: bool = False,
    ) -> InvestigationResult:
        """Aggregate source evidence and retain explicit incomplete foundations."""
        results = {"BEFORELIFE": bl_result, "AFTERLIFE": al_result}
        completed = [
            name for name, r in results.items() if r.status is InvestigationStatus.COMPLETED
        ]
        incomplete = [name for name in results if name not in completed]
        errors = [error for result in results.values() for error in result.errors]
        if cancelled and not any(error.code == "INVESTIGATION_CANCELLED" for error in errors):
            errors.extend(self._partial_result_from_cancellation(request, "orchestrator").errors)
        if cancelled:
            status = InvestigationStatus.CANCELLED
        elif len(completed) == 2:
            status = InvestigationStatus.COMPLETED
        elif all(r.status is InvestigationStatus.FAILED for r in results.values()):
            status = InvestigationStatus.FAILED
        else:
            status = InvestigationStatus.PARTIAL

        confidence_order = {
            ConfidenceLevel.HIGH: 3,
            ConfidenceLevel.MODERATE: 2,
            ConfidenceLevel.LOW: 1,
            ConfidenceLevel.INSUFFICIENT: 0,
        }
        merged_started_at = min(bl_result.started_at, al_result.started_at)
        evidence = {item.evidence_id: item for r in results.values() for item in r.evidence}
        verdict = bl_result.verdict or al_result.verdict
        if verdict is None and status is InvestigationStatus.COMPLETED:
            verdict = UnifiedVerdict.INVESTIGATE

        return InvestigationResult(
            request_id=request.request_id,
            mode=request.mode,
            status=status,
            summary=(
                f"BEFORELIFE: {bl_result.summary[:1900]}\n\nAFTERLIFE: {al_result.summary[:1900]}"
            ),
            verdict=verdict,
            verdict_rationale=(
                f"BEFORELIFE: {(bl_result.verdict_rationale or 'N/A')[:950]}\n"
                f"AFTERLIFE: {(al_result.verdict_rationale or 'N/A')[:950]}"
            ),
            confidence=min(
                bl_result.confidence, al_result.confidence, key=confidence_order.__getitem__
            ),
            evidence=list(evidence.values()),
            errors=errors,
            unknowns=[*bl_result.unknowns, *al_result.unknowns],
            risks=[*bl_result.risks, *al_result.risks],
            alternatives=[*bl_result.alternatives, *al_result.alternatives],
            beforelife_assessment=bl_result.beforelife_assessment,
            partial_info=PartialResultInfo(
                is_partial=bool(incomplete) or cancelled,
                completed_stages=completed,
                incomplete_stages=incomplete,
                reason=f"Incomplete foundations: {', '.join(incomplete)}" if incomplete else None,
                budget_exhausted=any(r.partial_info.budget_exhausted for r in results.values()),
            ),
            comparison_synthesis=(
                CrossEvidenceSynthesizer().synthesize(bl_result, al_result)
                if request.mode is InvestigationMode.COMPARE
                else None
            ),
            started_at=merged_started_at,
            completed_at=max(utc_now(), merged_started_at),
        )

    def _partial_result_from_cancellation(
        self,
        request: InvestigationRequest,
        foundation: str,
    ) -> InvestigationResult:
        """Create partial result from cancellation."""
        return InvestigationResult(
            request_id=request.request_id,
            mode=request.mode,
            status=InvestigationStatus.CANCELLED,
            summary=f"{foundation} investigation was cancelled before completion.",
            confidence=ConfidenceLevel.INSUFFICIENT,
            partial_info=PartialResultInfo(
                is_partial=True,
                reason=f"Cancelled during {foundation} execution.",
            ),
            errors=[
                InvestigationError(
                    code="INVESTIGATION_CANCELLED",
                    message=f"{foundation} investigation cancelled.",
                    component=foundation.lower(),
                    severity=ErrorSeverity.FATAL,
                )
            ],
        )

    def _failed_result_from_exception(
        self,
        request: InvestigationRequest,
        exc: Exception,
        foundation: str,
    ) -> InvestigationResult:
        """Create failed result from unhandled exception."""
        return InvestigationResult(
            request_id=request.request_id,
            mode=request.mode,
            status=InvestigationStatus.FAILED,
            summary=f"{foundation} investigation failed.",
            confidence=ConfidenceLevel.INSUFFICIENT,
            errors=[self._exception_to_error(exc, foundation)],
        )

    def _exception_to_error(
        self,
        exc: BaseException,
        component: str,
    ) -> InvestigationError:
        """Convert exception to structured InvestigationError."""
        return InvestigationError(
            code=exc.__class__.__name__.upper(),
            message=f"{component} failed with {type(exc).__name__}.",
            component=component.lower(),
            severity=(
                ErrorSeverity.FATAL
                if isinstance(exc, asyncio.CancelledError)
                else ErrorSeverity.RECOVERABLE
            ),
        )


__all__ = ["AgentOrchestrator"]
