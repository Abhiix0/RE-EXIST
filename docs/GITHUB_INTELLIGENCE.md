# GitHub Intelligence Client (`reexist.intelligence.github`)

> **Status:** Read-only GitHub REST intelligence, bounded issue search and optional GitHub.com Discussions. The standalone AFTERLIFE workflow uses repository data for dormancy, archaeology and evidence-backed recovery.

## Architecture

The GitHub intelligence layer is organized under `src/reexist/intelligence/github/`:

- `config.py` (`GitHubConfig`): Validated Pydantic v2 configuration supporting authenticated (`GITHUB_TOKEN`) and unauthenticated access, timeouts, concurrency, pagination, and request budgets.
- `transport.py` (`GitHubTransport`, `GitHubRateLimitState`): Asynchronous HTTPX transport enforcing read-only `GET` requests, `X-GitHub-Api-Version: 2022-11-28` headers, same-origin auth isolation, bounded concurrency (`asyncio.Semaphore`), request-budget accounting, primary/secondary rate-limit handling, and bounded retries with exponential backoff and jitter.
- `models.py`: Forward-compatible (`extra="ignore"`) Pydantic v2 models for repositories, search results, commits, releases, contributors, forks, issues, issue comments, pull requests, git trees, decoded file contents, and licenses, plus `parse_repo_slug`, `validate_repo_path`, and `validate_git_ref`.
- `client.py` (`GitHubClient`): High-level async operations for discovery, history, community, and technical file/tree/license retrieval.
- `provenance.py` (`collect_repository_snapshot`, `to_investigation_error`): Maps GitHub payloads and failures onto the shared provisional `reexist.models` contracts (`EvidenceRecord`, `InvestigationError`, `PartialResultInfo`).
- `errors.py`: Structured `GitHubClientError` / `GitHubTransportError` exception hierarchy.

## Configuration & Authentication

No credentials are required for installation, tests, or unauthenticated public API calls.

| Environment Variable | Default | Purpose |
|---|---|---|
| `GITHUB_TOKEN` | `None` | Optional personal/OAuth token (`SecretStr`, masked in logs/repr) |
| `REEXIST_GITHUB_API_URL` | `https://api.github.com` | Base REST API URL (HTTPS required for non-local hosts) |
| `REEXIST_GITHUB_TIMEOUT_SECONDS` | `15.0` | Per-request HTTP timeout |
| `REEXIST_GITHUB_MAX_RETRIES` | `3` | Maximum retry attempts on transient errors/rate limits |
| `REEXIST_GITHUB_MAX_CONCURRENT_REQUESTS` | `5` | Maximum concurrent outbound requests |
| `REEXIST_GITHUB_PER_PAGE` | `30` | Default page size (1–100) |
| `REEXIST_GITHUB_MAX_PAGES` | `5` | Default pagination page cap |
| `REEXIST_GITHUB_REQUEST_BUDGET` | `50` | Maximum total HTTP attempts per transport lifecycle |
| `REEXIST_GITHUB_USER_AGENT` | `reexist/0.1.0` | Configurable `User-Agent` header |

## Supported Operations (`GitHubClient`)

- **Discovery**: `search_repositories(...)`, `get_repository(full_name)`, `get_repository_topics(full_name)`
- **History**: `list_commits(...)`, `list_releases(...)`, `list_contributors(...)`, `list_forks(...)`
- **Community**: `list_issues(...)` (filters out PRs by default), `list_issue_comments(...)`, `list_pull_requests(...)`
- **Technical**: `get_repository_tree(...)`, `get_file_content(...)`, `get_readme(...)`, `get_license(...)`
- **Snapshot & Provenance**: `collect_repository_snapshot(client, full_name, investigation_id=...)`

## Usage Example

```python
import asyncio
from reexist.intelligence.github import (
    GitHubClient,
    GitHubConfig,
    collect_repository_snapshot,
)


async def inspect_repo() -> None:
    config = GitHubConfig.from_env()
    async with GitHubClient(config) as client:
        snapshot = await collect_repository_snapshot(
            client,
            "octocat/Hello-World",
            investigation_id="inv-demo-001",
        )
        print(snapshot.provenance.is_complete, len(snapshot.evidence))


asyncio.run(inspect_repo())
```

## Rate Limits, Pagination & Request Budgets

- **Request Budget**: Every outbound HTTP attempt (initial calls, retries, and pagination pages) decrements `remaining_budget` before sending. Exhausting `request_budget` raises `GitHubBudgetExhaustedError`.
- **Rate Limits**: `GitHubTransport` parses `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset`, and `Retry-After`. Primary (`x-ratelimit-remaining: 0`) and secondary (`429` / `Retry-After`) rate limits trigger bounded sleep/backoff; exhaustion raises `GitHubRateLimitError`.
- **Pagination**: Follows `Link: <...>; rel="next"` headers up to `max_pages` and rejects any cross-origin pagination URL.

