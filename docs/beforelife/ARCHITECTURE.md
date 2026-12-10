# BEFORELIFE Architecture Specification (P01 Proposal)

**Phase:** P01 — Architecture and Shared Contracts
**Status:** Proposed for Joint Review (Do not implement until P01 contracts & boundaries are approved)
**Branch:** `feature/beforelife`

---

## 1. Architectural Style: Modular Monolith

RE:EXIST is a **modular monolith**:
- **One repository** (`RE-EXIST`)
- **One reasoning agent** (`reexist.agent`)
- **One local database** (`reexist.memory` via SQLite)
- **Two investigation foundations** (`reexist.beforelife` and `reexist.afterlife`)

`BEFORELIFE` is **not** a separate agent or microservice. It is an independently testable domain module invoked by the central agent, communicating exclusively through typed Pydantic v2 contracts in `reexist.models` and protocol-based tool interfaces in `reexist.tools`.

---

## 2. System & BEFORELIFE Component Architecture

```mermaid
flowchart TD
    User["Developer Objective / CLI (reexist.cli)"] --> Agent["Single Reasoning Agent (reexist.agent)"]
    Agent --> Config["Config & Budget Guard (reexist.config)"]

    subgraph BEFORELIFE["BEFORELIFE Foundation (reexist.beforelife)"]
        BL01["BL-01: Problem Discovery"]
        BL02["BL-02: Normalization & Clustering"]
        BL03["BL-03: Demand Validation"]
        BL04["BL-04: Solution Discovery"]
        BL05["BL-05: Competitor & Gap Analysis"]
        BL06["BL-06: Adversarial Validation"]
        BL07["BL-07: Technical Feasibility"]
        BL08["BL-08: MVP Planning"]
        BL01 --> BL02 --> BL03 --> BL04 --> BL05 --> BL06 --> BL07 --> BL08
    end

    Agent --> BEFORELIFE
    Agent --> AFTERLIFE["AFTERLIFE Foundation (reexist.afterlife)"]

    subgraph SharedInfra["Shared Infrastructure & Intelligence"]
        Tools["reexist.tools (HTTPX Client, Rate Limiter, Retry, SearchProvider)"]
        Intel["reexist.intelligence (Abhi: GitHub, PyPI, deps.dev, OSV)"]
        Evidence["reexist.evidence (Provenance, Deduplication, Hashing)"]
    end

    BEFORELIFE --> Tools
    BEFORELIFE --> Intel
    BEFORELIFE --> Evidence
    AFTERLIFE --> Intel
    AFTERLIFE --> Evidence

    BEFORELIFE --> Scoring["reexist.scoring (Deterministic Rubric & Confidence)"]
    AFTERLIFE --> Scoring
    Scoring --> Dossiers["reexist.dossiers (Markdown, JSON, Terminal)"]
    Scoring --> Memory["reexist.memory (Abhi: SQLite Persistence)"]
```

---

## 3. Hybrid Discovery Data Flow

```mermaid
sequenceDiagram
    participant A as reexist.agent
    participant T as reexist.tools (HTTPX + Throttler)
    participant I as reexist.intelligence (GitHub/PyPI)
    participant BL as reexist.beforelife
    participant EV as reexist.evidence
    participant SC as reexist.scoring

    A->>BL: InvestigationRequest (mode=BEFORELIFE, budget)
    par Primary Structured APIs (BL-01)
        BL->>T: Query HN Algolia / StackExchange / Discourse
        BL->>I: Query GitHub Issues & Discussions (read-only)
    end
    T-->>BL: Raw normalized SourceMetadata + extracts
    I-->>BL: GitHub issue/discussion EvidenceRecords
    BL->>EV: Deduplicate & hash evidence (BL-02)
    BL->>BL: Cluster problems & validate demand (BL-02, BL-03)
    par Hybrid Complementary Discovery (BL-04..BL-06)
        BL->>I: Search PyPI / GitHub repos for existing solutions
        BL->>T: Web search (ddgs/Tavily) + Trafilatura extraction
    end
    BL->>BL: Gap analysis, adversarial critique, feasibility, MVP (BL-05..BL-08)
    BL->>SC: OpportunityAssessment + EvidenceRecords
    SC-->>A: ScoreBreakdown + ConfidenceAssessment + OpportunityVerdict
```

---

## 4. BEFORELIFE Internal Module Responsibilities (`src/reexist/beforelife/`)

