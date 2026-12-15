# B12 model execution and comparison

Use `AgentRuntime(create_model_provider(config))` for a shared model task.
`test` selects the deterministic executor. Ollama uses Chat Completions on its
`/v1` endpoint and its provider profile sends the supported `max_tokens` field.
Groq uses the Groq SDK and OpenAI-compatible endpoints use the OpenAI SDK.
The lockfile resolves PydanticAI Slim 2.80.0 and Pydantic 2.14.4 on
Python 3.12. The Groq and OpenAI extras provide their respective SDKs.

Each live SDK POST passes through `SharedHttpTransport`. The OpenAI SDK uses
HTTPX2, with message conversion at the transport boundary. The request tracker
charges each outbound attempt to `llm.<provider>`. The runtime owns retries and
task deadlines. The adapter disables redirects, requires the configured origin
and rejects an injected transport that enables POST retries. Shared transport
limits apply to decoded response bodies. Buffered chat completions are supported.
The runtime honors Retry-After within its five-second backoff ceiling and
surfaces the provider failure when a later retry is requested.

Model tasks on one runtime run serially so the next task can use the current
remaining token allowance. The runtime sets a completion cap and accounts for
provider-reported input and output usage. It rejects a result whose reported
usage exceeds the remaining budget. Exact preflight input token counts and usage
from failed or unreported completions are unavailable across providers. Paid
providers can charge for attempts even when no usable result is returned.

To enable advisory classification in BEFORELIFE, pass `model_provider=settings.provider`
to `open_beforelife_pipeline` using `ReexistSettings` and a request constructed
with its budget. The default remains deterministic. Credentialed providers
require the investigation's paid-provider opt-in. The selected provider receives
one sanitized evidence excerpt after deterministic research. The stage has no
tools, accepts one strictly validated category, and records fallback with a
structured code. Model classifications are unverified assumptions and do not
change evidence, demand counts, or the deterministic research.

COMPARE preserves the proposed strategies, links repeated claims and flags
unresolved counterevidence. The synthesis is deterministic. It reports missing
evidence and does not decide that either strategy wins from source counts alone.

Run the offline suite with `uv run pytest`. The model tests use the actual SDKs
and HTTPX mock transports. No provider credentials or services are needed.
The standalone GitHub client still accounts for requests under its existing
foundation-owned policy.
