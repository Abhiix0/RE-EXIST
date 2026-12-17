# Unified dossier handoff

B16 provides a deterministic report for BEFORELIFE, AFTERLIFE, EXPLORE, and
COMPARE. The dossier records the investigation status, the published
assessment, and the available source evidence. It can be assembled from an
existing SQLite result using the public dossier package.

## Public interfaces

| Interface | Input and result |
| --- | --- |
| `assemble_dossier(result, *, objective=None, target_repository=None, beforelife_details=None, afterlife_details=None)` | Accepts an `InvestigationResult` and returns an `OpportunityDossier`. Optional arguments supply the original objective and target and the detailed outputs from the same investigation. |
| `render_markdown(dossier)` | Returns a UTF-8-ready Markdown document with evidence labels, source records, and investigation timestamps. |
| `render_json(dossier)` | Returns a validated JSON document with `schema_version` 1. `OpportunityDossier.model_validate_json()` reads that document. |

The schema includes identity, mode, timing, status and coverage, objective,
executive summary, score and breakdown, confidence, strategy and authority,
feasibility, alternatives, risks, assumptions, unknowns, next actions, and
the evidence catalog. Null fields mark unavailable assessments. Read empty
collections alongside investigation coverage, since a completed assessment
can also have an empty collection. A recorded score of zero and an explicit
negative eligibility finding remain distinct values.

A strategy with a shared `OpportunityVerdict` has `basis="shared_agent"`.
A standalone proposal has `basis="preliminary"`. Always render investigation
status alongside the recommendation. A partial comparison can preserve a
recorded recommendation and useful evidence from its completed stages. The
comparison's `coverage` describes reported foundation execution. Its optional
`ComparisonSynthesis` retains proposals and unresolved evidence as supplied by
the existing orchestrator.

## Evidence and export handling

- Citation validation checks the evidence ID, source URL, and source type
  against the result's evidence collection. Repeated identical records collapse
  to one entry. Conflicting records with the same ID are omitted with an
  integrity entry. Missing and mismatched citations are omitted from the
  narrative links and appear in `evidence_issues`. Counterevidence with distinct
  IDs retains its source, retrieval time, and contradictory flag.
- Combined results may carry evidence IDs tied to the original foundation
  investigations. SQLite can rebind their parent investigation IDs. The
  catalog uses the evidence actually included in the result in either case.
- The exporters use a dedicated report schema and omit provider configuration,
  exception messages, and error details. They redact recognized credential patterns in prose,
  URL userinfo, and supported sensitive query and fragment parameters. Normal
  public URLs are retained. Markdown escapes markup and terminal control or
  formatting characters in source content.
- The dossier reflects the recorded assessment. A citation integrity issue
  qualifies traceability. It does not trigger rescoring or a new verdict.

## Persistence and CLI integration

Persist the original investigation through `InvestigationRepository.save_result`.
A saved result can be rendered again using its persisted evidence. Use the
known request objective and target repository, or the corresponding history
summary values, when assembling a dossier. The SQLite migration count for
B16 is zero.

```python
from pathlib import Path

from rich.markdown import Markdown

from reexist.cli.presentation import make_console
from reexist.dossiers import OpportunityDossier, assemble_dossier, render_json, render_markdown


def show_dossier(repository, investigation_id, objective=None, target_repository=None):
    result = repository.get_result(investigation_id)
    if result is None:
        raise LookupError(f"Investigation {investigation_id} is unavailable.")
    dossier = assemble_dossier(result, objective=objective, target_repository=target_repository)
    make_console().print(Markdown(render_markdown(dossier), hyperlinks=False))
    return dossier


def export_dossier(dossier: OpportunityDossier, destination: Path) -> None:
    destination.write_text(render_json(dossier), encoding="utf-8")
```

A live AFTERLIFE inspection can capture `AfterlifeInvestigationOutput` through
the existing `on_details` callback. A BEFORELIFE caller with
`BeforelifeInvestigationOutput` from `run_detailed()` can pass it alongside the
adapted result. The original detail snapshot supplies source-linked workflows,
roadmap items, and granular repository observations. Archived results retain
the shared findings and evidence. The combined result alone does not attribute
each merged risk or alternative to a foundation, and only publishes the
selected score and feasibility. Separate captured details can augment the
report where available.

## Verification and next gate

A PowerShell smoke run assembled the saved synthetic investigation, wrote
both export files, parsed the JSON, and previewed the Markdown with the
existing Rich console. The parser printed the schema version, investigation ID,
and evidence count.

```text
JSON schema 1 | inv-001 | 1 evidence record
```

The mandatory tests use offline fixtures through the standalone pipelines,
the existing agent, and SQLite. They cover all four dossier modes, missing
assessments, partial and cancelled results, comparison uncertainty,
contradictory evidence, citation integrity, and Markdown and JSON export.

```console
uv run pytest tests/unit/test_dossiers.py tests/integration/test_dossier_exports.py tests/integration/test_beforelife_pipeline.py
```

The assessment weights remain provisional. Cross-lifecycle discovery and richer
per-strategy comparison require the approved J-A and J-B integration contracts.
See the [assessment audit](../development/ASSESSMENT_AUDIT.md) and
[progress ledger](../development/BEFORELIFE_PROGRESS.md).