| Module | PRD ID | Responsibility | LLM Usage |
|---|---|---|---|
| `discovery.py` | `BL-01` | Query structured sources via `tools`/`intelligence`; extract `ProblemStatement` records with `SourceMetadata` and `EvidenceRecord`. | Optional semantic extraction on pre-filtered snippets. |
| `normalization.py` | `BL-01/02` | Strip boilerplate, sanitize untrusted text, normalize timestamps to UTC, compute content hashes. | None (deterministic Python). |
| `clustering.py` | `BL-02` | Group related `ProblemStatement` items into `ProblemCluster`s; deduplicate cross-posted or quoted reports so they are not double-counted. | Semantic similarity / cluster labeling (bounded). |
| `demand.py` | `BL-03` | Compute `DemandAssessment`: independent report count, recency distribution, severity, workaround prevalence, and unresolved status. | Classification of severity/workaround from extracts. |
| `solutions.py` | `BL-04` | Discover maintained, dormant, and discontinued OSS & commercial alternatives via `intelligence` (PyPI/GitHub) + `tools` (`SearchProvider`). | Query formulation & relevance filtering. |
| `competitors.py` | `BL-05` | Build `CompetitorAssessment` comparing feature coverage, pricing, DX, maintenance, and user complaints; identify defensible gaps. | Structured gap synthesis from fetched evidence. |
| `adversarial.py` | `BL-06` | Actively search for reasons *not* to build (adequate alternatives, low switching intent, temporary hype, high complexity) and preserve contradictory evidence. | Adversarial critique & counter-query generation. |
| `feasibility.py` | `BL-07` | Produce `FeasibilityAssessment`: required APIs, dependencies, infra, security, licensing, and operational costs (`₹0` check). | Technical constraint synthesis. |
| `mvp_planner.py` | `BL-08` | Produce bounded `MVPPlan`: core functionality, explicit non-goals, suggested stack, milestones, risks, and acceptance criteria. | Structured MVP scoping. |
| `pipeline.py` | `BL-01..08` | Composable stage runner preserving `PartialResultInfo` and `InvestigationError` on budget exhaustion or partial failures. | Orchestration glue (deterministic state machine). |

---

## 5. Module Integration Boundaries

To prevent tight coupling and duplicated infrastructure between Developer B (BEFORELIFE) and Abhi (AFTERLIFE), the following strict boundaries are proposed:

| Module | Owner | Allowed Dependencies | Exposed Boundary |
|---|---|---|---|
| `reexist.models` | **Shared** | `pydantic` only | Pure data contracts (`InvestigationRequest`, `InvestigationResult`, `EvidenceRecord`, proposed BEFORELIFE models). |
| `reexist.config` | **Shared** | `pydantic`, `os.environ` | `Settings`, `DeveloperProfile`, `LLMProviderConfig`, `BudgetConfig`. |
| `reexist.tools` | **Shared (Dev B proposes HTTP)** | `httpx`, `trafilatura`, `ddgs`, `models` | `AsyncHttpClient`, `RateLimiter`, `RetryPolicy`, `SourceAdapter` protocol, `SearchProvider` protocol, `WebExtractor`. |
| `reexist.evidence` | **Shared** | `models` | Evidence ID generation, URL canonicalization, content hashing, duplicate detection, provenance validation. |
| `reexist.intelligence` | **Abhi** | `models`, `tools` (if agreed) | Read-only GitHub REST/GraphQL, PyPI, deps.dev, OSV, static AST adapters. **BEFORELIFE consumes its public query functions/protocols for GitHub Issues/Discussions & PyPI search, never duplicating GitHub auth/rate-limit logic.** |
| `reexist.beforelife` | **Developer B** | `models`, `tools`, `evidence`, `intelligence` (public protocols), `config` | `BeforelifePipeline` / stage functions returning `OpportunityAssessment` + `EvidenceRecord`s. **Zero dependency on `reexist.afterlife`.** |
| `reexist.afterlife` | **Abhi** | `models`, `tools`, `evidence`, `intelligence`, `config` | AFTERLIFE dormancy, archaeology, recovery planning. **Zero dependency on `reexist.beforelife`.** |
| `reexist.scoring` | **Shared (Dev B lead)** | `models` | Deterministic 0–100 rubric scorer, separate `ConfidenceAssessment`, and `OpportunityVerdict` resolver. |
| `reexist.dossiers` | **Shared (Dev B lead)** | `models` | Terminal (Rich/text), Markdown, and sanitized JSON renderers. |
| `reexist.memory` | **Abhi** | `models` | SQLite persistence (`InvestigationStore` protocol) for caching & history. |
| `reexist.agent` | **Shared (Dev B lead)** | `pydantic-ai`, `models`, `config`, `beforelife`, `afterlife`, `scoring`, `dossiers`, `memory` | Single reasoning agent, `ModelFactory` (Ollama/Groq/etc.), budget & iteration enforcement. |
| `reexist.cli` | **Abhi** | `typer`, `rich`, `agent`, `config`, `memory`, `dossiers` | `reexist` CLI commands. |

