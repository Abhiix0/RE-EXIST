# B16 assessment audit

B16 consumes the B13 assessment products. The audit used the local
`origin/main` at `d146454`, including the integrated A17 CLI.

| Area | Verified behavior |
| --- | --- |
| Unknown versus negative | The six rubric dimensions keep insufficient information null. The total uses a neutral 50 contribution for an unknown dimension and stays null when all six are unknown. Established infeasibility, sufficient alternatives, and explicit adverse demand evidence can lower a dimension. |
| Evidence independence | Confidence counts qualifying observations and inferences once per evidence ID, canonical URL, known author on a host, content hash, or repeated extract. Only verified observations with at least moderate reliability qualify for the reliable-source count. |
| Eligibility | Explicit legal or technical blockers can produce PASS. Unknown eligibility limits positive recommendations. PRESERVE and INVESTIGATE can describe safe next steps without a positive eligibility decision. |
| Recommendation authority | Standalone pipelines supply provisional proposals. The orchestrator attaches an `OpportunityVerdict`, a separate confidence assessment, and the rubric. A dossier can display the recorded decision and its provenance without rescoring. |
| Incomplete execution | Partial results can retain a candidate strategy and completed observations. Failed and cancelled execution take precedence in the resolver and produce INVESTIGATE, even with otherwise favorable observations. |
| Strategy coverage | The existing deterministic matrix exercises BUILD, REVIVE, MODERNIZE, REIMAGINE, EXTEND, PROTOTYPE, INVESTIGATE, PRESERVE and PASS. Integration tests cover the four agent modes and SQLite round trips. |

## Observed limitations

- Critical-source checks and preferred verdict citations match evidence IDs.
  A mismatched source URL or type on a reference can pass those checks when
  the ID is valid. B16 validates the full reference tuple for dossier exports.
- Confidence has a deterministic source-diversity threshold and derives
  missing information from reported unknowns and partial status. It has no
  distinct recency adjustment. A source marked as adverse may still be a
  reliable observation.
- The resolver's execution guard explicitly covers FAILED and CANCELLED.
  Consumers of PENDING, IN_PROGRESS, and PARTIAL results must retain the
  investigation status when presenting a recorded decision.
- COMPARE carries provisional proposals and evidence links. The combined
  record keeps the selected score and feasibility, and combines risks and
  alternatives. It does not publish a complete assessment for each evaluated
  strategy. The combined resolver uses score as one tie-break.
- Weights, thresholds, coverage assumptions and effort bands are provisional.
  Existing fixtures verify deterministic semantics. Empirical calibration
  requires a dated, source-traceable evaluation set with negative, ambiguous
  and contradictory cases.

The scorer, evaluator, and resolver remain the assessment authorities.
See [B13 opportunity assessment](../agent/B13_HANDOFF.md).
