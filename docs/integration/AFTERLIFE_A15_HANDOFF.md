# AFTERLIFE A15 integration handoff

AFTERLIFE exposes a deterministic standalone CLI and an asynchronous investigation service. It supports the single-agent architecture through the existing `AfterlifeToolset` and the provisional `InvestigationResult` contract. Cross-lifecycle orchestration, shared scoring, and dossier generation need their own integration verification.

## Runtime and CLI

Construct one `open_investigation_pipeline` context per request. It owns the built-in clients, transport accounting and deadline. Supply existing configuration models to enable optional providers and set their limits. Supplying `None` disables a provider. The CLI enables the ecosystem stack by default and offers repeatable `--disable-provider` flags. A caller that directly constructs `AfterlifePipeline` with clients retains their existing lifecycle and accounting responsibilities.

```python
from reexist.afterlife.investigation import open_investigation_pipeline
from reexist.intelligence.depsdev import DepsDevConfig
from reexist.intelligence.github import GitHubConfig
from reexist.intelligence.osv import OSVConfig
from reexist.intelligence.pypi import PyPIConfig


async def investigate(request):
    async with open_investigation_pipeline(
        request,
        github=GitHubConfig.from_env(),
        pypi=PyPIConfig(),
        osv=OSVConfig(),
        depsdev=DepsDevConfig(),
    ) as pipeline:
        return await pipeline.investigate(request)
```

`run_detailed()` exposes the candidate's source assessments and provider states. Human CLI progress includes provider outcomes. Machine-readable CLI output retains the shared result schema, with structured errors and evidence. Runtime injection uses the existing provider configurations, an optional HTTPX transport factory, and the optional externally managed demand research protocol.

The request tracker counts outbound attempts across built-in providers, including retries, pages and conditional revalidation. A fresh cache hit uses no request. The context also applies a shared deadline, a default 16,000,000-byte response transfer allowance, per-response limits, and static inspection file and byte limits. Inspection reuses repository observations and pins reads to a known commit where available. Configured GitHub limits can further restrict a run. A tight request cap can be reached during inspection before ecosystem providers are queried.

The PRD terminology is available as `reexist afterlife inspect owner/repository` and the existing `investigate` spelling remains accepted. Discovery expects a positional topic. A language-only discovery mode still needs a shared CLI decision. See [README](../../README.md) for commands.

## Reusable provider interfaces

| Provider | Entry point and behavior |
| --- | --- |
| GitHub issue search | `GitHubClient.search_issues(query, options=GitHubIssueSearchOptions(...))`. Supports repository, language, state, date windows, labels, sort and explicit bounds. Each hit includes source URL, repository identity and retrieval time. Read pagination, the cap flag and errors with the records. |
| GitHub Discussions | `GitHubDiscussionsClient.list_discussions()`, `get_discussion()`, and `list_discussion_comments()`. Follow `next_cursor` for further pages. Requires a valid token for GitHub.com and applicable repository permissions. The transport has a fixed endpoint and sends fixed read-only documents. |
| PyPI | `PyPIClient.get_package(name)` returns normalized metadata, release summaries, requires-Python, yanked versions and project links. Verify that a project's links identify the repository before making a package-to-repository claim. |
| OSV | `OSVClient.query_package(name, ecosystem="PyPI", version=...)`. Use exact pins or lockfile versions where available. A package-only query informs a possible exposure assessment. An empty response records the provider's result at retrieval time. |
| deps.dev | `DepsDevClient.get_dependency_graph(system, name, version)` returns source URL, retrieval time, freshness and graph nodes. The existing `get_dependencies()` returns only the nodes. A reference graph describes its ecosystem resolution environment. |

Standalone `GitHubClient` uses its local configured request cap. Shared HTTP consumers can pass a `RequestBudgetTracker` when constructing `SharedHttpTransport`. Discussions accepts that same tracker and exposes GraphQL costs separately. Example for a joint orchestration adapter:

```python
from reexist.intelligence.github import GitHubConfig, GitHubDiscussionsClient
from reexist.tools.budget import RequestBudgetTracker


async def discussion_page(request, repository):
    tracker = RequestBudgetTracker.from_investigation_budget(request.budget)
    async with GitHubDiscussionsClient(GitHubConfig.from_env(), budget_tracker=tracker) as github:
        return await github.list_discussions(repository, page_size=20)
```

Instantiate the tracker at the shared orchestration boundary and pass it to every compatible transport. A common composition adapter for standalone GitHub REST, the AFTERLIFE runtime, and BEFORELIFE transport ownership still needs joint design. Do not count provider-reported request deltas again when the HTTP layer owns accounting.

## Evidence, persistence and errors

- Evidence records carry a source identity, collection time, epistemic status and reliability. Resolve references inside the same investigation and preserve conflicting observations with distinct source records.
- Saved CLI runs use SQLite. Public deps.dev graphs are eligible for bounded caching. Conditional revalidation retains the original retrieval timestamp and labels freshness. `--no-cache` bypasses cache reads and writes. `--no-save` avoids SQLite. The current cache does not persist GitHub, PyPI or OSV responses.
- Recognize the difference between a provider failure, a successful query with no relevant findings, and a provider that was disabled or inapplicable. GitHub issue search raises before the first page and retains earlier pages on subsequent failures. Discussions can return data and errors together.
- An incomplete shared result can have no verdict. A completed shared result still requires a verdict under the provisional contract. AFTERLIFE marks the shared result partial when the available evidence produced no recommendation.
- Cancellation propagates as `asyncio.CancelledError`. When available, `AfterlifeInvestigationCancelled.result` holds completed evidence. The CLI persists it and exits with 130.
- GitHub REST received bounded live investigation verification. PyPI, OSV and deps.dev received one live provider-level smoke query each plus composed mocked coverage. Discussions received mocked verification. [Detailed evaluation](../evaluation/AFTERLIFE_A15_EVALUATION.md)

## Integration verification still required

1. Exercise issue search, Discussions and PyPI through the BEFORELIFE public workflow using a shared request budget.
2. Verify auth scope, search and GraphQL rate handling, partial data and credential isolation with the intended deployment configuration.
3. Pass deterministic AFTERLIFE results through the single agent and verify that evidence references, uncertainty, licensing and feasibility reach scoring and dossiers.
4. Establish the common runtime ownership model and any cross-provider cache scope beyond public deps.dev graphs.
5. Decide shared CLI discovery terminology, provisional contract approvals, and the project license before a public release.

See [GitHub provider documentation](../GITHUB_INTELLIGENCE.md), [shared contracts](../CONTRACTS.md), and [A15 checkpoint ledger](../development/AFTERLIFE_PROGRESS.md).
