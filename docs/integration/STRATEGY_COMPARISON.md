# Strategy comparison review

The shared orchestrator supports a linked research factory for EXPLORE and
COMPARE. With a repository seed it uses historical purpose to direct BEFORELIFE
research. With a problem seed it searches for candidate implementations and
directs AFTERLIFE to a verified dormant target. The existing standalone entry
points remain available to callers. The production runtime will supply the
linked factory in J03.

`agent/strategy_assessments.py` assembles the evidence and feasibility for each
strategy. The verdict resolver checks eligibility, available evidence,
comparative coverage and contradictions before selecting a strategy. Known
permission restrictions block recovery and absent permission remains an
uncertainty. A verified maintained option needs workflow evidence before it
can support an extension. Tests cover source identity conflicts, missing
assessments, licensing states and an adequate existing solution.

The selected strategy and rejected alternatives are stored as typed result
fields and exported by the existing dossier assembly pipeline. Review
`agent/orchestrator.py`, `scoring/verdicts.py` and `dossiers/assembly.py`. Run
`uv run pytest tests/unit/test_comparative_strategies.py
tests/unit/test_linked_orchestrator.py tests/unit/test_dossiers.py` for an
offline review. These fixtures show deterministic behavior and do not measure
recommendation accuracy for live providers. Weights remain provisional.