## Error Semantics & Partial Results

`to_investigation_error()` maps GitHub exceptions to shared `InvestigationError` codes (`GITHUB_AUTH_ERROR`, `GITHUB_PERMISSION_DENIED`, `GITHUB_NOT_FOUND`, `GITHUB_RATE_LIMIT`, `GITHUB_SECONDARY_RATE_LIMIT`, `GITHUB_BUDGET_EXHAUSTED`, `GITHUB_INVALID_QUERY`, `GITHUB_TIMEOUT`, `GITHUB_NETWORK_ERROR`, `GITHUB_INVALID_RESPONSE`, `GITHUB_UNSUPPORTED_OPERATION`).

`collect_repository_snapshot()` catches recoverable per-stage failures, records `InvestigationError` and `unknowns`, marks `PartialResultInfo.is_partial = True`, and preserves all evidence collected prior to failure. Missing or inaccessible data is never converted into negative findings.

## Security Boundaries

- **Read-only only**: No write endpoints (`POST`/`PUT`/`PATCH`/`DELETE`), no repository cloning, and no code execution.
- **Credential isolation**: `SecretStr` masks tokens; `Authorization` headers are sent only to the configured `base_url` origin; cross-origin redirects and pagination URLs are rejected (`follow_redirects=False`).
- **Input & payload bounds**: Repository slugs, paths, git refs, HTTP response sizes (`max_response_bytes`), and decoded base64 file sizes (`max_decoded_file_bytes`) are strictly validated and bounded. External content is treated as untrusted data.

## Known GitHub API Limitations & Unverified Assumptions

- **Search result cap**: GitHub Search REST API returns at most 1,000 results and may set `incomplete_results=True`.
- **Empty repositories & stats**: GitHub returns HTTP `409` for commits on empty repositories and HTTP `204` for empty contributor lists; both are normalized to `[]`.
- **Large git trees**: GitHub may set `truncated=True` on large repositories.
- **Unauthenticated quotas**: Unauthenticated IP-based limits (60 req/hr; 10 search req/min) may throttle heavy discovery.
- **Offline CI**: Mandatory CI tests use `httpx.MockTransport`; live GitHub API behavior is assumed from official REST API `2022-11-28` documentation unless explicitly verified via live smoke testing.

## Optional Live Smoke Testing

Live network tests are skipped by default. To run the optional smoke test against `octocat/Hello-World`:

```bash
REEXIST_RUN_LIVE_GITHUB_TESTS=1 uv run pytest tests/integration/test_github_client_integration.py -k live
```

## Phase A02 Prerequisites

Before starting Phase A02 (AFTERLIFE dormancy classification, technical archaeology, and ecosystem adapters):
1. Jointly review and lock `reexist.models` (Phase P01).
2. Add PyPI, `deps.dev`, and OSV read-only adapters under `reexist.intelligence`.
3. Build AFTERLIFE dormancy classification and archaeology analyzers on top of `GitHubClient` and `GitHubRepositorySnapshot`.


## Cross-repository issue search

Use `await client.search_issues("compatibility", options=GitHubIssueSearchOptions(language="Python", state="open", max_results=25))`. The typed result includes issue bodies when supplied, repository slugs, source URLs, and retrieval timestamps. Options support repository, language, state, labels, creation and update windows, ordering and page bounds. The client adds `is:issue` and filters out pull request records.

Read `pagination.has_more`, `pagination.incomplete_results`, and `provider_cap_hit` alongside the returned records. A provider failure before any page raises the typed GitHub error. Later failures return acquired records and populate `errors`. Public lexical search can run anonymously within GitHub's search bucket. When called through a composed GitHub client, pages and retries also consume the investigation budget. [GitHub REST Search API](https://docs.github.com/en/rest/search/search#search-issues-and-pull-requests).

## GitHub Discussions

`GitHubDiscussionsClient` offers `list_discussions`, `get_discussion` and `list_discussion_comments` for GitHub.com. Supply an authorized token in the existing `GitHubConfig`. The standard CLI investigation continues to accept anonymous REST access. Pass an existing `RequestBudgetTracker` when using Discussions from an investigation. Paginate with the previous page's `next_cursor` and check `availability` and `errors` before interpreting missing records. The client reports GitHub's returned GraphQL point cost and remaining capacity separately from outbound requests. Comment listing covers top-level comments.

Mocked tests verify fixed read-only documents, authorization boundaries, partial responses, pagination and budget behavior. Live GraphQL verification remains pending because no token was available during A15. [Discussions API](https://docs.github.com/en/graphql/guides/using-the-graphql-api-for-discussions) · [GraphQL authentication](https://docs.github.com/en/graphql/guides/forming-calls-with-graphql) · [Rate limits](https://docs.github.com/en/graphql/overview/rate-limits-and-query-limits-for-the-graphql-api).
