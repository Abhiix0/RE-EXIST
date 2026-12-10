# BEFORELIFE P00 Research Report & Proposed P01 Architecture

**Phase:** P00 — Research and Technical Feasibility
**Date:** 2026-12-09
**Status:** P00 Complete — Pending Joint Review Before P01 Implementation

---

## 1. Executive Summary

P00 investigated the competitive landscape, public research APIs, LLM providers, discovery architectures, and proposed Python stack for **BEFORELIFE**.

**Key Conclusions:**
1. **Clear Market Gap:** No existing tool combines multi-source developer problem discovery, cross-source deduplication, existing/dormant repository matching, adversarial "do not build" validation (`BL-06`), and technical feasibility at **₹0 mandatory cost**.
2. **Hybrid Discovery Validated:** An **API-first + complementary web search (Hybrid)** architecture is strictly superior to pure API-only or pure search-engine-only approaches.
3. **Zero-Cost LLM Viability Confirmed:** **Ollama** (local, grammar-constrained structured outputs) + **Groq** (free cloud LPU tier, 8K TPM-aware chunking) behind **PydanticAI** provide a zero-cost, provider-independent reasoning layer.
4. **Repository Baseline:** The repository already contains a Phase 00 foundation (`reexist.models`, `pyproject.toml`, CI), with 3 minor baseline issues (`reexist.dossiers` missing, Ruff E501/I001, CRLF) to resolve in P01.

---

## 2. Research Architecture Decision: A vs. B vs. C

| Approach | Description | Strengths | Weaknesses | Verdict |
|---|---|---|---|---|
| **A. API-First Discovery** | Query only structured APIs (GitHub, HN Algolia, Stack Exchange, Discourse). | High metadata quality (timestamps, votes, authors, reactions); deterministic pagination; ToS-compliant. | Misses commercial SaaS alternatives, blog postmortems, and niche product landing pages needed for `BL-04` and `BL-06`. | Insufficient alone |
| **B. Search-Engine-First Discovery** | Query web search engines (DuckDuckGo/Tavily/SearXNG) and scrape pages with Trafilatura. | Broad coverage of blogs, SaaS products, and forums. | Weak structured metadata (inconsistent dates/scores); fragile deduplication; higher noise; risk of SEO spam drowning real developer pain. | Insufficient alone |
| **C. Hybrid Discovery (Recommended)** | **Structured APIs as primary problem-discovery sources** (`BL-01`–`BL-03`) + **Web Search & Trafilatura as complementary discovery/verification** (`BL-04`–`BL-06`). | Combines verifiable timestamps/counts from APIs with broad commercial/OSS alternative & adversarial coverage from web search. | Slightly more adapter code, mitigated by a unified `SourceAdapter` / `SearchProvider` protocol. | **RECOMMENDED FOR MVP** |

**Validation of Recommendation:**
- `BL-01` (Problem Discovery), `BL-02` (Clustering), and `BL-03` (Demand Validation) require **accurate publication timestamps, independent author/source counts, and reaction/vote signals** — only structured APIs (HN Algolia, Stack Exchange v2.3, GitHub Issues/Discussions, Discourse) provide these reliably.
- `BL-04` (Existing Solution Discovery) and `BL-06` (Adversarial Validation) require finding **commercial tools, blog critiques, and niche alternatives** outside GitHub/HN — web search (`ddgs` / Tavily / SearXNG) + `trafilatura` fills this gap cleanly.

---

## 3. Proposed P01 BEFORELIFE Architecture (Preview for Approval)

BEFORELIFE will be structured as an independently testable modular pipeline inside `src/reexist/beforelife/`, orchestrated by `reexist.agent`:

