# Cross-lifecycle execution contracts

`InvestigationRequest` describes the objective and top-level limits.
`AgentOrchestrator` owns mode routing, the lifecycle of the combined run and its
final `InvestigationResult`. Each foundation keeps its public pipeline entry
point. Discovery services receive explicit inputs and run through those entry
points. They never call the orchestrator or persist independent child records.

## Resources

- The parent run owns its absolute deadline and the remaining request, token
  and candidate capacity. A child allocation caps one operation and fits
  within the parent’s remaining capacity. Starting another pipeline cannot
  renew parent capacity. Transport accounts outbound attempts, including
  retries, pagination and redirects when the provider exposes those attempts.
- Count candidate evaluations once per unique repository or problem. Static
  file and byte limits remain enforced where repository content is collected.
  Cache lookups reuse the existing store and attributable cache hits do not
  count as outbound requests.
- The composition entry point owns provider and transport lifetimes. Context
  managers close sessions on normal completion, errors, deadlines and
  cancellation. Cancel outstanding work and await its cleanup before returning.
- A child can return completed findings alongside an error, budget limit or
  cancellation. Mark unfinished stages in `PartialResultInfo`. Retain evidence
  already collected and distinguish an unattempted stage from a negative result.

## Findings and storage

`CrossLifecycleDiscovery` carries typed relationships and maintained
alternatives. Each `StrategyAssessment` retains its own evidence, uncertainty,
blockers and optional score. `EvidenceReference` identifies a record through
its ID, source URL and source type. Resolve these against the combined evidence
before attributing a claim. The original record retains retrieval time and
other source metadata.

The existing SQLite store owns persistence for the parent result. Save it once
after assembling evidence, foundation assessments and detail, and strategy
comparisons. Child findings can be retained in the parent record and used for
dossier regeneration. Missing detail from older records is represented explicitly.
Add a versioned migration when a database schema change is required. The
optional relationship and strategy fields in the existing result JSON need
no schema change.

The current orchestrator partitions request and token limits between foundation
requests. J03 verifies and enforces shared runtime ownership for child discovery,
transport, deadlines, retries and persistence.
