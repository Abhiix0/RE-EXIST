# AFTERLIFE Execution Ledger

Authoritative checkpoint ledger for AFTERLIFE (`A01R` through `A16`). Commit hashes are recorded from actual Git history.

## Status Legend
`PENDING` | `IN PROGRESS` | `COMPLETE` | `ALREADY COMPLETE` | `BLOCKED` | `DEFERRED WITH JUSTIFICATION`

## Baseline
- **Starting Branch**: `feat/afterlife-github-client` (from `main` @ `bf7620d`)
- **A01 Completion Commit**: `507588c`
- **A01R.01 Verified Baseline**: `101 passed, 1 skipped` (91% GitHub client coverage), Ruff/mypy/`uv build` passing.

## Checkpoint Ledger

| Phase | Checkpoint | Status | Commit | Summary |
|---|---|---|---|---|
| A01R | A01R.01 | COMPLETE | — | Verified baseline (`101 passed, 1 skipped`, Ruff/mypy/build green) |
| A01R | A01R.02 | COMPLETE | — | Live GitHub smoke test passed (`octocat/Hello-World`); no compatibility fixes needed |
| A01R | A01R.03 | COMPLETE | `26ce2ee` | Documented provider feasibility, competitive overlap, and Python-first MVP boundaries |
| A02 | A02.01 | COMPLETE | `6eb7cc6` | Defined AFTERLIFE discovery contracts (`DiscoveryRequest`, `RepositoryFilter`, `DiscoveryCandidate`, `DiscoveryResult`) |
| A02 | A02.02 | COMPLETE | `0e20269` | Implemented bounded search strategy builder (`build_search_strategies`, `sanitize_search_term`) |
| A02 | A02.03 | COMPLETE | `921f8fa` | Implemented deduplicated candidate collection (`collect_candidates`) with budget & error handling |
| A02 | A02.04 | COMPLETE | `58e88cd` | Implemented deterministic candidate filtering & prioritization (`prioritizer.py`) |
| A02 | A02.05 | COMPLETE | `602acf5` | Implemented `RepositoryDiscoveryService` with end-to-end mocked tests |
| A03 | A03.01 | COMPLETE | `d08abfd` | Defined maintenance signal and dormancy assessment contracts (`afterlife.dormancy.models`) |
| A03 | A03.02 | COMPLETE | `03a4d87` | Implemented deterministic maintenance activity analyzer (`extract_maintenance_signals`) |
| A03 | A03.03 | COMPLETE | `d869a65` | Implemented explainable dormancy classification policy (`classify_dormancy`) |
| A03 | A03.04 | COMPLETE | `1b6befc` | Implemented contradiction detection (`detect_maintenance_contradictions`) |
| A03 | A03.05 | COMPLETE | `ec6b82c` | Added dormancy evaluation suite and documented classification policy |
| A04 | A04.01 | COMPLETE | `cb724c5` | Implemented chronological `build_repository_timeline` with provenance |
| A04 | A04.02 | COMPLETE | `33d9634` | Implemented `extract_project_lifecycle` for purpose & lifecycle extracts |
| A04 | A04.03 | COMPLETE | `f6075c6` | Implemented fork & successor intelligence (`analyze_forks_and_successors`) |
| A04 | A04.04 | COMPLETE | `39519d5` | Implemented `HistoricalArchaeologyService` with partial-result preservation |
| A05 | A05.01 | COMPLETE | `9534bd7` | Defined surviving demand contracts (`afterlife.demand.models`) |
| A05 | A05.02 | COMPLETE | `1875370` | Implemented GitHub community demand analyzer (`analyze_community_demand`) |
| A05 | A05.03 | COMPLETE | `345a823` | Implemented read-only PyPI metadata provider (`reexist.intelligence.pypi`) |
| A05 | A05.04 | COMPLETE | `2b1be44` | Implemented demand deduplication & quality (`deduplicate_demand_observations`) |
| A05 | A05.05 | COMPLETE | `8275039` | Implemented `SurvivingDemandService` combining GitHub, PyPI, and optional web provider |
| A06 | A06.01 | COMPLETE | `7232b5a` | Implemented bounded static inspection planner (`plan_static_inspection`) |
| A06 | A06.02 | COMPLETE | `bf32ef2` | Implemented repository structure analyzer (`analyze_repository_structure`) |
| A06 | A06.03 | COMPLETE | `98ae947` | Implemented safe Python manifest & lockfile parsers (`parse_manifest_file`) |
| A06 | A06.04 | COMPLETE | `92ebada` | Implemented bounded Python AST static analyzer (`analyze_python_source`) |
| A06 | A06.05 | COMPLETE | `621ca4f` | Implemented non-executing test & CI structure assessor (`assess_testing_and_ci`) |
| A06 | A06.06 | COMPLETE | `e05e6a5` | Implemented `TechnicalArchaeologyService` with bounded read-only inspection |
| A07 | A07.01 | COMPLETE | `4f5e101` | Implemented normalized dependency inventory (`build_dependency_inventory`) |
| A07 | A07.02 | COMPLETE | `ea94027` | Implemented read-only deps.dev v3 ecosystem provider (`reexist.intelligence.depsdev`) |
| A07 | A07.03 | COMPLETE | `188011f` | Implemented dependency health & migration risk analyzer (`assess_dependency_health`) |
| A07 | A07.04 | COMPLETE | `1006e94` | Implemented read-only OSV vulnerability provider (`reexist.intelligence.osv`) |
| A07 | A07.05 | COMPLETE | `6c29d95` | Implemented dependency vulnerability assessor (`assess_dependency_vulnerabilities`) |
| A07 | A07.06 | COMPLETE | `fbc1359` | Implemented evidence-backed license assessor (`assess_repository_license`) |
| A08 | A08.01 | COMPLETE | `87e0b9e` | Defined recovery feasibility contracts & shared adapter (`afterlife.recovery.models`) |
| A08 | A08.02 | COMPLETE | `3ae03d8` | Implemented recovery blocker detection (`detect_recovery_blockers`) |
| A08 | A08.03 | COMPLETE | `e589304` | Implemented modernization roadmap builder (`build_modernization_roadmap`) |
| A08 | A08.04 | COMPLETE | `79c0bf4` | Implemented recovery strategy tradeoff comparison (`compare_recovery_strategies`) |
| A08 | A08.05 | COMPLETE | `ebb2c33` | Implemented `assess_recovery` synthesis service |
| A09 | A09.01 | COMPLETE | `2690024` | Defined AFTERLIFE investigation service contracts (`afterlife.investigation.models`) |
| A09 | A09.02 | COMPLETE | `2517bf4` | Implemented `ExecutionBudgetCoordinator` across stages |
| A09 | A09.03 | COMPLETE | `3122086` | Implemented `AfterlifePipeline` end-to-end deterministic workflow |
| A09 | A09.05 | COMPLETE | `b1d0c72` | Implemented `to_shared_investigation_result` shared result adapter |
| A09 | A09.06 | COMPLETE | `1adfc6b` | Added end-to-end mocked pipeline integration tests |
| A10 | A10.01 | COMPLETE | `ae27123` | Implemented versioned SQLite database & migrations (`SQLiteDatabase`) |
| A10 | A10.02 | COMPLETE | `cb70f96` | Implemented `InvestigationRepository` & `EvidenceRepository` (A10.02/A10.03) |
| A10 | A10.03 | ALREADY COMPLETE | — | `EvidenceRepository` implemented alongside `InvestigationRepository` in `repositories.py` |
| A10 | A10.04 | COMPLETE | `20fa046` | Implemented bounded, credential-safe `ProviderCache` |
| A10 | A10.05 | COMPLETE | `6907368` | Added SQLite resilience tests & local storage documentation |
| A11 | A11.01–A11.05 | COMPLETE | `4a83ca6` | Implemented `reexist` CLI (`afterlife investigate/discover`, `history list/show/evidence/export/delete`) |
| A12 | A12.01–A12.05 | COMPLETE | `d2057e9` | Added curated 6-case evaluation dataset, optional live eval, and security audit tests |
| A13 | A13.01–A13.03 | COMPLETE | `c48e71e` | Exposed `AfterlifeToolset`, cross-foundation handoff tests, and integration docs |
| A14 | A14.01–A14.03 | COMPLETE | `1f33b27` | Verified packaging, updated docs, and recorded release-readiness audit |

