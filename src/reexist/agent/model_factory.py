"""Bind configured providers to PydanticAI chat models."""

from __future__ import annotations

from typing import TYPE_CHECKING

import httpx
import httpx2

from reexist.agent.config import ModelProviderKind
from reexist.agent.exceptions import (
    AgentProviderError,
    MissingProviderCredentialError,
    UnsupportedModelProviderError,
)
from reexist.tools.http.security import is_same_origin, validate_http_url

if TYPE_CHECKING:
    from pydantic_ai.models import Model

    from reexist.agent.providers import ModelProvider
    from reexist.tools.http import SharedHttpTransport


def model_endpoint(provider: ModelProvider) -> str:
    """Resolve the SDK endpoint from the existing descriptor."""
    if provider.kind not in {
        ModelProviderKind.GROQ,
        ModelProviderKind.OPENAI_COMPATIBLE,
        ModelProviderKind.OLLAMA,
    }:
        raise UnsupportedModelProviderError(provider.kind.value)
    if provider.endpoint_url is None:
        raise AgentProviderError("The configured model provider needs an endpoint.")
    endpoint = validate_http_url(provider.endpoint_url).rstrip("/")
    if provider.kind is ModelProviderKind.OLLAMA and not endpoint.endswith("/v1"):
        return endpoint + "/v1"
    return endpoint


class ModelHttpAdapter(httpx.AsyncBaseTransport):
    """Forward a buffered SDK POST through the shared transport and its budget."""

    def __init__(self, provider: ModelProvider, shared: SharedHttpTransport) -> None:
        self._endpoint = model_endpoint(provider)
        self._component = f"llm.{provider.kind.value}"
        if (
            shared.config.follow_redirects
            or shared.budget_tracker is None
            or "POST" in shared.config.retry_policy.retry_methods
        ):
            raise AgentProviderError(
                "Model HTTP requires a tracked transport without redirects or POST retries."
            )
        self._shared = shared

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        return await self.send(
            request.method, str(request.url), request.headers, await request.aread()
        )

    async def send(
        self, method: str, url: str, headers: dict[str, str] | httpx.Headers, body: bytes
    ) -> httpx.Response:
        """Use the shared HTTP boundary for both SDK client interfaces."""
        if method != "POST" or not is_same_origin(self._endpoint, url):
            raise AgentProviderError("Model HTTP request violates the configured endpoint policy.")
        return await self._shared.request(
            method,
            url,
            headers=headers,
            content=body,
            component=self._component,
        )


class OpenAIHttpAdapter(httpx2.AsyncBaseTransport):
    """Convert HTTPX2 messages at the OpenAI SDK boundary."""

    def __init__(self, adapter: ModelHttpAdapter) -> None:
        self._adapter = adapter

    async def handle_async_request(self, request: httpx2.Request) -> httpx2.Response:
        response = await self._adapter.send(
            request.method, str(request.url), dict(request.headers), await request.aread()
        )
        return httpx2.Response(
            response.status_code, headers=response.headers.raw, content=response.content
        )


def create_pydantic_ai_model(
    provider: ModelProvider, *, http_client: httpx.AsyncClient | httpx2.AsyncClient
) -> Model:
    """Construct a model on a caller-owned HTTP client with SDK retries disabled."""
    endpoint = model_endpoint(provider)
    secret = provider.config.api_key
    key = secret.get_secret_value() if secret is not None else ""
    if provider.requires_api_key and not key.strip():
        raise MissingProviderCredentialError(provider.kind.value, "REEXIST_LLM_API_KEY")

    try:
        if provider.kind is ModelProviderKind.GROQ:
            from groq import AsyncGroq
            from pydantic_ai.models.groq import GroqModel
            from pydantic_ai.providers.groq import GroqProvider

            if not isinstance(http_client, httpx.AsyncClient):
                raise AgentProviderError("Groq requires an HTTPX client.")
            # Groq's SDK appends /openai/v1/chat/completions itself.
            client = AsyncGroq(
                api_key=key,
                base_url=endpoint.removesuffix("/openai/v1"),
                http_client=http_client,
                max_retries=0,
            )
            return GroqModel(provider.model_name, provider=GroqProvider(groq_client=client))

        from openai import AsyncOpenAI
        from pydantic_ai.models.openai import OpenAIChatModel
        from pydantic_ai.providers.ollama import OllamaProvider
        from pydantic_ai.providers.openai_compatible import OpenAICompatibleProvider

        if not isinstance(http_client, httpx2.AsyncClient):
            raise AgentProviderError("OpenAI-compatible providers require an HTTPX2 client.")
        client_openai = AsyncOpenAI(
            api_key=key if provider.requires_api_key else "ollama",
            base_url=endpoint,
            http_client=http_client,
            max_retries=0,
        )
        chat_provider = (
            OllamaProvider(openai_client=client_openai)
            if provider.kind is ModelProviderKind.OLLAMA
            else OpenAICompatibleProvider("openai-compatible", openai_client=client_openai)
        )
        return OpenAIChatModel(provider.model_name, provider=chat_provider)
    except ImportError:
        extra = "groq" if provider.kind is ModelProviderKind.GROQ else "openai"
        raise AgentProviderError(
            f"Model provider requires pydantic-ai-slim[{extra}]. Run uv sync --locked.",
            code="MODEL_SDK_UNAVAILABLE",
        ) from None
