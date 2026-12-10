# BEFORELIFE Research Source Evaluation (P00)

**Phase:** P00 — Research and Technical Feasibility
**Date:** 2026-12-09
**Principle:** Prioritize official APIs, respect quotas and Terms of Service, and maintain ₹0 mandatory infrastructure cost. Never rely on unauthorized scraping or access-control circumvention.

---

## 1. Primary Structured Community & Developer Sources

### 1.1 GitHub Issues & Discussions (REST + GraphQL APIs)
- **Official API Availability:** Yes — GitHub REST API v3 (`/search/issues`, `/repos/.../issues`) and GraphQL API v4 (`search(type: ISSUE | DISCUSSION)`).
- **Authentication:** Optional for public data (unauthenticated), strongly recommended via Personal Access Token (PAT) or GitHub App.
- **Quotas & Rate Limits:**
  - **REST API:** 60 requests/hour unauthenticated (by IP); **5,000 requests/hour** authenticated (PAT/OAuth); 15,000/hour for Enterprise Cloud apps. Note: Search API endpoints have stricter secondary limits (typically 30 requests/minute).
  - **GraphQL API:** **5,000 points/hour** authenticated (calculated by query complexity); 10,000 points/hour for org-owned GitHub Apps.
  - **Secondary / Concurrency Limits:** ~100 concurrent requests or rapid bursts trigger temporary secondary rate limits.
