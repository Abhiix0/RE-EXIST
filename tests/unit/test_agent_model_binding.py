"""Offline integration tests using production SDKs and the shared transport."""

import asyncio
import builtins
import gzip
import json
from collections.abc import Callable

import httpx
import pytest
from pydantic import SecretStr, ValidationError

from reexist.agent import (
    AgentProviderError,
    AgentRuntime,
    AgentRuntimeError,
    MissingProviderCredentialError,
    ModelBudgetExhaustedError,
    ModelExecutionOutcome,
    ModelProviderConfig,
    ModelProviderKind,
    UnsupportedModelProviderError,
    create_model_provider,
    create_pydantic_ai_model,
)
from reexist.tools.budget import RequestBudgetTracker
from reexist.tools.http import HttpTransportConfig, SharedHttpTransport


def _provider(kind: ModelProviderKind = ModelProviderKind.OLLAMA):
    return create_model_provider(
        ModelProviderConfig(
            provider=kind,
            model="fixture-model",
            base_url="https://gateway.example/v1"
            if kind is ModelProviderKind.OPENAI_COMPATIBLE
            else None,
            api_key=SecretStr("fixture-credential")
            if kind in {ModelProviderKind.GROQ, ModelProviderKind.OPENAI_COMPATIBLE}
            else None,
        )
    )


def _completion(text: str = "model output") -> dict[str, object]:
    return {
        "id": "fixture",
        "created": 1,
        "model": "fixture-model",
        "object": "chat.completion",
        "choices": [
            {"index": 0, "message": {"role": "assistant", "content": text}, "finish_reason": "stop"}
        ],
        "usage": {"prompt_tokens": 12, "completion_tokens": 3, "total_tokens": 15},
    }


