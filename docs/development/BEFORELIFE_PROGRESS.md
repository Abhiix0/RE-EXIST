# BEFORELIFE Progress Ledger

**Branch:** `feat/beforelife-engine` (branched from `751e223`)
**Scope:** Phases B01–B10 (Stopped at Merge Gate B10)

| Checkpoint | Description | Status | Notes |
|---|---|---|---|
| **Preflight** | Repository inspection, `uv sync --locked`, `ruff`, `mypy`, `pytest` (237 passed, 2 skipped), `uv build` | Done | `751e223` (base) |
| **B01.01** | Architecture reconciliation & progress ledger | Done | `38e20b1` |
| **B01.02** | Typed web research provider interfaces (`reexist.tools.research`) | Done | `ec05b2a` |
| **B01.03** | Bounded `DDGSWebSearchProvider` | Done | `d724711` |
| **B01.04** | SSRF-safe `PublicWebRetriever` over `SharedHttpTransport` | Done | `4f222e7` |
| **B01.05** | `TrafilaturaContentExtractor` + untrusted text sanitization | Done | `1f6c89e` |
| **B01.06** | `BeforelifeIntelligenceGateway` consuming GitHub/PyPI/deps.dev | Done | `163df4b`, `3bdeea2` |
| **B02.01** | Discovery contracts (`DiscoveryCandidate`, `ProblemObservation`) | Done | `3966c59` |
| **B02.02** | Multi-strategy discovery (`BeforelifeDiscoveryService`, HN, SE) | Done | `134c6a5`, `4e668e6` |
| **B02.03** | Deterministic `ObservationExtractor` | Done | `938681d` |
| **B03.01** | `ObservationDeduplicator` (canonical URLs + fingerprints + Jaccard) | Done | `dc5b82c` |
| **B03.02** | Explainable `ProblemClusterer` | Done | `23d92e5`, `36c8480` |
| **B03.03** | Clustering & evidence-independence validation tests | Done | `623aaa5` |
| **B04.01–02** | `DemandValidator` (recency, diversity, contradictory/resolved cues) | Done | `826099b`, `36c8480` |
| **B05.01–02** | `SolutionDiscoveryService` (`AlternativeSolution` normalization) | Done | `94b0eb2` |
| **B06.01–02** | `CompetitiveGapAnalyzer` | Done | `df6c03a` |
| **B07.01–02** | `AdversarialValidator` & `PASS`/`INVESTIGATE` rejection | Done | `02b792a` |
| **B08.01–02** | `CreationFeasibilityAnalyzer` (effort ranges, risks, cost blockers) | Done | `d3b4c67` |
| **B09.01–02** | `MVPPlanner` & prioritized `CreationRoadmapItem`s | Done | `4875d3e`, `c8738e2` |
| **B10.01–06** | `BeforelifePipeline`, `open_beforelife_pipeline`, SQLite persistence, evaluation suite & handoff | Done | Current commit(s) |

## B16 unified dossiers

Branch `feat/dossiers` starts at the recorded `origin/main` commit `d146454`.
Windows CPython 3.12.13 preflight passed locked sync, Ruff lint and format,
strict mypy, pytest with 552 passed and 3 optional live skips, and both builds.
Checks used the temporary uv cache and a workspace-local pytest base directory.

| Checkpoint | Verification and findings | Commit subject |
| --- | --- | --- |
| B16.01 | Reviewed rubric, independence, eligibility and all nine strategies. Added failed and cancelled execution regressions. [Assessment audit](ASSESSMENT_AUDIT.md) | `docs(scoring): audit assessment semantics and calibration requirements` |
| B16.02 | Versioned local dossier model validates and round-trips all four modes. | `feat(dossiers): define unified opportunity dossier contracts` |
| B16.03 | Deterministic projection preserves recorded assessment authority, evidence and unknowns. | `feat(dossiers): implement shared evidence-backed dossier assembly` |
| B16.04 | Creation projection covers persisted problem and demand plus source-linked detailed workflows. | `feat(dossiers): assemble creation opportunity assessments` |
| B16.05 | Real mocked AFTERLIFE pipeline feeds repository findings, with explicit persisted-data fallback. | `feat(dossiers): assemble repository recovery assessments` |
| B16.06 | EXPLORE and COMPARE preserve existing proposals and evidence links with explicit foundation coverage. | `feat(dossiers): assemble cross-foundation strategy comparisons` |
| B16.07 | Validates complete citation identity, resolves duplicate IDs, and preserves counterevidence and timestamps. | `fix(dossiers): enforce source-traceable evidence integrity` |
| B16.08 | Deterministic Markdown presents recommendations, roadmaps and source records with literal untrusted text. | `feat(dossiers): implement structured Markdown export` |
| B16.09 | Versioned JSON revalidates after credential redaction and preserves canonical evidence links. | `feat(dossiers): implement validated JSON export` |
| B16.10 | Offline pipeline and agent evaluation covers SQLite, coverage, uncertainty, and both export formats. | `test(dossiers): verify dossier correctness and export compatibility` |
| B16.11 | Public API, persistence, existing Rich integration and evaluation handoff. [Dossier handoff](../integration/DOSSIER_HANDOFF.md) | `docs(dossiers): document unified dossier integration interfaces` |

### B16 verification and integration

| Checkpoint | Commit | Full pytest result |
| --- | --- | --- |
| B16.01 | `9ff4531` | 554 passed and 3 optional live skips |
| B16.02 | `f296949` | 558 passed and 3 optional live skips |
| B16.03 | `ceb67c1` | 559 passed and 3 optional live skips |
| B16.04 | `15a198b` | 560 passed and 3 optional live skips |
| B16.05 | `8b2b2e9` | 561 passed and 3 optional live skips |
| B16.06 | `ed673e1` | 563 passed and 3 optional live skips |
| B16.07 | `a641065` | 564 passed and 3 optional live skips |
| B16.08 | `eb1fd49` | 565 passed and 3 optional live skips |
| B16.09 | `b759509` | 566 passed and 3 optional live skips |
| B16.10 | `e22e5db` | 572 passed and 3 optional live skips |

The B16 merge candidate passed locked sync, Ruff lint and format, strict
mypy for 145 source files, 22 focused tests, and the full suite with 572
passed and 3 optional live skips. `uv build` produced both distributions.

The dossier evaluation used the standalone pipelines with mocked provider
traffic and the existing agent with injected foundation fixtures. Combined
results preserved distinct supporting and contradictory records through
SQLite and both exporters. Complete execution with absent evidence retained
INSUFFICIENT confidence and INVESTIGATE. The round-trip evaluation aligned
the recovery repository URL type with the existing GitHub model.

A PowerShell smoke run parsed the versioned JSON export from synthetic
SQLite data and rendered the Markdown through the existing Rich console.
Verification was offline on Windows CPython 3.12.13. The suite carried the
baseline urllib3 optional SOCKS dependency warning.

B16 adds a local dossier schema and export API. It requires zero SQLite
migrations and zero new dependencies. J-B requires the integrated A17 and
B16 baseline and joint approval of cross-lifecycle interfaces.
