"""Deterministic COMPARE synthesis over published foundation results."""

from __future__ import annotations

from reexist.models import ConfidenceLevel, EvidenceRecord, InvestigationResult, InvestigationStatus
from reexist.models.investigation import ComparisonSynthesis


def _source_key(item: EvidenceRecord) -> tuple[str, str]:
    return str(item.source_url), " ".join(item.claim.casefold().split())


class CrossEvidenceSynthesizer:
    """Link shared observations and preserve disputes for downstream scoring."""

    def synthesize(
        self, beforelife: InvestigationResult | None, afterlife: InvestigationResult | None
    ) -> ComparisonSynthesis:
        left = beforelife.evidence if beforelife else []
        right = afterlife.evidence if afterlife else []
        shared_keys = {_source_key(item) for item in left} & {_source_key(item) for item in right}
        by_claim: dict[str, set[bool]] = {}
        for item in [*left, *right]:
            by_claim.setdefault(_source_key(item)[1], set()).add(item.is_contradictory)
        records = {item.evidence_id: item for item in [*left, *right]}
        disputes = [
            item.to_reference()
            for item in records.values()
            if item.is_contradictory or len(by_claim[_source_key(item)[1]]) > 1
        ]
        shared = [
            item.to_reference()
            for item in {_source_key(item): item for item in left}.values()
            if _source_key(item) in shared_keys
        ]
        uncertainties = [
            f"{name} has incomplete or insufficient evidence."
            for name, result in (("BEFORELIFE", beforelife), ("AFTERLIFE", afterlife))
            if (
                result is None
                or result.status is not InvestigationStatus.COMPLETED
                or result.confidence is ConfidenceLevel.INSUFFICIENT
                or not result.evidence
            )
        ]
        if disputes:
            uncertainties.append("Counterevidence requires review against its sources.")

        bl_verdict = beforelife.verdict if beforelife else None
        al_verdict = afterlife.verdict if afterlife else None
        if bl_verdict is not None and al_verdict is not None:
            if bl_verdict == al_verdict:
                rationale = f"Both foundations provisionally recommend {bl_verdict.value.upper()}."
            else:
                rationale = (
                    f"BEFORELIFE proposes {bl_verdict.value.upper()}; "
                    f"AFTERLIFE proposes {al_verdict.value.upper()}. "
                    "The strategies require comparison on demand, feasibility and eligibility."
                )
        else:
            rationale = "A two-sided strategy recommendation is unavailable."
        if shared:
            rationale += f" {len(shared)} shared source claim(s) do not add independent support."
        if disputes:
            rationale += " Conflicting or adverse evidence remains unresolved."
        return ComparisonSynthesis(
            rationale=rationale,
            beforelife_verdict=bl_verdict,
            afterlife_verdict=al_verdict,
            contradictory_evidence=disputes,
            shared_evidence=shared,
            uncertainties=uncertainties,
        )
