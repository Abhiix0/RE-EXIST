# Final MVP progress

Branch `feat/final-mvp-integration` starts at `6be83c8` (recorded `origin/main`).
Base verification on Windows and CPython 3.12.13 passed locked sync, Ruff lint
and format, strict mypy, pytest with 572 passed and 3 optional live skips,
and wheel and source distribution builds. The suite reported one optional
urllib3 SOCKS dependency warning. Checks used the temporary uv cache and a
workspace-local pytest base directory. F00.02 required zero source fixes.

Developer acceptance is next. Git history identifies the ledger updates.
See the [remaining-work audit](FINAL_MVP_AUDIT.md) and
[release readiness report](../release/MVP_RELEASE_READINESS.md). The phase
boundary test totals were 572 (F00), 576 (J00), 585 (J01), 601 (J02),
608 (J03), 617 (A18), 636 (B17) and 636 (A19) passing tests, with three
optional live skips at each boundary.

| Checkpoint | Status | Scope | Verification and commit |
| --- | --- | --- | --- |
| F00.01 | Completed | Repository audit | a601b10 · repository and contract audit |
| F00.02 | Completed | Baseline verification | 6be83c8 · 572 passed, 3 skips, build passed |
| F00.03 | Completed | Execution ledger | `700e325` · gates rerun at the F00 boundary |
| J00.01 | Completed | Relationship contracts | Typed links and source requirement verified by fixture · `2efe63e` feat(core): define cross-lifecycle relationship contracts |
| J00.02 | Completed | Strategy assessments | Eligibility, effort, confidence, and optional scoring retained · `dff776f` feat(core): define strategy-specific assessment contracts |
| J00.03 | Completed | Evidence integrity | Validate ID, URL and type before scoring, confidence or verdict attribution · `bfe821c` fix(evidence): enforce complete evidence reference integrity |
| J00.04 | Completed | Execution contracts | Document parent ownership, bounded children and parent-only persistence · `f721cf7` docs(core): establish cross-lifecycle execution contracts |
| J00.05 | Completed | Contract verification | Legacy records roundtrip with empty optional fields. Run full phase gates · `632879e` test(core): verify cross-lifecycle contract compatibility |
| J01.01 | Completed | Problem-to-repository discovery | Search actual validated cluster with repository discovery and preserve diagnostics · `a737e0f` feat(intelligence): match validated problems to repository implementations |
| J01.02 | Completed | Relationship validation | Separate metadata overlap from positive workflow capability in attributable repository documentation · `d4a692c` feat(intelligence): validate problem-to-repository relationships |
| J01.03 | Completed | Recovery candidates | Route confirmed dormant candidates to AFTERLIFE with the supplied allocation and retain partial findings · `7ac3e6c` feat(intelligence): evaluate cross-lifecycle recovery candidates |
| J01.04 | Completed | Maintained alternatives | Separate historical successor leads from active and documented workflow matches · `5e254a7` feat(intelligence): identify maintained cross-lifecycle alternatives |
| J01.05 | Completed | Repository-to-problem discovery | Derive sourced workflow hypotheses from observed repository purpose · `d89ff99` feat(intelligence): identify underlying problems behind existing software |
| J01.06 | Completed | Surviving demand | Use repository purpose as the BEFORELIFE objective and validate dated evidence · `0b58f3d` feat(beforelife): validate surviving software problem demand |
| J01.07 | Completed | Bounded coordination | Research scoped repository and problem leads, deduplicate candidates, preserve partial diagnostics · `4119f5b` feat(intelligence): coordinate bounded bidirectional opportunity discovery |
| J01.08 | Completed | Discovery evaluation | Exercised the research services with deterministic HTTP fixtures · `07ff8d7` test(intelligence): verify bidirectional opportunity discovery |
| J02.01 | Completed | Evidence reconciliation | Quarantine conflicting evidence IDs and retain original adverse observations · `fa3b9d8` feat(evidence): reconcile cross-lifecycle opportunity evidence |
| J02.02 | Completed | Strategy evaluation | Assess all nine possibilities with per-strategy evidence and explicit applicability · `4ff6d20` feat(agent): evaluate strategy-specific opportunity assessments |
| J02.03 | Completed | Eligibility | Separate unknown licensing and documented hard blockers; require referenced extension gaps · `104f284` fix(agent): enforce comparative strategy eligibility boundaries |
| J02.04 | Completed | Comparative verdict | Compare source-backed strategies without selecting by standalone scores · `b1a2912` feat(agent): synthesize evidence-backed comparative verdicts |
| J02.05 | Completed | Orchestration | Follow a validated seed across the foundations using the shared orchestrator · `1766208` feat(agent): orchestrate bidirectional cross-lifecycle investigations |
| J02.06 | Completed | Comparative dossiers | Export strategy eligibility, sources, unknowns and relationships through the existing dossier · `88464a4` feat(dossiers): assemble complete cross-lifecycle strategy comparisons |
| J02.07 | Completed | Strategy evaluation fixtures | Evaluate all nine outcomes and reject non-source-backed favorable assessments · `afb4a96` test(agent): evaluate cross-lifecycle recommendation correctness |
| J03.01 | Completed | Runtime composition | Compose both existing foundations, the shared agent, cache, and SQLite persistence · `5093703` feat(core): compose unified investigation runtime |
| J03.02 | Completed | Parent budgets | Parent request accounting and shared HTTP response bytes span child providers · `e96a910` fix(core): enforce investigation-wide cross-lifecycle budgets |
| J03.03 | Completed | Cancellation and partial results | Preserve completed relationships during cancellation and use only the seed under small budgets · `8e06946` fix(core): preserve bounded investigation lifecycle semantics |
| J03.04 | Completed | Detailed persistence | Migration 3 stores typed foundation details alongside the parent result and evidence · `78ebad6` feat(memory): persist complete cross-foundation investigation results |
| J03.05 | Completed | History and regeneration | Regenerate dossiers from original requests, results and snapshots without opening providers · `e931f24` feat(memory): unify investigation history and dossier regeneration |
| J03.06 | Completed | Runtime evaluation | Fixture-backed checks of nested limits, cleanup, migration and dossier regeneration · `5988f39` test(core): verify unified investigation runtime integration |
| A18.01 | Completed | Command architecture | Route standalone recovery through the same production provider composition · `4e58cbb` feat(cli): establish unified product command architecture |
| A18.02 | Completed | BEFORELIFE | Expose bounded problem discovery and inspection with Rich and validated JSON · `42155d2` feat(cli): expose BEFORELIFE investigation workflows |
| A18.03 | Completed | Shared agent | Expose opt-in recovery assessment and explicit model configuration · `ede3942` feat(cli): integrate shared reasoning agent workflows |
| A18.04 | Completed | EXPLORE and COMPARE | Give the linked runtime both objective and saved-investigation entry points · `cfdb0d5` feat(cli): expose cross-lifecycle exploration and comparison |
| A18.05 | Completed | Dossiers | Show and export saved dossiers with no repeat provider activity · `4f47cec` feat(cli): integrate unified opportunity dossier workflows |
| A18.06 | Completed | Preferences | Store local preference fields through versioned migration 4 · `3750e00` feat(config): implement local developer opportunity preferences |
| A18.07 | Completed | Feedback | Record and retrieve explicit feedback with the existing local store · `7a0f8bc` feat(memory): implement explicit opportunity feedback |
| A18.08 | Completed | Diagnostics | Show configuration and credential presence with no authenticated requests · `0dc897f` feat(cli): add unified configuration diagnostics |
| A18.09 | Completed | Terminal and JSON | Run the installed entry point, help and config JSON with NO_COLOR and redirected output · `4ee8747` test(cli): verify complete unified terminal workflows |
| A18.10 | Completed | CLI documentation | Document the supported command surface, review paths, configuration and phase verification · `ea869a8` docs(cli): document complete RE:EXIST product workflows |
| B17.01 | Completed | Dataset | Dated, synthetic source identities and labeled strategy outcomes · `11824f2` test(evaluation): establish unified opportunity evaluation dataset |
| B17.02 | Completed | Scoring calibration | Compare known-positive and adequately solved cases across three perturbations of the provisional weights · `7c554bb` test(scoring): evaluate and calibrate opportunity scoring |
| B17.03 | Completed | Confidence calibration | Dated demand provenance limits high confidence while technical evidence keeps its existing treatment · `9f89def` fix(scoring): incorporate demand recency into confidence assessment |
| B17.04 | Completed | Verdict evaluation | Prevent a mismatched source URL from justifying an extension · `88240d4` fix(agent): preserve strategy tradeoffs and source-backed eligibility |
| B17.05 | Blocked | Groq | No authorized key or configured model was present · `304e872` docs(evaluation): record Groq live verification constraints |
| B17.06 | Blocked | Ollama | No local endpoint and model was configured · `5f69ba4` docs(evaluation): record Ollama live verification constraints |
| B17.07 | Completed | Security | Reject credentials in HTTP URLs, unchecked redirects and misattributed dossier confirmations · `9b6eaa9` fix(security): harden research and agent execution boundaries |
| B17.08 | Completed | Lifecycle tests | Cap combined candidate slots and verify bounded CLI and dossier replay · `44730ed` fix(core): enforce aggregate candidate allocations |
| B17.09 | Completed | Live evaluation | Three anonymous GitHub tests passed and two bounded production checks recorded · `7dae868` docs(evaluation): record bounded real-world provider findings |
| B17.10 | Completed | Intelligence report | Document verified evaluation and distinguish live provider limitations · `1642d01` docs(evaluation): record final intelligence readiness assessment |
| A19.01 | Completed | PRD reconciliation | Reconcile current implementation with the original PRD and verified coverage · `3b6c41a` docs(release): reconcile final MVP requirements and implementation |
| A19.02 | Completed | Distributions | Wheel and sdist contents inspected and both installed in fresh Python 3.12 environments · `0f6d6ab` build(reexist): finalize verified package distribution |
| A19.03 | Completed | Platforms | Windows 3.12.13 and 3.13.14 passed; no general Linux or macOS runtime was available · `922ac79` test(release): verify installation and platform compatibility |
| A19.04 | Completed | Release security | Upgrade patched pytest/asyncio tooling, verify tracked-tree scan and repeat OSV lock query · `c5d6196` fix(security): resolve verified release security findings |
| A19.05 | Completed | Documentation | Install steps, provider configuration, troubleshooting and contribution review · `f0b309a` docs(reexist): finalize user and contributor documentation |
| A19.06 | Completed | Release readiness | Acceptance matrix, developer review and manual release checks · docs(release): prepare RE:EXIST MVP release readiness assessment |
