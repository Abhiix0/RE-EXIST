"""Evaluate labeled deterministic opportunity decisions without contacting providers."""

import json
from pathlib import Path

import pytest

from reexist.models import ConfidenceAssessment, EvidenceRecord, InvestigationResult, UnifiedVerdict
from reexist.models.investigation import StrategyAssessment
from reexist.scoring import VerdictResolver

_DATA = json.loads(Path(__file__).with_name("final_mvp_cases.json").read_text(encoding="utf-8"))


@pytest.mark.evaluation
@pytest.mark.parametrize("case", _DATA["cases"], ids=lambda case: case["id"])
def test_labeled_cross_foundation_verdicts(case) -> None:
    evidence = EvidenceRecord.model_validate(
        {
            "evidence_id": case["id"],
            "investigation_id": "eval",
            "source_url": case["url"],
            "source_type": "documentation",
            "claim": case["description"],
            "extract": case["description"],
            "published_at": f"{_DATA['as_of']}T00:00:00Z",
        }
    )
    assessment = StrategyAssessment.model_validate(
        {
            "strategy": case["strategy"],
            "foundation": (
                case["foundation"] if case["foundation"] in {"beforelife", "afterlife"} else None
            ),
            "applicability": case["applicability"],
            "rationale": case["description"],
            "evidence_refs": [evidence.to_reference()],
            "blockers": ["Permission unavailable."] if case["applicability"] == "blocked" else [],
        }
    )
    fallback = StrategyAssessment.model_validate(
        {
            "strategy": "investigate",
            "applicability": "eligible",
            "rationale": "Review the unresolved evidence and constraints.",
        }
    )
    result = InvestigationResult.model_validate(
        {
            "request_id": "eval",
            "mode": "compare",
            "status": "completed",
            "summary": case["description"],
            "verdict": "investigate",
            "started_at": f"{_DATA['as_of']}T00:00:00Z",
            "completed_at": f"{_DATA['as_of']}T00:00:00Z",
            "evidence": [evidence],
            "strategy_assessments": [assessment, fallback],
        }
    )
    confidence = ConfidenceAssessment.model_validate(
        {
            "level": "moderate",
            "source_reliability_summary": "Fixture provenance and status were established.",
            "independent_evidence_count": 1,
            "contradiction_count": case["contradictions"],
            "rationale": "Fixture coverage is specified.",
        }
    )
    assert VerdictResolver().resolve_comparison(result, confidence).verdict is UnifiedVerdict(
        case["expected"]
    )
