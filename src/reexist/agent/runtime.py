"""Shared agent runtime executing bounded, budget-accounted model tasks.

The runtime is provider-agnostic: it executes typed model tasks through an
injectable ``ModelExecutor`` protocol. The deterministic ``MockModelExecutor``
keeps unit and integration suites fully offline. Request accounting reuses the
shared ``RequestBudgetTracker`` (component ``llm.<provider>``); token accounting
is a runtime-owned budget dimension with no pre-existing shared implementation.
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from enum import StrEnum
from time import monotonic
from typing import TYPE_CHECKING, Protocol, runtime_checkable

from pydantic import AwareDatetime, Field

from reexist.agent.config import ModelProviderKind
from reexist.agent.exceptions import (
    AgentProviderError,
    AgentRuntimeError,
    ModelBudgetExhaustedError,
    ModelExecutionError,
)
from reexist.agent.providers import ModelProvider
from reexist.models import InvestigationBudget, ReexistBaseModel, utc_now
from reexist.tools.budget import RequestBudgetExhaustedError, RequestBudgetTracker

if TYPE_CHECKING:
    from reexist.tools.http import SharedHttpTransport

ExecutionClock = Callable[[], float]
SleepFn = Callable[[float], Awaitable[None]]

MAX_RETRY_DELAY_SECONDS = 5.0
BASE_RETRY_DELAY_SECONDS = 0.5


class ModelExecutionOutcome(StrEnum):
    """Outcome categories recorded for every model task execution."""

    SUCCEEDED = "succeeded"
    FAILED = "failed"
    TIMEOUT = "timeout"
    CANCELLED = "cancelled"
    BUDGET_EXHAUSTED = "budget_exhausted"


@dataclass(frozen=True)
class ModelExecutionResult:
    """Raw executor response carrying executor-reported token accounting."""

    text: str
    tokens_in: int = 0
    tokens_out: int = 0


@runtime_checkable
class ModelExecutor(Protocol):
    """Contract for executing one model invocation for a named task."""

    async def execute(self, prompt: str, *, task: str) -> ModelExecutionResult:
        """Execute the prompt and return the raw model response."""


class ModelExecutionRecord(ReexistBaseModel):
    """Credential- and prompt-free record of one model task execution.

    ``attempts == 0`` marks a task blocked before any executor invocation
    (request- or token-budget exhaustion); successful and failed executions
    always report at least one attempt.
    """

    task: str = Field(min_length=1, max_length=200)
    provider: str = Field(min_length=1, max_length=64)
    model: str = Field(min_length=1, max_length=200)
    outcome: ModelExecutionOutcome
    attempts: int = Field(ge=0)
    tokens_in: int = Field(default=0, ge=0)
    tokens_out: int = Field(default=0, ge=0)
    duration_seconds: float = Field(default=0.0, ge=0.0)
    error_code: str | None = Field(default=None, max_length=100)
    recorded_at: AwareDatetime = Field(default_factory=utc_now)


class ModelTaskResult(ReexistBaseModel):
    """Typed result returned by the runtime for one model task."""

    task: str = Field(min_length=1, max_length=200)
    provider: str = Field(min_length=1, max_length=64)
    model: str = Field(min_length=1, max_length=200)
    text: str
    outcome: ModelExecutionOutcome
    attempts: int = Field(ge=1)
    tokens_in: int = Field(default=0, ge=0)
    tokens_out: int = Field(default=0, ge=0)
    duration_seconds: float = Field(default=0.0, ge=0.0)


class MockModelExecutor:
    """Deterministic offline executor for tests and offline workflows.

    Failure scripting is explicit: ``retryable_failures`` produces transient
    ``ModelExecutionError(retryable=True)`` responses, ``permanent_failure``
    produces a non-retryable error, ``timeout_delay`` delays beyond caller
    timeouts, and ``raise_cancelled`` reproduces cooperative cancellation.
    """

    def __init__(
        self,
        *,
        response_text: str = "deterministic-model-output",
        tokens_in: int = 0,
        tokens_out: int = 0,
        retryable_failures: int = 0,
        permanent_failure: bool = False,
        timeout_delay: float = 0.0,
        raise_cancelled: bool = False,
    ) -> None:
        if retryable_failures < 0:
            raise ValueError("retryable_failures must be >= 0.")
        self._response_text = response_text
        self._tokens_in = tokens_in
        self._tokens_out = tokens_out
        self._retryable_failures = retryable_failures
        self._permanent_failure = permanent_failure
        self._timeout_delay = timeout_delay
        self._raise_cancelled = raise_cancelled
        self.prompts: list[str] = []
        self.tasks: list[str] = []
        self.calls = 0

    async def execute(self, prompt: str, *, task: str) -> ModelExecutionResult:
        """Return the scripted deterministic response for the invocation."""
        self.prompts.append(prompt)
        self.tasks.append(task)
        self.calls += 1

        if self._raise_cancelled:
            raise asyncio.CancelledError
        if self._timeout_delay > 0.0:
            await asyncio.sleep(self._timeout_delay)
        if self.calls <= self._retryable_failures:
            raise ModelExecutionError(
                "Mock executor transient failure.",
                retryable=True,
                code="MOCK_TRANSIENT_FAILURE",
            )
        if self._permanent_failure:
            raise ModelExecutionError(
                "Mock executor permanent failure.",
                retryable=False,
                code="MOCK_PERMANENT_FAILURE",
            )
        return ModelExecutionResult(
            text=self._response_text,
            tokens_in=self._tokens_in,
            tokens_out=self._tokens_out,
        )


class AgentRuntime:
    """Shared execution foundation for bounded model tasks.

    Failure semantics:
    - Retryable executor errors and task timeouts are retried at most
      ``max_retries`` times with bounded, monotonically capped backoff.
    - Non-retryable executor errors fail immediately.
    - Cancellation propagates untouched after the attempt is recorded.
    - Request-budget and token-budget exhaustion fail immediately without
      invoking the executor.
    - The shared HTTP transport charges production requests. For injected
      offline executors the runtime accounts for each invocation directly.
    """

    def __init__(
        self,
        provider: ModelProvider,
        executor: ModelExecutor | None = None,
        *,
        request_tracker: RequestBudgetTracker | None = None,
        http_transport: SharedHttpTransport | None = None,
        max_tokens: int | None = None,
        timeout_seconds: float | None = None,
        max_retries: int | None = None,
        clock: ExecutionClock | None = None,
        sleep: SleepFn | None = None,
    ) -> None:
        if max_tokens is not None and max_tokens < 0:
            raise ValueError("max_tokens must be >= 0 when provided.")
        from reexist.agent.model_executor import PydanticAIModelExecutor

        if http_transport is not None:
            if executor is not None or provider.kind is ModelProviderKind.TEST:
                raise ValueError("An injected HTTP transport requires the default live executor.")
            if http_transport.budget_tracker is None:
                raise ValueError("A model transport must have a request tracker.")
            if request_tracker is not None and http_transport.budget_tracker is not request_tracker:
                raise ValueError("Model transport and runtime must use the same request tracker.")
            request_tracker = http_transport.budget_tracker

        if executor is None:
            if provider.kind is ModelProviderKind.TEST:
                executor = MockModelExecutor()
            else:
                defaults = InvestigationBudget()
                if request_tracker is None:
                    request_tracker = RequestBudgetTracker.from_investigation_budget(defaults)
                executor = PydanticAIModelExecutor(
                    provider, request_tracker=request_tracker, http_transport=http_transport
                )
                if max_tokens is None:
                    max_tokens = defaults.max_tokens

        self._run_lock: asyncio.Lock | None = None
        if isinstance(executor, PydanticAIModelExecutor):
            if executor.provider is not provider:
                raise ValueError("Model executor and runtime must use the same provider.")
            if request_tracker is not None and executor.request_tracker is not request_tracker:
                raise ValueError("Model executor and runtime must use the same request tracker.")
            request_tracker = executor.request_tracker
            if max_tokens is None:
                max_tokens = InvestigationBudget().max_tokens
            self._run_lock = asyncio.Lock()
        self._provider = provider
        self._executor = executor
        self._request_tracker = request_tracker
        self._max_tokens = max_tokens
        self._timeout_seconds = (
            provider.timeout_seconds if timeout_seconds is None else timeout_seconds
        )
        self._max_retries = provider.max_retries if max_retries is None else max_retries
        self._clock = clock if clock is not None else monotonic
        self._sleep = sleep if sleep is not None else asyncio.sleep
        self._tokens_used = 0
        self.execution_log: list[ModelExecutionRecord] = []

    @property
    def provider(self) -> ModelProvider:
        """Provider descriptor backing this runtime."""
        return self._provider

    @property
    def tokens_used(self) -> int:
        """Total model tokens accounted across completed tasks."""
        return self._tokens_used

    @property
    def attempts_accounted(self) -> int:
        """Total executor attempts accounted by this runtime."""
        return sum(record.attempts for record in self.execution_log)

    def redacted_summary(self) -> dict[str, object]:
        """Credential-free runtime diagnostics."""
        return {
            "provider": self._provider.redacted_summary(),
            "timeout_seconds": self._timeout_seconds,
            "max_retries": self._max_retries,
            "max_tokens": self._max_tokens,
            "tokens_used": self._tokens_used,
            "tasks_executed": len(self.execution_log),
            "attempts_accounted": self.attempts_accounted,
        }

    async def run_task(self, task: str, prompt: str) -> ModelTaskResult:
        """Execute one model task under budget, retry, timeout, and cancel rules."""
        if self._run_lock is not None:
            async with self._run_lock:
                return await self._run_task(task, prompt)
        return await self._run_task(task, prompt)

    async def _run_task(self, task: str, prompt: str) -> ModelTaskResult:
        from reexist.agent.model_executor import PydanticAIModelExecutor

        component = f"llm.{self._provider.kind.value}"
        attempts = 0
        outcome = ModelExecutionOutcome.FAILED
        tokens_in = tokens_out = 0
        started = self._clock()
        production = isinstance(self._executor, PydanticAIModelExecutor)

        def _record(
            record_outcome: ModelExecutionOutcome,
            record_code: str | None,
            tokens_in: int,
            tokens_out: int,
        ) -> None:
            self.execution_log.append(
                ModelExecutionRecord(
                    task=task,
                    provider=self._provider.kind.value,
                    model=self._provider.model_name,
                    outcome=record_outcome,
                    attempts=attempts,
                    tokens_in=tokens_in,
                    tokens_out=tokens_out,
                    duration_seconds=max(0.0, self._clock() - started),
                    error_code=record_code,
                    recorded_at=utc_now(),
                )
            )

        try:
            if self._request_tracker is not None and self._request_tracker.is_exhausted:
                raise ModelBudgetExhaustedError(
                    "Model request budget exhausted before task "
                    f"'{task}' could start ({component})."
                )
            if self._max_tokens is not None and self._tokens_used >= self._max_tokens:
                raise ModelBudgetExhaustedError(
                    f"Model token budget exhausted before task '{task}' could start "
                    f"({self._tokens_used}/{self._max_tokens})."
                )

            while True:
                attempts += 1
                if self._request_tracker is not None and not production:
                    try:
                        await self._request_tracker.consume(component=component)
                    except RequestBudgetExhaustedError as exc:
                        raise ModelBudgetExhaustedError(
                            f"Model request budget exhausted during task '{task}' ({component})."
                        ) from exc

                try:
                    async with asyncio.timeout(self._timeout_seconds):
                        if isinstance(self._executor, PydanticAIModelExecutor):
                            assert self._max_tokens is not None
                            execution = await self._executor.execute_bounded(
                                prompt,
                                task=task,
                                max_output_tokens=min(2048, self._max_tokens - self._tokens_used),
                            )
                        else:
                            execution = await self._executor.execute(prompt, task=task)
                except TimeoutError as exc:
                    if attempts <= self._max_retries:
                        await self._sleep(self._retry_delay(attempts))
                        continue
                    raise AgentRuntimeError(
                        f"Model task '{task}' timed out after {attempts} attempt(s) "
                        f"on provider '{self._provider.kind.value}'.",
                        code="MODEL_TIMEOUT",
                        retryable=True,
                    ) from exc
                except ModelExecutionError as exc:
                    delay = max(self._retry_delay(attempts), exc.retry_after_seconds or 0)
                    if (
                        exc.retryable
                        and attempts <= self._max_retries
                        and delay <= MAX_RETRY_DELAY_SECONDS
                    ):
                        await self._sleep(delay)
                        continue
                    raise AgentRuntimeError(
                        f"Model task '{task}' failed on provider "
                        f"'{self._provider.kind.value}' after {attempts} attempt(s): "
                        f"{exc}",
                        code=exc.code,
                        retryable=exc.retryable,
                    ) from exc

                tokens_in, tokens_out = execution.tokens_in, execution.tokens_out
                self._tokens_used += tokens_in + tokens_out
                if (
                    production
                    and self._max_tokens is not None
                    and self._tokens_used > self._max_tokens
                ):
                    raise ModelBudgetExhaustedError(
                        "Reported model usage exceeded the token budget."
                    )
                outcome = ModelExecutionOutcome.SUCCEEDED
                _record(outcome, None, execution.tokens_in, execution.tokens_out)
                return ModelTaskResult(
                    task=task,
                    provider=self._provider.kind.value,
                    model=self._provider.model_name,
                    text=execution.text,
                    outcome=outcome,
                    attempts=attempts,
                    tokens_in=execution.tokens_in,
                    tokens_out=execution.tokens_out,
                    duration_seconds=max(0.0, self._clock() - started),
                )
        except asyncio.CancelledError:
            _record(ModelExecutionOutcome.CANCELLED, "TASK_CANCELLED", 0, 0)
            raise
        except ModelBudgetExhaustedError as exc:
            _record(ModelExecutionOutcome.BUDGET_EXHAUSTED, exc.code, tokens_in, tokens_out)
            raise
        except AgentProviderError as exc:
            _record(ModelExecutionOutcome.FAILED, exc.code, 0, 0)
            raise
        except AgentRuntimeError as exc:
            record_outcome = (
                ModelExecutionOutcome.TIMEOUT
                if exc.code == "MODEL_TIMEOUT"
                else ModelExecutionOutcome.FAILED
            )
            _record(record_outcome, exc.code, 0, 0)
            raise

    @staticmethod
    def _retry_delay(attempt: int) -> float:
        """Bounded exponential backoff delay for retry attempts."""
        return float(min(MAX_RETRY_DELAY_SECONDS, BASE_RETRY_DELAY_SECONDS * (2 ** (attempt - 1))))
