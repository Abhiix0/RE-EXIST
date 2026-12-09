# BEFORELIFE Risk Register (P00)

**Phase:** P00 — Research and Technical Feasibility
**Date:** 2026-12-09

| ID | Category | Risk Description | Likelihood | Impact | Mitigation Strategy | Owner |
|---|---|---|---|---|---|---|
| **R-01** | API / Source | **Reddit API closure**: Reddit stopped accepting new public Data API requests; relying on it would block MVP. | High | High | Exclude Reddit from MVP critical path; anchor on HN, Stack Exchange, GitHub, Discourse, and web search. | Dev B |
| **R-02** | LLM Quota | **Groq 8K TPM ceiling**: Sending large unchunked issue threads triggers HTTP `413`/`429` errors. | High | Medium | Pre-filter, truncate, and summarize evidence deterministically in Python before LLM calls; support Ollama local fallback. | Dev B |
| **R-03** | API Quota | **Stack Exchange `backoff` & 300/day unauthenticated cap**: Ignoring `backoff` field causes IP drops. | Medium | Medium | Implement mandatory `backoff` sleep handling, local response caching, and optional free Stack Apps key (10k/day). | Dev B |
| **R-04** | API Quota | **GitHub 60 req/hr unauthenticated limit**: Multi-step discovery exhausts unauthenticated quota quickly. | High | High | Cache results, enforce `InvestigationBudget.max_requests`, and support `GITHUB_TOKEN` (5,000 req/hr) via shared client. | Shared |
| **R-05** | Security | **Prompt injection in external content**: Malicious GitHub issues, HN comments, or web pages attempt to hijack agent tool calls. | Medium | High | Treat all external text as untrusted data; wrap extracts in delimiters; never grant write/exec tools; validate URLs & Pydantic outputs. | Shared |
| **R-06** | Quality | **Hallucinated demand / false positives**: LLM treats a single viral rant or brainstorm as validated software demand. | High | High | Enforce `BL-02` deduplication, `BL-03` independent-report counting, `BL-06` adversarial checks, and `EvidenceRecord` traceability. | Dev B |
| **R-07** | Integration | **Duplicated GitHub/HTTP infrastructure**: `beforelife` and `intelligence` (Abhi) implement separate GitHub/HTTP clients. | Medium | Medium | Agree on shared `tools/` HTTP & rate-limit primitives and `intelligence/` boundaries in P01 before P02 implementation. | Shared |
| **R-08** | CI / Repo | **Pre-existing CI failures on `main`**: Missing `reexist.dossiers`, Ruff E501/I001, and Windows CRLF formatting break CI. | High | Medium | Resolve cleanly in P01 foundation PR with teammate alignment and add `.gitattributes` for LF consistency. | Shared |
| **R-09** | Web Search | **DuckDuckGo unofficial endpoint throttling**: `ddgs` can be rate-limited under heavy automated bursts. | Medium | Low | Throttle web searches, cache queries, and abstract behind `SearchProvider` so Tavily (1,000 free/mo) or SearXNG can drop in. | Dev B |
| **R-10** | Legal / License | **Trafilatura license awareness**: Older versions (<1.8.0) were GPLv3+. | Low | Medium | Pin `trafilatura>=1.8.0` (Apache-2.0) in `pyproject.toml` when added in P02. | Dev B |
