# B13 opportunity assessment

`AgentOrchestrator.investigate()` returns the existing structured fields
`score_breakdown`, `confidence_assessment` and `opportunity_verdict`, along with
matching top-level values. Both foundation factories remain injectable.
Standalone pipelines emit provisional findings. The standalone AFTERLIFE CLI
continues to use its existing entry point.

| Dimension | Weight | Signals |
|---|---:|---|
| Demand evidence | 25% | Typed creation demand, or independent community reports with explicit surviving-use or compatibility signals. Known recency increases the score. Direct counterevidence is retained. |
| Unmet need | 20% | Evaluated gaps or an unresolved problem. Adequate alternatives reduce suitability. |
| Technical feasibility | 20% | The foundation's feasible, conditional or infeasible status. |
| Competitive differentiation | 15% | Documented gaps and coverage by alternatives. |
| Engineering effort feasibility | 10% | Bounded estimates expressed in days, weeks or months. |
| Long-term usefulness | 10% | Repeated demand or explicit maintenance and ecosystem risks. |

An unscored dimension stays null and appears in `missing_dimensions`. A partial
rubric uses a neutral contribution of 50 for each unknown dimension and rounds
the total to an integer. A wholly unknown rubric has no total. The bands and
weights are provisional and have not been calibrated on a live evaluation set.
Package presence and generic repository activity alone do not establish demand.
Dimension rationales cite source IDs from the investigation when available.

Confidence measures independent observations, reliability, diversity, coverage
and contradiction. Copies and repeated sources or known authors count once.
Candidate scores and licensing or technical gates are separate. The resolver
handles all nine PRD verdicts and preserves supporting references and unknowns.
Absent evidence calls for INVESTIGATE. A documented blocker or demonstrated poor
suitability can support PASS.

EXPLORE and COMPARE assess each foundation's strategy on its own evidence,
licensing and technical status. The combined findings may lower confidence in a
strategy. The selected strategy contributes the published score and feasibility.
COMPARE also retains its B12 cross-evidence synthesis and both provisional
proposals. When a budget cannot be split under the shared schema's lower bounds,
BEFORELIFE runs with the original budget and the result records the omitted
AFTERLIFE work as partial.

The existing JSON and SQLite paths round-trip these fields, including partial
results. B16 dossiers consume those published fields for Markdown and JSON.
Unified CLI routing and empirical calibration remain roadmap work.
[Dossier handoff](../integration/DOSSIER_HANDOFF.md) · [B12 model execution](B12_HANDOFF.md)

Run `uv run pytest` for offline checks. Targeted coverage lives in
`tests/unit/test_scoring.py` and `tests/integration/test_scoring_integration.py`.
