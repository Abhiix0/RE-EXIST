# AFTERLIFE A15 integration audit

Baseline branch `feat/afterlife-github-client` at `0580e7b1420a5c5224b27f7ee0c339c1a29621e1`. The index and working tree were clean. Git warned that the sandbox could not read the user-level ignore file.

## Baseline verification

| Check | Result |
| --- | --- |
| Locked sync | Passed, 26 packages resolved and checked. Required approval to read the existing uv cache. |
| Ruff lint | Passed. |
| Ruff format | Failed on trailing blank lines in AFTERLIFE tools and the optional live evaluation test. |
| mypy | Passed for 91 source files. |
| pytest | 200 passed, 2 optional live skips, 2 collection warnings in 2.52 seconds on Python 3.13.13. The first run produced eight temporary-directory setup errors. A workspace-local base temp and pytest cache resolved them. |
| Build | Source distribution and universal wheel built. The sandboxed attempt could not fetch Hatchling. The approved run succeeded. |
| CLI | Existing environment reported version 0.1.0 and showed AFTERLIFE and history commands. Isolated wheel installation remains pending. |

## Investigation path

The CLI passes an investigation request and GitHub configuration to the investigate command. The command constructs GitHub, runs the pipeline and saves the shared result through the SQLite investigation repository. The pipeline runs discovery, history and dormancy, technical archaeology, demand, dependency and vulnerability assessment, licensing and recovery. Its adapter packages evidence and findings for persistence. The existing CLI lifecycle test substitutes a pipeline and verifies storage. The current detailed pipeline fixture supplies its own PyPI and OSV clients separately from CLI initialization.

## Findings

| ID and status | Severity | Reproduction and root cause | Resolution and regression | Shared dependency |
| --- | --- | --- | --- | --- |
| A15-CLI verified | High | Follow `cli/commands.py` into `AfterlifePipeline(gh)`. The default call omits every optional provider even though the workflow accepts them. | Compose providers at the investigation boundary. Assert actual provider invocation and teardown from the public entry point. | Maintain client and pipeline compatibility. |
| A15-BUDGET verified | High | Trace `run_detailed` through discovery and the provider transports. Only discovery request usage is recorded by the workflow coordinator, archaeology receives fixed 15-file and 15-request limits, and ecosystem clients count requests independently. | Share transport accounting and derive inspection limits from remaining capacity. Verify concurrent final-slot use, retries, pagination, deadlines and partial results. | Existing request tracker and HTTP transport. |
| A15-DEPS verified | High | Search for `self._depsdev` in the workflow. The constructor stores it, but the dependency health call receives only PyPI. | Pass deps.dev into applicable assessments and preserve contradictory observations. Assert actual endpoint invocation and provider error states. | Dependency and provenance contracts. |
| A15-REUSE verified by call trace | Medium | Compare `history/service.py` and `investigation/workflow.py`. Both fetch the README and the same 15-commit window. Issue windows differ. Demand receives issue and PR lists from the workflow. | Reuse equivalent observations with their provenance and completeness. Measure mock request counts before and after. | GitHub snapshot models. |
| A15-CACHE verified | High | Search `ProviderCache` references. The cache is implemented and tested in memory, but no normal provider retrieval references it. CLI persistence stores results after execution. | Connect provider retrieval to bounded persistent caching with identity isolation and original timestamps. Verify restart, expiry, bypass and accounting. | SQLite and provider transport. |
| A15-ISSUES absent capability | Medium | Inspect GitHub public client operations. Repository search and repository-scoped issue listing exist. Cross-repository issue search is absent. | Implement bounded typed Search API access. Verify PR filtering, pagination and incomplete results. | Public provider surface for BEFORELIFE. |
| A15-DISCUSSIONS absent capability | Medium | Search provider source for GraphQL and discussion operations. No GitHub Discussions client is present. | Verify official GraphQL behavior and implement optional bounded read operations. Test permissions, partial responses and rate costs. | GitHub authentication and shared HTTP policy. |
| A15-EVIDENCE verified omission, dangling references pending reproduction | High | In `investigation/workflow.py`, early discovery failure returns no top-level evidence and final aggregation only consumes candidate reports. License and dependency health do not contribute independent records to candidate aggregation. The deduplicator keeps the first record per ID. | Exercise stage references against persisted evidence and preserve discovery observations and material provenance. Add round-trip and contradiction tests. | Shared evidence and result contracts. |
| A15-LEDGER verified | Low | Compare the A10 and A14 ledger rows against Git history. Both report completion with pending commit references. | Reconcile historical references during handoff. Verify against Git history. | None. |
| A15-PACKAGE baseline working | Low | Build artifacts were produced and the installed workspace CLI returned help and version. | Complete isolated wheel smoke test at phase boundary. | Packaging metadata. |
| A15-QUALITY verified | Low | Ruff identifies two trailing-blank-line failures. Pytest collects imported `TestAndCIAssessment` in two test modules and emits warnings. | Fix the formatter violations as a commit-gate prerequisite. Remove collection warnings during quality cleanup. Verify both gates directly. | None. |

Runtime provider counts, cache effectiveness, live compatibility, coverage and investigation timing remain unmeasured. Requests duplicated by identical GitHub method calls were established by source trace. Transport-level before-and-after counts belong to A15.06.