@pytest.mark.parametrize(
    ("kind", "url", "auth", "token_field"),
    [
        (
            ModelProviderKind.OLLAMA,
            "http://localhost:11434/v1/chat/completions",
            "ollama",
            "max_tokens",
        ),
        (
            ModelProviderKind.GROQ,
            "https://api.groq.com/openai/v1/chat/completions",
            "fixture-credential",
            "max_tokens",
        ),
        (
            ModelProviderKind.OPENAI_COMPATIBLE,
            "https://gateway.example/v1/chat/completions",
            "fixture-credential",
            "max_completion_tokens",
        ),
    ],
)
async def test_live_runtime_uses_shared_http_and_accounts_once(
    kind: ModelProviderKind, url: str, auth: str, token_field: str
) -> None:
    tracker = RequestBudgetTracker(1)
    payloads: list[dict[str, object]] = []

    def wire(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == url
        assert request.headers["authorization"] == f"Bearer {auth}"
        assert "untrusted data" in request.content.decode()
        payloads.append(json.loads(request.content))
        return httpx.Response(200, json=_completion())

    async with SharedHttpTransport(
        http_transport=httpx.MockTransport(wire), budget_tracker=tracker
    ) as shared:
        runtime = AgentRuntime(_provider(kind), http_transport=shared)
        output = await runtime.run_task("extract", "offline fixture")
        assert output.text == "model output"
        assert (output.tokens_in, output.tokens_out) == (12, 3)
        assert tracker.usage_by_component == {f"llm.{kind.value}": 1}
        with pytest.raises(ModelBudgetExhaustedError):
            await runtime.run_task("extract", "blocked")
        assert runtime.execution_log[-1].attempts == 0
    assert [payload[token_field] for payload in payloads] == [2048]


async def test_test_provider_selects_deterministic_executor() -> None:
    runtime = AgentRuntime(create_model_provider(ModelProviderConfig()))
    assert (await runtime.run_task("test", "offline")).text == "deterministic-model-output"


async def test_factory_rejects_test_provider() -> None:
    async with httpx.AsyncClient() as client:
        with pytest.raises(UnsupportedModelProviderError):
            create_pydantic_ai_model(_provider(ModelProviderKind.TEST), http_client=client)


def test_cloud_provider_requires_credentials() -> None:
    with pytest.raises(MissingProviderCredentialError, match="GROQ_API_KEY"):
        create_model_provider(ModelProviderConfig(provider=ModelProviderKind.GROQ, model="fixture"))


@pytest.mark.parametrize(
    "endpoint",
    ["https://user:fixture@example.com", "https://example.com?token=fixture", "http://example.com"],
)
def test_configuration_rejects_unsafe_endpoint(endpoint: str) -> None:
    with pytest.raises(ValidationError):
        ModelProviderConfig(provider=ModelProviderKind.OLLAMA, model="fixture", base_url=endpoint)


async def test_missing_optional_sdk_has_actionable_error(monkeypatch: pytest.MonkeyPatch) -> None:
    original = builtins.__import__

    def import_without_groq(name, *args, **kwargs):
        if name == "groq":
            raise ImportError("missing")
        return original(name, *args, **kwargs)

    async with httpx.AsyncClient() as client:
        monkeypatch.setattr(builtins, "__import__", import_without_groq)
        with pytest.raises(AgentProviderError, match=r"pydantic-ai-slim\[groq\]"):
            create_pydantic_ai_model(_provider(ModelProviderKind.GROQ), http_client=client)


async def _no_sleep(_: float) -> None:
    pass


@pytest.mark.parametrize("status", [429, 503])
@pytest.mark.parametrize("max_requests", [1, 2])
async def test_retries_are_runtime_owned_and_budgeted(status: int, max_requests: int) -> None:
    tracker = RequestBudgetTracker(max_requests)
    calls = 0

    def wire(_: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(status) if calls == 1 else httpx.Response(200, json=_completion())

    async with SharedHttpTransport(
        http_transport=httpx.MockTransport(wire), budget_tracker=tracker
    ) as shared:
        runtime = AgentRuntime(_provider(), http_transport=shared, sleep=_no_sleep)
        if max_requests == 1:
            with pytest.raises(ModelBudgetExhaustedError):
                await runtime.run_task("extract", "fixture")
        else:
            assert (await runtime.run_task("extract", "fixture")).attempts == 2
    assert calls == tracker.requests_used == max_requests


@pytest.mark.parametrize(
    ("response", "code"),
    [
        (
            lambda: httpx.Response(302, headers={"location": "https://other.example/"}),
            "HTTP_REDIRECT_REJECTED",
        ),
        (lambda: httpx.Response(200, content=b"a" * 2048), "HTTP_RESPONSE_TOO_LARGE"),
        (lambda: httpx.Response(401, text="fixture-credential"), "HTTP_STATUS_ERROR"),
        (lambda: httpx.Response(200, text="{broken"), "MODEL_EXECUTION_FAILED"),
        (lambda: httpx.Response(200, json=_completion("")), "MODEL_EXECUTION_FAILED"),
    ],
)
async def test_rejects_failed_or_empty_responses_without_retry(
    response: Callable[[], httpx.Response], code: str
) -> None:
    tracker = RequestBudgetTracker(5)
    async with SharedHttpTransport(
        HttpTransportConfig(max_response_bytes=1024),
        http_transport=httpx.MockTransport(lambda _: response()),
        budget_tracker=tracker,
    ) as shared:
        runtime = AgentRuntime(_provider(), http_transport=shared, sleep=_no_sleep)
        with pytest.raises(AgentRuntimeError) as caught:
            await runtime.run_task("extract", "fixture")
        assert caught.value.code == code
        assert "fixture-credential" not in str(caught.value)
    assert tracker.requests_used == 1


async def test_transport_passes_decoded_response_to_sdk() -> None:
    compressed = gzip.compress(json.dumps(_completion()).encode())
    tracker = RequestBudgetTracker(2)
    async with SharedHttpTransport(
        http_transport=httpx.MockTransport(
            lambda _: httpx.Response(
                200,
                headers={"content-encoding": "gzip", "content-type": "application/json"},
                content=compressed,
            )
        ),
        budget_tracker=tracker,
    ) as shared:
        runtime = AgentRuntime(_provider(), http_transport=shared, max_tokens=15)
        assert (await runtime.run_task("extract", "fixture")).text == "model output"
        with pytest.raises(ModelBudgetExhaustedError):
            await runtime.run_task("extract", "fixture")
    assert tracker.requests_used == 1


@pytest.mark.parametrize(
    ("retry_after", "delays", "expected_calls"), [("2", [2.0], 2), ("30", [], 1)]
)
async def test_runtime_respects_provider_retry_after(retry_after, delays, expected_calls) -> None:
    tracker = RequestBudgetTracker(3)
    observed_delays = []
    calls = 0

    async def sleep(delay: float) -> None:
        observed_delays.append(delay)

    def wire(_: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls == 1:
            return httpx.Response(429, headers={"retry-after": retry_after})
        return httpx.Response(200, json=_completion())

    async with SharedHttpTransport(
        http_transport=httpx.MockTransport(wire), budget_tracker=tracker
    ) as shared:
        runtime = AgentRuntime(_provider(), http_transport=shared, sleep=sleep)
        if expected_calls == 1:
            with pytest.raises(AgentRuntimeError) as caught:
                await runtime.run_task("extract", "fixture")
            assert caught.value.retryable
        else:
            assert (await runtime.run_task("extract", "fixture")).attempts == 2
    assert observed_delays == delays
    assert calls == tracker.requests_used == expected_calls


async def test_provider_token_overrun_is_recorded_and_blocks_next_task() -> None:
    tracker = RequestBudgetTracker(2)

    def wire(request: httpx.Request) -> httpx.Response:
        assert json.loads(request.content)["max_tokens"] == 10
        return httpx.Response(200, json=_completion())

    async with SharedHttpTransport(
        http_transport=httpx.MockTransport(wire), budget_tracker=tracker
    ) as shared:
        runtime = AgentRuntime(_provider(), http_transport=shared, max_tokens=10)
        with pytest.raises(ModelBudgetExhaustedError, match="Reported model usage"):
            await runtime.run_task("extract", "fixture")
        assert runtime.execution_log[-1].tokens_in == 12
        assert runtime.tokens_used == 15
        with pytest.raises(ModelBudgetExhaustedError):
            await runtime.run_task("extract", "fixture")
    assert tracker.requests_used == 1


@pytest.mark.parametrize("failure", [httpx.ReadTimeout, httpx.ConnectError])
async def test_network_failure_surfaces_as_structured_error(
    failure: type[httpx.RequestError],
) -> None:
    tracker = RequestBudgetTracker(2)

    def wire(request: httpx.Request) -> httpx.Response:
        assert request.extensions["timeout"]["read"] == 4
        raise failure("fixture network failure")

    async with SharedHttpTransport(
        HttpTransportConfig(timeout_seconds=4),
        http_transport=httpx.MockTransport(wire),
        budget_tracker=tracker,
    ) as shared:
        runtime = AgentRuntime(_provider(), http_transport=shared, max_retries=0)
        with pytest.raises(AgentRuntimeError) as caught:
            await runtime.run_task("extract", "fixture")
    assert caught.value.code == (
        "MODEL_TIMEOUT" if failure is httpx.ReadTimeout else "HTTP_NETWORK_ERROR"
    )
    assert caught.value.retryable
    assert tracker.requests_used == 1


@pytest.mark.parametrize("cancel", [True, False])
async def test_cancel_and_deadline_propagate_through_shared_transport(cancel: bool) -> None:
    tracker = RequestBudgetTracker(2)
    entered = asyncio.Event()
    released = asyncio.Event()

    async def wire(_: httpx.Request) -> httpx.Response:
        entered.set()
        try:
            await asyncio.Future()
        finally:
            released.set()
        raise AssertionError("fixture request should have been interrupted")

    async with SharedHttpTransport(
        http_transport=httpx.MockTransport(wire), budget_tracker=tracker
    ) as shared:
        runtime = AgentRuntime(
            _provider(), http_transport=shared, max_retries=0, timeout_seconds=5 if cancel else 0.2
        )
        pending = asyncio.create_task(runtime.run_task("extract", "fixture"))
        await asyncio.wait_for(entered.wait(), timeout=5)
        if cancel:
            pending.cancel()
            with pytest.raises(asyncio.CancelledError):
                await pending
        else:
            with pytest.raises(AgentRuntimeError, match="timed out"):
                await pending
        assert released.is_set()
    expected = ModelExecutionOutcome.CANCELLED if cancel else ModelExecutionOutcome.TIMEOUT
    assert runtime.execution_log[-1].outcome == expected
    assert tracker.requests_used == 1