```text
InvestigationRequest
   │
   ▼
reexist.agent (PydanticAI Orchestrator + ModelFactory + BudgetGuard)
   │
   ├──► reexist.tools (Shared HTTPX Client, Rate Limiter, Retry/Backoff, SearchProvider)
   │       ├──► Adapters: HN Algolia, StackExchange v2.3, Discourse, Web/Trafilatura
   │       └──► Shared with Abhi: GitHub / PyPI (reexist.intelligence)
   │
   ├──► reexist.beforelife (BL-01 to BL-08 Pipeline)
   │       ├──► discovery.py        (BL-01: Problem extraction & normalization)
   │       ├──► clustering.py       (BL-02: Semantic grouping & deduplication)
   │       ├──► demand.py           (BL-03: Recency, severity, independent-report scoring)
   │       ├──► solutions.py        (BL-04: Commercial, OSS & workflow discovery)
   │       ├──► gap_analysis.py     (BL-05: Competitor matrix & defensible gaps)
   │       ├──► adversarial.py      (BL-06: Counter-evidence & "why not to build")
   │       ├──► feasibility.py      (BL-07: Tech stack, APIs, security, license checks)
   │       └──► mvp_planner.py      (BL-08: Minimal scope, non-goals, milestones)
   │
   ├──► reexist.scoring (Deterministic 0–100 Rubric + Separate ConfidenceLevel + Verdict)
   └──► reexist.dossiers (Markdown + Sanitized JSON + Terminal Summary)
```

---

## 4. Decisions Requiring Joint / Developer Approval Before P01 Implementation

1. **Shared Data Contract Additions (`src/reexist/models/`)**:
   Approve adding `SourceMetadata`, `ProblemStatement`, `ProblemCluster`, `DemandAssessment`, `ExistingSolution` (or extending `AlternativeSolution`), `CompetitorAssessment`, `OpportunityAssessment`, `MVPPlan`, `ConfidenceAssessment`, and `OpportunityVerdict` / `ScoreBreakdown` to `reexist.models`.
2. **GitHub / PyPI Boundary with AFTERLIFE (`reexist.intelligence`)**:
   Confirm whether BEFORELIFE should consume shared GitHub/PyPI query functions from `reexist.intelligence` (owned by Abhi) and shared HTTP/throttling primitives in `reexist.tools`.
3. **Baseline CI & Missing Module Fix**:
   Approve creating `src/reexist/dossiers/__init__.py` (so `tests/unit/test_imports.py` passes) and fixing the 4 Ruff lint/isort/line-length issues on `feature/beforelife`.
4. **Proposed Dependencies for P02 & P04**:
   Confirm adding `httpx`, `trafilatura>=1.8.0` (Apache-2.0), and `ddgs` (or `duckduckgo-search`) in P02, and `pydantic-ai` in P04.
5. **Open-Source License**:
   Reminder from `CONTRIBUTING.md` / `PRD.md` Section 32: both developers still need to select `Apache-2.0` (recommended) or `MIT` before public release.

---

## 5. P00 Deliverables Index

- [REPOSITORY_AUDIT.md](file:///d:/folder/github/RE-EXIST/docs/beforelife/REPOSITORY_AUDIT.md) — Phase 0 repository, PRD, ownership, and baseline CI audit.
- [COMPETITOR_ANALYSIS.md](file:///d:/folder/github/RE-EXIST/docs/beforelife/COMPETITOR_ANALYSIS.md) — 7 competitors evaluated across discovery, validation, AI, pricing, and differentiation.
- [SOURCE_EVALUATION.md](file:///d:/folder/github/RE-EXIST/docs/beforelife/SOURCE_EVALUATION.md) — GitHub, HN Algolia, Stack Exchange v2.3, Discourse, Reddit, and web search providers.
- [LLM_PROVIDER_EVALUATION.md](file:///d:/folder/github/RE-EXIST/docs/beforelife/LLM_PROVIDER_EVALUATION.md) — Ollama, Groq, Gemini AI Studio, OpenRouter evaluation + 8K TPM mitigation.
- [TECHNICAL_DECISIONS.md](file:///d:/folder/github/RE-EXIST/docs/beforelife/TECHNICAL_DECISIONS.md) — Verified vs. proposed stack decisions.
- [RISK_REGISTER.md](file:///d:/folder/github/RE-EXIST/docs/beforelife/RISK_REGISTER.md) — Top 10 technical, quota, security, and integration risks with mitigations.