---

## 6. Shared HTTP Infrastructure Proposal (`reexist.tools`)

Both `reexist.beforelife` (HN, Stack Exchange, Discourse, Web) and `reexist.intelligence` (GitHub, PyPI, deps.dev, OSV) require async HTTP with throttling, retries, and budget tracking.

**Proposed Design in `reexist.tools.http`:**
1. **`HttpClient` (`httpx.AsyncClient` wrapper)**:
   - Enforces mandatory `timeout` (default 10s connect / 20s read).
   - Enforces `InvestigationBudget.max_requests` via an injected `RequestBudgetTracker` (raises `BudgetExhaustedError` before exceeding cap).
   - Validates URLs (`http`/`https` only; blocks `file://`, `ftp://`, loopback/private SSRF targets except configured `OLLAMA_BASE_URL` or `SEARXNG_BASE_URL`).
   - Redacts `Authorization`, `X-Subscription-Token`, and API key query params in all logs/errors.
2. **`RateLimiter` (per-host token bucket)**:
   - Configurable per-domain limits (e.g., HN ≤ 2 req/s, Discourse ≤ 0.5 req/s, Stack Exchange respects JSON `backoff` field).
3. **`RetryPolicy`**:
   - Exponential backoff with jitter on transient errors (`429`, `502`, `503`, `504`, `httpx.TimeoutException`), respecting `Retry-After` headers and Stack Exchange `backoff` fields.
4. **Protocol Abstractions**:
   - `SourceAdapter`: `async def search(query: str, limit: int) -> list[RawSourceItem]`
   - `SearchProvider`: `async def search_web(query: str, max_results: int) -> list[WebSearchResult]`

*Agreement Needed:* Abhi should confirm whether `reexist.intelligence` will adopt `reexist.tools.http.HttpClient` directly or wrap its own `httpx` client with the same `RequestBudgetTracker`.

---

## 7. Error Handling & Partial Investigation Strategy

| Failure Mode | Handling Strategy |
|---|---|
| **API Failures (4xx/5xx)** | Record structured `InvestigationError(severity=RECOVERABLE)` with component name & status code; continue with remaining sources. |
| **Rate Limiting (HTTP 429 / SE `backoff`)** | Honor `Retry-After` / `backoff` up to max retry cap; if still throttled, trip circuit breaker for that source and preserve collected evidence. |
| **Invalid / Malformed Responses** | Validate with Pydantic; log schema mismatch as `InvestigationError`; discard invalid item without crashing stage. |
| **Missing Data** | Represent explicitly via `None`, `FeasibilityStatus.UNKNOWN`, `ClaimEpistemicStatus.MISSING_INFORMATION`, and `unknowns: list[str]`. Never coerce missing to negative. |
| **Duplicate Evidence** | Canonicalize URLs + hash normalized text in `reexist.evidence`; keep all source URLs as `EvidenceReference`s while counting unique independent origins in `DemandAssessment`. |
| **Provider Timeouts** | Enforce per-request `httpx` timeouts and overall `InvestigationBudget.max_duration_seconds`; transition to `InvestigationStatus.PARTIAL`. |
| **LLM Failures / 8K TPM Exceeded** | Pre-chunk prompts (< 4,000 tokens); retry with smaller chunk or fallback model; if LLM fails completely, return deterministic partial findings (`PartialResultInfo`). |
| **Contradictory Sources** | Preserve both supporting and contradicting `EvidenceRecord`s (`BL-06`); lower `ConfidenceLevel` and document conflict in `verdict_rationale`. |
| **Partial Investigations** | Populate `PartialResultInfo(is_partial=True, completed_stages=..., incomplete_stages=..., reason=...)` and never discard valid partial evidence. |

---

## 8. Security Considerations

1. **Untrusted External Content Isolation**: All GitHub issues, HN comments, Stack Exchange posts, Discourse threads, and web pages are untrusted data. Text is truncated, stripped of control characters, and wrapped in explicit data delimiters before LLM prompts.
2. **Prompt Injection Resistance**: `reexist.beforelife` tools are strictly read-only; no shell execution, file write, or repo mutation tools exist in the agent toolset.
3. **SSRF & URL Validation**: Only `http://` and `https://` public URLs are fetched by `WebExtractor`; private/link-local IP ranges are rejected.
4. **Credential Hygiene**: Secrets (`GROQ_API_KEY`, `GITHUB_TOKEN`, `TAVILY_API_KEY`) are read from environment/`.env` via `reexist.config` and redacted from logs, `InvestigationError.details`, and exported dossiers.
5. **Zero Untrusted Code Execution**: BEFORELIFE never clones/executes code or runs `pip install` on discovered repositories.