- **Search Capabilities:** Rich boolean queries, labels (`enhancement`, `bug`, `help wanted`), language filters, reaction counts (`reactions:>10`), state (`open`/`closed`), and date ranges. GraphQL is required for GitHub Discussions search.
- **Historical Data:** Full public issue/discussion history available.
- **Pagination:** Link-header / `page` + `per_page` (up to 100, Search API capped at 1,000 results per query) in REST; cursor-based (`pageInfo.endCursor`) in GraphQL.
- **Data Quality:** Very high — structured timestamps, author associations, reactions, cross-references, and linked PRs.
- **Licensing / ToS:** GitHub Acceptable Use Policies & API Terms; read-only public research is permitted within rate limits.
- **Free-Tier Limitations:** 60 req/hr unauthenticated is tight for multi-step discovery; a free user PAT immediately unlocks 5,000 req/hr.
- **Reliability & Integration Complexity:** High reliability; moderate complexity (shared with Abhi's `reexist.intelligence` — **should not be duplicated**).
- **Verdict:** **TIER 1 PRIMARY SOURCE (Must-Have).** Coordinate shared GitHub client/rate-limiter with AFTERLIFE.

---

### 1.2 Hacker News (Algolia HN Search API + Official Firebase API)
- **Official API Availability:** Yes — Hacker News provides an official read-only Firebase API (`hacker-news.firebaseio.com/v0/`) and an official Algolia-powered Search API (`hn.algolia.com/api/v1/`).
- **Authentication:** **None required** (zero-config, zero-cost).
- **Quotas & Rate Limits:** No published hard daily cap on Algolia HN Search for normal programmatic queries, though heavy/abusive automated bursts are dynamically throttled by IP. Best practice: throttle to ≤ 1–2 req/s with local caching.
- **Search Capabilities:** Full-text search across stories, `Ask HN`, `Show HN`, and comments; filter by `tags` (`story`, `comment`, `ask_hn`, `show_hn`), `numericFilters` (`points>10`, `created_at_i>...`), and date sorting (`search_by_date`).
- **Historical Data:** Complete archive of HN stories and comments.
- **Pagination:** `page` and `hitsPerPage` (typically up to 1,000 hits per query).
- **Data Quality:** High for developer pain points, "Ask HN: How do you handle X?", and candid tool critiques/workarounds.
- **Licensing / ToS:** Public read-only access; must respect rate limits and attribute source URLs (`news.ycombinator.com/item?id=...`).
- **Free-Tier Limitations:** None for bounded CLI investigations (50 requests/run).
- **Reliability & Integration Complexity:** Very high reliability; **very low** integration complexity (simple JSON REST).
- **Verdict:** **TIER 1 PRIMARY SOURCE (Must-Have for BEFORELIFE).** Ideal zero-key default source.

---

### 1.3 Stack Exchange API v2.3 (Stack Overflow & Sister Sites)
- **Official API Availability:** Yes (`api.stackexchange.com/2.3/`).
- **Authentication:** Optional for low volume; free registered app key on Stack Apps recommended.
- **Quotas & Rate Limits:**
  - **Without Key:** **300 requests/day** per IP.
  - **With Free Registered Key:** **10,000 requests/day** per IP.
  - **Concurrency & Backoff:** Hard cap of **30 requests/second** per IP (excess dropped). Responses may include a `backoff` integer field — clients **must** sleep for `backoff` seconds before hitting that endpoint again.
- **Search Capabilities:** `/search/advanced` supports `q` (free text), `tagged` (e.g. `python`), `accepted`, `answers`, `views`, `sort=votes|creation|activity`, and date ranges (`fromdate`, `todate`). Note: responses are gzip-compressed by default.
- **Historical Data:** Full public Q&A history.
- **Pagination:** `page`, `pagesize` (up to 100), `has_more` boolean, and `quota_remaining` returned in every response.
- **Data Quality:** Very high for recurring technical friction, error-prone APIs, and documented workarounds (accepted answers or zero-answer high-vote questions signal unmet needs).
- **Licensing / ToS:** Content is CC BY-SA (must retain attribution/links to question URLs).
- **Free-Tier Limitations:** 300/day without key is sufficient for single investigations (~5–15 requests/run) if cached; free Stack Apps key unlocks 10,000/day.
- **Reliability & Integration Complexity:** High reliability; low-to-moderate complexity (must implement `backoff` header/field compliance and gzip decoding, which `httpx` handles).
- **Verdict:** **TIER 1 PRIMARY SOURCE (Must-Have for BEFORELIFE).**

---

### 1.4 Discourse Communities (e.g., Python Discourse, PyTorch, Rust, etc.)
- **Official API Availability:** Yes — Discourse exposes a standardized REST JSON API across thousands of independent open-source forums (e.g., `discuss.python.org/search.json`, `/latest.json`, `/t/{id}.json`).
- **Authentication:** Public read-only endpoints work unauthenticated on public forums; Admin/User API keys are site-specific.
- **Quotas & Rate Limits:**
  - Configured per forum instance. Discourse defaults: IP-based global limit ~200 req/min; unauthenticated/user `/search/query.json` is **strictly throttled** and quickly returns HTTP `429` (`"You've performed this action too many times"`) under rapid querying.
- **Search Capabilities:** `/search.json?q=...` supports category, tag, status (`open`/`solved`), and `order:latest|likes|views`.
- **Historical Data:** Full public forum history.
- **Pagination:** `page` parameter on search and topic lists.
- **Data Quality:** Very high for language/ecosystem-specific pain points (e.g. Python Packaging / `discuss.python.org`).
- **Licensing / ToS:** Varies by community; respect `robots.txt`, HTTP `429` `Retry-After`, and keep request rates conservative (≤ 1 req / 2s per host).
- **Free-Tier Limitations:** Strict anonymous search throttling; requires per-host rate limiting and caching.
- **Reliability & Integration Complexity:** Moderate reliability (varies by community host); low integration complexity (configurable allowlist of public Discourse base URLs).
- **Verdict:** **TIER 2 SECONDARY SOURCE (Configurable/Targeted).** Great for ecosystem-specific deep dives (e.g., `discuss.python.org`) with strict per-host throttling.

---

### 1.5 Reddit Data API
- **Official API Availability:** Restricted. Under Reddit's *Responsible Builder Policy*, self-service app registration was replaced with manual approval, and Reddit has stopped accepting new public Data API requests.
- **Authentication:** Mandatory OAuth2 + custom `User-Agent`; unauthenticated JSON endpoints are blocked or heavily restricted.
- **Quotas & Rate Limits:** Approved non-commercial projects receive 100 QPM per OAuth client ID; commercial tiers cost \$0.24 per 1,000 calls.
- **Verdict:** **DEFERRED / OPTIONAL ONLY.** Do **not** make Reddit a required MVP dependency. Supporting it as an optional adapter (only if a user supplies approved credentials) avoids blocking RE:EXIST on closed API approvals.

---

## 2. Web Search Providers (for Hybrid Discovery & Verification)

| Provider | Free Tier / Cost | Credit Card Required? | Rate / Quota | Best Role in BEFORELIFE |
|---|---|---|---|---|
| **DuckDuckGo (`ddgs` / `duckduckgo_search`)** | \$0 (Zero-config) | No | Unofficial; rate-limited if bursty | Default zero-key fallback for `BL-04` (Existing Solution Discovery) & `BL-06` (Adversarial Search) |
| **Tavily AI API** | 1,000 credits/month (Researcher tier) | No | 1 credit basic / 2 credits advanced | Optional high-signal search adapter if user provides `TAVILY_API_KEY` |
| **SearXNG (Self-hosted)** | \$0 (Docker self-host) | No | Local/self-hosted | Optional privacy-first meta-search adapter if user configures `SEARXNG_BASE_URL` |
| **Brave Search API** | \$5/month free credits (~1,000 reqs) | **Yes** (card verification) | ~1,000 reqs/mo | Optional only (violates zero-friction onboarding if required because card is needed) |

---

## 3. Source Selection Summary for MVP (P02 / P03-A)

1. **Zero-Key Default Stack (Works out of the box at ₹0):**
   - **Hacker News (Algolia API)** — Zero auth, high-signal developer discussions.
   - **Stack Exchange v2.3** — Zero auth (300/day) or free app key (10,000/day).
   - **GitHub REST/GraphQL** — Works unauthenticated (60/hr) for light checks, 5,000/hr with free `GITHUB_TOKEN` (shared with AFTERLIFE `intelligence/`).
   - **DuckDuckGo / Web + Trafilatura** — Zero-key web discovery and clean HTML-to-text extraction for `BL-04` and `BL-06`.
2. **Optional Enhanced Adapters (User-provided keys/URLs):**
   - **Discourse** (configurable public forum list with strict throttling).
   - **Tavily** (`TAVILY_API_KEY`) / **SearXNG** (`SEARXNG_BASE_URL`).
3. **Excluded from MVP Critical Path:**
   - **Reddit** (closed/manual API approval).
   - **Brave Search** (requires credit card for free tier).
