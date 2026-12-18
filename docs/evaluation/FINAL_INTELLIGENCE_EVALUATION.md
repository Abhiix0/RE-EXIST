# Final intelligence evaluation

## Evaluation inputs and results

The dated deterministic dataset is
`tests/evaluation/final_mvp_cases.json` and provides fixture identities and
expected outcomes. It covers all nine verdicts, affirmative and adverse
cases, incomplete evidence and contradiction. It exercises the comparative
resolver with supplied applicability labels. The standalone foundation and
linked orchestration fixtures cover separate stages. The 11 labeled cases passed. Fixture identities are
synthetic and do not substantiate real-world opportunity claims.

The scoring sensitivity check transfers ±0.05 weight between demand and
unmet need. A strong creation case ranks above its adequately solved
counterpart throughout. Entirely unassessed inputs remain unscored. This
small comparison leaves the PRD weights provisional.

The confidence check separates demand recency from technical verification,
reuses the existing demand window, and treats missing source identity or
publication dates as uncertainty. The verdict evaluator requires a
source-backed gap before recommending EXTEND. Existing permission and
feasibility blockers remain decisive for recovery. Partial and contradictory
cases can retain findings and return INVESTIGATE.

## Provider verification

See [provider verification](FINAL_PROVIDER_VERIFICATION.md) for actual
live and fixture outcomes. Groq and Ollama remain optional. Mandatory
verification needs no credentials or paid inference.

## Research security

The regression suite checks safe static repository analysis, provider
transport limits, SQLite parameter binding, unsafe terminal content and
dossier export. Shared HTTP rejects URL userinfo and excludes it from
diagnostics. Public webpage retrieval refuses transports with unchecked
redirects. Source verification at the resolver and dossier boundaries uses
record identity and original provenance.

The security regressions also verify that a dossier downgrades a confirmed
relationship after an essential citation loses provenance.

Public webpage DNS validation is separate from transport resolution and does
not pin the validated address. DDGS provider internals are accounted as API
invocations. Provider quotas, source availability and source freshness vary.
Fixed allocations can exhaust a research stage when the parent has unused capacity.
The evaluation does not establish real-world recommendation error rates.

Review `scoring/confidence.py`, `scoring/verdicts.py`,
`agent/cross_lifecycle_research.py` and `agent/model_executor.py`. Run
`uv run pytest tests/evaluation tests/unit/test_scoring.py
tests/unit/test_final_security.py` for offline reproduction.