## Next Checkpoint
`COMPLETE — AFTERLIFE A01R–A14 finished; awaiting joint P01/agent integration and license approval.`

## A15 integration and hardening

| Checkpoint | Status | Verification and limitations |
| --- | --- | --- |
| A15.01 | COMPLETE | Ruff lint and format and mypy passed. Pytest: 200 passed, 2 skipped, 2 collection warnings. Build, help and version verified. Findings recorded in [the integration audit](A15_INTEGRATION_AUDIT.md). |
| A15.02 | COMPLETE | Shared provider composition and teardown. Targeted tests: 6 passed. Full suite: 204 passed, 2 skipped, 2 collection warnings. Ruff lint and format and mypy passed. Budget and deadlines are tracked under A15.03, default activation under A15.04, cache under A15.07 and evidence under A15.10. |
| A15.03 | COMPLETE | The composed runtime enforces shared attempt and response byte limits, deadlines and bounded static inspection. Regressions cover concurrent providers, retries, pagination, cache reuse, cancellation and partial evidence. Directly injected clients retain their own configuration. Follow-up verification: 22 targeted passed, 237 passed overall, 2 optional skips and 0 warnings. |
| A15.04 | COMPLETE | CLI defaults initialize GitHub, PyPI, OSV and deps.dev with optional opt-outs. Mocked CLI runs verify actual provider calls, recoverable failure and persisted evidence. Human progress and detailed results expose provider outcomes. No general web provider is enabled by default. Follow-up verification: 22 targeted passed and all mandatory gates passed. |
| A15.05 | COMPLETE | Exact Python dependency versions can contribute a deps.dev reference graph and source evidence, independent of PyPI latest-version metadata. Downstream usage remains unmeasured. Targeted: 12 passed. Full suite: 213 passed, 2 skipped, 2 collection warnings. Ruff, format and mypy passed. [Provider API](https://docs.deps.dev/api/v3/#getdependencies). |
| A15.06 | COMPLETE | Reused history commits, issues and README. Archaeology tree and file requests share the observed commit ref. Compared the org/tool fixture against 699f265 with retries disabled. Both runs completed and GitHub requests fell from 13 to 10. Targeted: 9 passed. Full suite: 213 passed, 2 skipped, 2 collection warnings. Ruff, format and mypy passed. |
| A15.07 | COMPLETE | Normal saved investigations cache public deps.dev graphs. Restart reuse, TTL and ETag revalidation, bypass and original evidence timestamps verified. An equivalent second run made zero graph requests after one on the first run. GitHub, PyPI and OSV caching remain outside this path. Targeted: 13 passed. Full suite: 214 passed, 2 skipped, 2 collection warnings. Ruff, format and mypy passed. |
| A15.08 | COMPLETE | Typed lexical GitHub issue search with filters, PR exclusion, pagination and partial results. Verified API semantics against official docs and mocked search and rate-limit cases. Targeted: 13 passed. Full suite: 218 passed, 2 skipped, 2 collection warnings. Ruff, format and mypy passed. |
| A15.09 | COMPLETE | Optional GitHub.com Discussions client with fixed read-only GraphQL queries, cursor pagination, partial results, credential isolation and rate telemetry. Standalone; callers pass a shared request tracker. Live compatibility pending because GITHUB_TOKEN was absent. Targeted: 9 passed. Full suite: 226 passed, 2 skipped, 2 collection warnings. Ruff, format and mypy passed. |
| A15.10 | COMPLETE | Added tree, PyPI and license evidence, observation-specific commit, manifest and OSV IDs, and recovery references. Contradictory license observations round-trip through SQLite. Failed license queries retain uncertainty. Missing recommendations remain partial without a fabricated verdict. Targeted: 17 passed. Full suite: 226 passed, 2 skipped, 2 collection warnings. Ruff, format and mypy passed. |
| A15.11 | COMPLETE | Public CLI and composed service fixtures exercise provider invocation, budget exhaustion, partial failure, cache and reopened storage, license and vulnerability evidence, malicious content and active cancellation. Cancelled runs retain checkpoint evidence and the CLI saves it. Targeted: 21 passed. Full suite: 231 passed, 2 skipped, 2 collection warnings. Ruff, format and mypy passed. |
| A15.12 | COMPLETE | Eight public HEAD references verified and evaluation fixtures expanded. Initial GitHub rate limit was recorded. Four bounded live GitHub runs then obtained evidence, and separate live PyPI, OSV and deps.dev requests succeeded. Evaluation: 6 passed, 1 optional skip. Full suite: 232 passed, 2 skipped, 2 collection warnings. Ruff, format and mypy passed. |
| A15.13 | COMPLETE | Composed response streaming and byte bounds, GitHub path encoding and redirect redaction, safe terminal output, and collection warnings resolved. Targeted: 35 passed. Full suite: 235 passed, 2 skipped, 0 warnings. Ruff, format and mypy passed. Locked runtime pip-audit reported no known vulnerabilities. Historical Gitleaks result was one synthetic fixture. |
| A15.14 | COMPLETE | Reconciled documentation and delivered the integration handoff. Ruff lint and format, mypy, locked sync and build passed. Full suite: 237 passed, 2 optional skips and 0 warnings. Integration, evaluation and CLI selection: 34 passed and 2 optional skips. A fresh wheel environment returned version 0.1.0 and passed root and inspect help. |

### A15 commit references

| Checkpoint | Commit |
| --- | --- |
| A15.01 | `bdda4ee` |
| A15.02 | `cc00ff4` |
| A15.03 | `95f9fb4`, `3d41cfa`, `dc6c2f1` |
| A15.04 | `fa74d8d`, `dc6c2f1` |
| A15.05 | `699f265` |
| A15.06 | `51f50f9` |
| A15.07 | `f93c7d1` |
| A15.08 | `d8a8a3e` |
| A15.09 | `3deafab` |
| A15.10 | `345e1ff` |
| A15.11 | `636bf43` |
| A15.12 | `bdfbbb6` |
| A15.13 | `ad77b4b` |
| A15.14 | See `docs(integration): finalize verified AFTERLIFE integration handoff` in Git history. |

[Integration handoff](../integration/AFTERLIFE_A15_HANDOFF.md) · [Evaluation](../evaluation/AFTERLIFE_A15_EVALUATION.md)

## A16 standalone finalization

Branch: `feat/afterlife-finalization`, created from `main` at `38daca0`.
No `develop` branch existed, so the verified merge commit is the integration
baseline.

| Checkpoint | Status | Verification and limitations |
| --- | --- | --- |
| A16.01 | COMPLETE | Verified 237 passed, 2 optional live skips, 0 warnings; Ruff lint and format, strict mypy and `uv build` passed. Strict JSON was parsed with Python's `json` module for discover, history list/show/evidence and export. [Baseline record](A16_STANDALONE_BASELINE.md). |
| A16.02 | COMPLETE | Added explicit `DiscoveryIntent` (`revival`, `active`, `broad`, `explicit`) and dormancy-aware strategies for inactive, archived, mature low-activity, historically adopted and domain-relevant dormant repositories. Explicit targets are preserved. Full suite: 252 passed, 2 skipped, 0 warnings. Commit `45b7629`. |
| A16.03 | COMPLETE | Discovery priority now includes labelled objective relevance, language, metadata completeness, modest adoption, bounded inactivity and archival signals, plus a `priority_scope="discovery"` marker. Popularity and inactivity cannot stand in for opportunity suitability. Full suite: 252 passed, 2 skipped. Commit `3323448`. |
| A16.04 | COMPLETE | GitHub searches above the 1,000-result cap now receive up to four bounded contiguous date partitions, constrained by remaining request budget and deduplicated across strategies. Diagnostics retain cap, partition and partial-search information. Full suite: 252 passed, 2 skipped. Commit `13c11b9`. |
| A16.05 | COMPLETE | Expanded deterministic dormancy evaluation to cover explicit discontinuation with a recent-push contradiction, metadata-only `updated_at` churn, stable/complete heuristic boundaries with high issue pressure, and the active-versus-dormant matrix. Full suite: 260 passed, 2 skipped. Commit `93b74ad`. |
| A16.06 | COMPLETE | `EXTEND` is now only recommended for active projects with independent unmet-need demand evidence; activity alone yields `PRESERVE`. Low-activity projects without demand evidence require `INVESTIGATE`. `RecoveryAssessment` carries `is_preliminary` and an explicit rationale, projected into the shared verdict rationale. Full suite: 260 passed, 2 skipped. Commit `cb3a0ce`. |
| A16.07 | COMPLETE | Added 12 mocked provider/evidence-integrity tests plus live assertions for unique IDs, HTTPS URLs, non-empty extracts and matching investigation IDs. A bounded manual live run of `pallets/click` completed with 32 evidence records, 0 duplicate IDs, 0 invalid URLs and no errors; the optional live suite passed 5/5 tests, with the 25-request evaluation stopping partially and the 6-request discovery returning 5 live revival candidates. Commit `db11518`. |
| A16.08 | COMPLETE | Expanded lifecycle coverage verifies restart persistence, evidence round-trip and deletion, JSON export, deps.dev cache reuse and bypass, request and duration exhaustion, provider opt-out, missing repositories, cancellation persistence, transport cleanup and `--no-save`. Full suite: 289 passed, 3 optional live skips. Commits `44fb091`, `ade2b74`. |
| A16.09 | BLOCKED (live) | `GITHUB_TOKEN` is absent, so live GraphQL Discussions verification cannot run. The client refuses tokenless/origin-mismatched calls without a network request, and mocked coverage retains pagination, budget, denial and redirect-safety checks. [Verification status](A16_DISCUSSIONS_VERIFICATION.md). |
| A16.10 | COMPLETE | Final readiness assessment, live metrics, limitations and merge-gate status recorded in the [A16 readiness report](A16_READINESS_REPORT.md). Final gates: Ruff and format clean, strict mypy passed, 289 passed with 3 optional live skips, `uv sync --locked` and `uv build` succeeded. No push or merge performed. |

## A17 terminal presentation

Branch `feat/rich-cli` starts at `b2648c7` (A16 and B13 present, 15 commits ahead of the locally recorded `origin/main`). Baseline on Windows with CPython 3.12.13: locked sync, Ruff lint and format, strict mypy (130 source files), pytest (542 passed, 3 optional live skips), and wheel and sdist builds passed. The default uv cache was unavailable in the sandbox. Verification used a temporary uv cache and a workspace pytest base temp. Optional live tests stayed disabled.

| Checkpoint | Verification | Commit subject |
| --- | --- | --- |
| A17.01 | Locked sync, Rich import, Ruff lint and format, strict mypy and full pytest. | `chore(cli): add Rich terminal rendering dependency` |
| A17.02 | Literal Rich panel smoke test and full regression checks. | `feat(cli): establish reusable terminal presentation system` |
| A17.03 | Help, alias, and argument error regression tests plus full verification. | `feat(cli): improve command help and navigation` |
| A17.04 | Reported stage transitions, redirected output and cancellation coverage plus full verification. | `feat(cli): render live investigation stage progress` |
| A17.05 | Mocked CLI discovery renders ranking scope, identity and missing activity plus full verification. | `feat(cli): render explainable repository discovery results` |
| A17.06 | Human inspection fixture checks evidence and preliminary findings plus full verification. | `feat(cli): render structured investigation findings` |
| A17.07 | Mocked shared transport confirms request counts, provider limits and disabled/budget-limited outcomes. | `feat(cli): visualize provider and investigation diagnostics` |
| A17.08 | History and evidence round trips, interactive deletion and documented automation covered. | `feat(cli): improve investigation history and evidence views` |
| A17.09 | Partial cancellation retains CLI findings and SQLite evidence, and invalid provider config redacts input. | `feat(cli): improve error and partial-result presentation` |
| A17.10 | Narrow ASCII, NO_COLOR, forced-color redirection and untrusted control text covered. | `fix(cli): harden terminal rendering and compatibility` |
| A17.11 | JSON parser coverage for every command, receipts, partial results and cancellation. | `test(cli): verify terminal rendering and JSON compatibility` |
| A17.12 | Terminal architecture, recorded PowerShell examples and command reference. | `docs(cli): document shared terminal presentation system` |

### A17 verification and handoff

Each checkpoint passed Ruff lint, the Ruff format check, strict mypy and
the full pytest suite. Focused checks covered real stage transitions,
discovery reasoning, investigation evidence, cache and budget reporting,
history confirmation, cancellation, terminal escaping, and JSON parsing.

| Checkpoint | Commit | Full pytest result |
| --- | --- | --- |
| A17.01 | `dc6807a` | 542 passed, 3 optional live skips |
| A17.02 | `8c96ac0` | 543 passed, 3 optional live skips |
| A17.03 | `6012c9a` | 545 passed, 3 optional live skips |
| A17.04 | `5ccd7f4` | 546 passed, 3 optional live skips |
| A17.05 | `25da09c` | 546 passed, 3 optional live skips |
| A17.06 | `a95b215` | 547 passed, 3 optional live skips |
| A17.07 | `0c42da3` | 547 passed, 3 optional live skips |
| A17.08 | `8536999` | 548 passed, 3 optional live skips |
| A17.09 | `e043a8a` | 549 passed, 3 optional live skips |
| A17.10 | `4a1e66d` | 551 passed, 3 optional live skips |
| A17.11 | `ccda056` | 552 passed, 3 optional live skips |

The A17 merge candidate passed locked sync, Ruff lint and format, strict mypy
for 137 source files, and pytest with 552 passed and 3 optional live skips on
Windows with CPython 3.12.13. The A17.12 documentation and CLI smoke checkpoint
also passed 13 targeted tests. `uv build` produced the wheel and source
distribution from the cached build dependencies.

PowerShell CLI smoke tests used a temporary SQLite database and mocked
provider traffic. An interactive Windows pseudo-terminal rendered
truecolor stage updates, and PowerShell's JSON parser read redirected
history output. Linux, macOS and live provider rendering checks are
outside this verification run. The suite recorded one urllib3 optional
SOCKS dependency warning.

Rich 15.0.0, markdown-it-py 4.4.0 and mdurl 0.1.2 were added to the lockfile.
This checkpoint requires zero SQLite migrations. Detailed terminal reports
and provider measurements are available during standalone inspection.
Saved history uses the shared result and evidence already stored in SQLite.

Integration review starts from the shared-agent checkout at `b2648c7`.
J-A requires A17 and B16 integration and joint approval of cross-lifecycle
contracts. [Terminal guide](../integration/TERMINAL_PRESENTATION.md)
