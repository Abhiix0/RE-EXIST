# Final MVP progress

Branch `feat/final-mvp-integration` starts at `6be83c8` (recorded `origin/main`).
Base verification on Windows and CPython 3.12.13 passed locked sync, Ruff lint
and format, strict mypy, pytest with 572 passed and 3 optional live skips,
and wheel and source distribution builds. The suite reported one optional
urllib3 SOCKS dependency warning. Checks used the temporary uv cache and a
workspace-local pytest base directory. F00.02 required zero source fixes.

Phases proceed in order. Each phase depends on the preceding acceptance checks.
The next implementation checkpoint is A19.01. Commit subjects and hashes in Git
identify the ledger updates. See the [remaining-work audit](FINAL_MVP_AUDIT.md).

| Checkpoint | Status | Scope | Verification and commit |
| --- | --- | --- | --- |
| F00.01 | Completed | Repository audit | a601b10 · repository and contract audit |
| F00.02 | Completed | Baseline verification | 6be83c8 · 572 passed, 3 skips, build passed |
| F00.03 | Completed | Execution ledger | This ledger commit · gates rerun at the F00 boundary |
| J00.01 | Completed | Relationship contracts | Typed links and source requirement verified by fixture · feat(core): define cross-lifecycle relationship contracts |
| J00.02 | Completed | Strategy assessments | Eligibility, effort, confidence, and optional scoring retained · feat(core): define strategy-specific assessment contracts |
| J00.03 | Completed | Evidence integrity | Validate ID, URL and type before scoring, confidence or verdict attribution · fix(evidence): enforce complete evidence reference integrity |
| J00.04 | Completed | Execution contracts | Document parent ownership, bounded children and parent-only persistence · docs(core): establish cross-lifecycle execution contracts |
| J00.05 | Completed | Contract verification | Legacy records roundtrip with empty optional fields. Run full phase gates · test(core): verify cross-lifecycle contract compatibility |
| J01.01 | Completed | Problem-to-repository discovery | Search actual validated cluster with repository discovery and preserve diagnostics · feat(intelligence): match validated problems to repository implementations |
| J01.02 | Completed | Relationship validation | Separate metadata overlap from positive workflow capability in attributable repository documentation · feat(intelligence): validate problem-to-repository relationships |
| J01.03 | Completed | Recovery candidates | Route confirmed dormant candidates to AFTERLIFE with the supplied allocation and retain partial findings · feat(intelligence): evaluate cross-lifecycle recovery candidates |
| J01.04 | Completed | Maintained alternatives | Separate historical successor leads from active and documented workflow matches · feat(intelligence): identify maintained cross-lifecycle alternatives |
| J01.05 | Completed | Repository-to-problem discovery | Derive sourced workflow hypotheses from observed repository purpose · feat(intelligence): identify underlying problems behind existing software |
| J01.06 | Completed | Surviving demand | Use repository purpose as the BEFORELIFE objective and validate dated evidence · feat(beforelife): validate surviving software problem demand |
| J01.07 | Completed | Bounded coordination | Research scoped repository and problem leads, deduplicate candidates, preserve partial diagnostics · feat(intelligence): coordinate bounded bidirectional opportunity discovery |
| J01.08 | Completed | Discovery evaluation | Exercised the research services with deterministic HTTP fixtures · test(intelligence): verify bidirectional opportunity discovery |
| J02.01 | Completed | Evidence reconciliation | Quarantine conflicting evidence IDs and retain original adverse observations · feat(evidence): reconcile cross-lifecycle opportunity evidence |
| J02.02 | Completed | Strategy evaluation | Assess all nine possibilities with per-strategy evidence and explicit applicability · feat(agent): evaluate strategy-specific opportunity assessments |
| J02.03 | Completed | Eligibility | Separate unknown licensing and documented hard blockers; require referenced extension gaps · fix(agent): enforce comparative strategy eligibility boundaries |
| J02.04 | Completed | Comparative verdict | Compare source-backed strategies without selecting by standalone scores · feat(agent): synthesize evidence-backed comparative verdicts |
| J02.05 | Completed | Orchestration | Follow a validated seed across the foundations using the shared orchestrator · feat(agent): orchestrate bidirectional cross-lifecycle investigations |
| J02.06 | Completed | Comparative dossiers | Export strategy eligibility, sources, unknowns and relationships through the existing dossier · feat(dossiers): assemble complete cross-lifecycle strategy comparisons |
| J02.07 | Completed | Strategy evaluation fixtures | Evaluate all nine outcomes and reject non-source-backed favorable assessments · test(agent): evaluate cross-lifecycle recommendation correctness |
| J03.01 | Completed | Runtime composition | Compose both existing foundations, the shared agent, cache, and SQLite persistence · feat(core): compose unified investigation runtime |
| J03.02 | Completed | Parent budgets | Parent request accounting and shared HTTP response bytes span child providers · fix(core): enforce investigation-wide cross-lifecycle budgets |
| J03.03 | Completed | Cancellation and partial results | Preserve completed relationships during cancellation and use only the seed under small budgets · fix(core): preserve bounded investigation lifecycle semantics |
| J03.04 | Completed | Detailed persistence | Migration 3 stores typed foundation details alongside the parent result and evidence · feat(memory): persist complete cross-foundation investigation results |
| J03.05 | Completed | History and regeneration | Regenerate dossiers from original requests, results and snapshots without opening providers · feat(memory): unify investigation history and dossier regeneration |
| J03.06 | Completed | Runtime evaluation | Fixture-backed checks of nested limits, cleanup, migration and dossier regeneration · test(core): verify unified investigation runtime integration |
| A18.01 | Completed | Command architecture | Route standalone recovery through the same production provider composition · feat(cli): establish unified product command architecture |
| A18.02 | Completed | BEFORELIFE | Expose bounded problem discovery and inspection with Rich and validated JSON · feat(cli): expose BEFORELIFE investigation workflows |
| A18.03 | Completed | Shared agent | Expose opt-in recovery assessment and explicit model configuration · feat(cli): integrate shared reasoning agent workflows |
| A18.04 | Completed | EXPLORE and COMPARE | Give the linked runtime both objective and saved-investigation entry points · feat(cli): expose cross-lifecycle exploration and comparison |
| A18.05 | Completed | Dossiers | Show and export saved dossiers with no repeat provider activity · feat(cli): integrate unified opportunity dossier workflows |
| A18.06 | Completed | Preferences | Store local preference fields through versioned migration 4 · feat(config): implement local developer opportunity preferences |
| A18.07 | Completed | Feedback | Record and retrieve explicit feedback with the existing local store · feat(memory): implement explicit opportunity feedback |
| A18.08 | Completed | Diagnostics | Show configuration and credential presence with no authenticated requests · feat(cli): add unified configuration diagnostics |
| A18.09 | Completed | Terminal and JSON | Run the installed entry point, help and config JSON with NO_COLOR and redirected output · test(cli): verify complete unified terminal workflows |
| A18.10 | Completed | CLI documentation | Document the supported command surface, review paths, configuration and phase verification · docs(cli): document complete RE:EXIST product workflows |
| B17.01 | Completed | Dataset | Dated, synthetic source identities and labeled strategy outcomes · test(evaluation): establish unified opportunity evaluation dataset |
| B17.02 | Completed | Scoring calibration | Compare known-positive and adequately solved cases across three perturbations of the provisional weights · test(scoring): evaluate and calibrate opportunity scoring |
| B17.03 | Completed | Confidence calibration | Dated demand provenance limits high confidence while technical evidence keeps its existing treatment · fix(scoring): incorporate demand recency into confidence assessment |
| B17.04 | Completed | Verdict evaluation | Prevent a mismatched source URL from justifying an extension · fix(agent): preserve strategy tradeoffs and source-backed eligibility |
| B17.05 | Blocked | Groq | No authorized key or configured model was present · docs(evaluation): record Groq live verification constraints |
| B17.06 | Blocked | Ollama | No local endpoint and model was configured · docs(evaluation): record Ollama live verification constraints |
| B17.07 | Completed | Security | Reject credentials in HTTP URLs, unchecked redirects and misattributed dossier confirmations · fix(security): harden research and agent execution boundaries |
| B17.08 | Completed | Lifecycle tests | Cap combined candidate slots and verify bounded CLI and dossier replay · fix(core): enforce aggregate candidate allocations |
| B17.09 | Completed | Live evaluation | Three anonymous GitHub tests passed and two bounded production checks recorded · docs(evaluation): record bounded real-world provider findings |
| B17.10 | Completed | Intelligence report | Document verified evaluation and distinguish live provider limitations · docs(evaluation): record final intelligence readiness assessment |
| A19.01 | Completed | PRD reconciliation | Reconcile current implementation with the original PRD and verified coverage · docs(release): reconcile final MVP requirements and implementation |
| A19.02 | Completed | Distributions | Wheel and sdist contents inspected and both installed in fresh Python 3.12 environments · build(reexist): finalize verified package distribution |
| A19.03 | Completed | Platforms | Windows 3.12.13 and 3.13.14 passed; no general Linux or macOS runtime was available · test(release): verify installation and platform compatibility |
| A19.04 | Completed | Release security | Upgrade patched pytest/asyncio tooling, verify tracked-tree scan and repeat OSV lock query · fix(security): resolve verified release security findings |
| A19.05 | Completed | Documentation | Install steps, provider configuration, troubleshooting and contribution review · docs(reexist): finalize user and contributor documentation |
| A19.06 | Pending | Release readiness | — |
