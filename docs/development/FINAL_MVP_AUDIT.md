# Final MVP implementation audit

The integration starts from `6be83c8`, the clean checkout at the locally
recorded `origin/main`. It includes A17 and B16. The existing pipelines,
provider clients, Rich components, agent, scoring rubric, and dossier
exporters are the implementation base.

| Area | Observation in the checkout | Work remaining |
| --- | --- | --- |
| Standalone research | `BeforelifePipeline` and `AfterlifePipeline` assemble detailed results and preserve partial evidence. | Preserve these entry points as combined research grows. |
| Relationships | `AgentOrchestrator._run_foundations` dispatches both foundations from a split request. Compare synthesis links overlapping claims and contradictions after execution. | Use findings from each foundation to guide research in the other and record the evidence for each relationship. |
| Strategy assessment | `_assess_combined` evaluates each foundation and attaches the selected score, confidence and verdict to the combined result. | Preserve strategy-specific assessments, eligibility, and reasons for rejection. |
| Evidence integrity | Dossier export validates source URL and type. Scoring confidence and verdict citation lookup still match references by ID. | Use complete reference checks where the decision consumes evidence. |
| Runtime | The standalone compositions own their clients. Split budgets bound the two initial invocations. | Make parent ownership explicit before adding nested research and verify aggregate usage and cleanup. |
| Persistence | Versioned SQLite stores `InvestigationResult` JSON, evidence, feedback rows and cache entries. Detailed AFTERLIFE output can be captured during execution for dossiers. | Retain detail and strategy provenance in saved combined runs and verify reopening older records. |
| CLI | Argparse exposes AFTERLIFE and local history. Rich renders progress and findings. The dossier package exports Markdown and JSON separately. | Extend the current CLI to consume the shared runtime and saved dossier inputs. Add local preferences, feedback and credential-safe diagnostics. |
| Calibration | Deterministic fixtures exercise all nine verdicts. The confidence evaluator counts independent evidence and contradictions. | Measure calibration and recency with representative evidence before tuning weights or thresholds. |
| Release | Mandatory CI checks Ruff, mypy, pytest and package builds on Ubuntu. Prior reports describe optional provider checks. | Verify the current package and installed CLI in isolation. Record actual platform, provider and security coverage. |

See [architecture](../ARCHITECTURE.md), [contracts](../CONTRACTS.md),
[assessment audit](ASSESSMENT_AUDIT.md), and
[dossier handoff](../integration/DOSSIER_HANDOFF.md).
