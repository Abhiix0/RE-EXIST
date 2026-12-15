# Shared Agent Model Provider Configuration (B11.01)

**Module:** `reexist.agent` (`config.py`, `providers.py`, `exceptions.py`)
**Branch:** `feat/shared-agent`
**Status:** Provider descriptor reference. See the [B12 handoff](B12_HANDOFF.md)
for executable binding, usage limits and the BEFORELIFE opt-in.

## 1. Purpose

B11.01 establishes the provider configuration and factory seam for the single
shared reasoning agent. Both investigation foundations (BEFORELIFE, AFTERLIFE)
will ultimately receive model access through this seam; neither foundation
configures providers directly.

Everything in this module is inert by design:

- Parsing configuration performs **no network requests**.
- Constructing a provider performs **no network requests** and instantiates no
  HTTP clients (enforced by a unit test that monkeypatches `httpx.Client` and
  `httpx.AsyncClient` to raise).
- Providers are descriptor objects carrying validated configuration. B12 binds
  those descriptors to runnable models through `AgentRuntime`.

## 2. Provider configuration structure

`reexist.agent.ModelProviderConfig` (Pydantic v2, `ReexistBaseModel` semantics:
`extra="forbid"`, whitespace-stripped strings):

| Field | Type | Default | Notes |
|---|---|---|---|
| `provider` | `ModelProviderKind` | `test` | Category driving factory selection. |
| `model` | `str \| None` | `None` | Required for every provider except `test`. |
| `base_url` | `AnyHttpUrl \| None` | `None` | Endpoint override; defaults resolved per provider. HTTPS required for non-local hosts; plain HTTP allowed only for localhost endpoints (mirrors `GitHubConfig` policy). |
| `api_key` | `SecretStr \| None` | `None` | Blank strings normalize to `None`; control characters rejected. Required at factory time for `groq` and `openai_compatible`. |
| `timeout_seconds` | `float` | `30.0` | Bounded `(0, 300]`; consumed by the agent runtime, never by parsing. |
| `max_retries` | `int` | `2` | Bounded `[0, 10]`; reserved for the agent runtime. |

Derived helpers: `requires_api_key`, `is_local_only`,
`resolved_base_url()`, `resolved_model_name()`, `redacted_summary()`.

Cross-field validation (model validator):

- `test` provider rejects any `api_key` or `base_url` — the offline provider can
  never be steered toward a network endpoint by configuration accident.
- Non-`test` providers require an explicit `model` identifier.
- `openai_compatible` requires an explicit `base_url` because there is no
  universal default endpoint for OpenAI-compatible servers.

Credential presence for `groq`/`openai_compatible` is enforced at factory
construction (not at parse time) so configuration can be parsed in offline
contexts and validated with a clear error when a provider is actually selected.

### Environment loading

`ModelProviderConfig.from_env(env=None)` reads (blank values are ignored):

| Variable | Applies to | Precedence |
|---|---|---|
| `REEXIST_LLM_PROVIDER` | provider selection | Overrides everything; unknown values fail validation. |
| `REEXIST_LLM_MODEL` | all providers | Overrides `OLLAMA_MODEL` / `GROQ_MODEL`. |
| `REEXIST_LLM_BASE_URL` | all providers | Overrides `OLLAMA_BASE_URL`. |
| `REEXIST_LLM_API_KEY` | credential providers | Overrides `GROQ_API_KEY`. |
| `REEXIST_LLM_TIMEOUT_SECONDS`, `REEXIST_LLM_MAX_RETRIES` | runtime bounds | Numeric parse errors surface as validation errors. |
| `OLLAMA_MODEL`, `OLLAMA_BASE_URL` | `provider=ollama` fallbacks | Used only when the generic variable is unset. |
| `GROQ_MODEL`, `GROQ_API_KEY` | `provider=groq` fallbacks | Used only when the generic variable is unset. |

With no variables set, the configuration resolves to the offline `test`
provider: a fresh clone requires no credentials and performs no inference.

## 3. Supported provider categories

| Kind (`ModelProviderKind`) | Class | Endpoint default | Credential | Notes |
|---|---|---|---|---|
| `ollama` | `OllamaModelProvider` | `http://localhost:11434` | Not required | Local-first inference; any configurable local base URL is honored. No fixed single endpoint is assumed. |
| `groq` | `GroqModelProvider` | `https://api.groq.com/openai/v1` | Required (`GROQ_API_KEY`) | Cloud free tier; credential is stored as `SecretStr` and never rendered. |
| `openai_compatible` | `OpenAICompatibleModelProvider` | None — explicit `base_url` mandatory | Required (`REEXIST_LLM_API_KEY`) | Covers self-hosted OpenAI-protocol servers and other compatible endpoints; capabilities are not assumed identical across endpoints. |
| `test` | `MockModelProvider` | None (`endpoint_url is None`) | Forbidden | Fully offline deterministic provider for unit/integration tests. |

## 4. Provider abstraction and factory

`ModelProvider` is a runtime-checkable `Protocol` exposing `kind`,
`model_name`, `endpoint_url`, `requires_api_key`, `timeout_seconds`,
`max_retries`, and `redacted_summary()`. A shared `BaseModelProvider` base
implements the contract; concrete providers override only construction checks.
The shared runtime depends on this protocol and uses its validated
configuration when binding live SDKs.

`create_model_provider(config) -> ModelProvider` is the single factory entry
point:

- Selects the constructor registered for `config.provider`.
- Raises `UnsupportedModelProviderError` for identifiers without a registered
  constructor (defensive branch; typed configs normally reject these earlier).
- Raises `MissingProviderCredentialError` with an actionable variable name when
  a credential-requiring provider is selected without a key.
- Never falls back to a different provider and never substitutes a model.
- Is deterministic across repeated calls for the same configuration.

## 5. Adding a future provider

1. Add a `ModelProviderKind` member with a stable lowercase value.
2. Extend the credential-provider set in `config.py` if the provider requires a
   key, and add any cross-field validation rules (endpoint requirements,
   forbidden combinations).
3. Optionally add environment fallback variables following the existing
   precedence pattern (generic `REEXIST_LLM_*` first).
4. Subclass `BaseModelProvider` in `providers.py`, adding construction-time
   checks (for example credential presence).
5. Register the class in `_PROVIDER_CONSTRUCTORS`.
6. Extend `tests/unit/test_agent_provider_config.py` and
   `tests/unit/test_agent_provider_factory.py` with validation and construction
   cases, including the offline no-HTTP-client guarantee.

## 6. Credential handling and redaction

- Credentials are typed `SecretStr`; Pydantic masks them in `repr`, `str`, and
  `model_dump_json()` (`**********`).
- `redacted_summary()` on both configuration and provider descriptors exposes
  `has_api_key` / `requires_api_key` booleans, never key material.
- Error messages name environment variables, not values.
- Tests use placeholder strings only; no real keys exist in the repository.
- URL validation reuses the project's HTTPS-for-non-local-host policy; no SSRF
  protections in `reexist.tools.http.security` were weakened or duplicated.

## 7. Model binding

Use the [B12 handoff](B12_HANDOFF.md) for the locked SDK versions, transport and
budget guarantees, and known limits. The model endpoint may be an HTTP(S) URL
without user info, query parameters, or a fragment. OpenAI-compatible endpoints
must implement Chat Completions at their configured API base URL. The Ollama
base URL accepts an optional trailing `/v1`. Groq accepts its API origin or a
base ending in `/openai/v1`. Credentialed providers require the existing
paid-provider opt-in when composed into a BEFORELIFE investigation.
