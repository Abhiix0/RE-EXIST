"""Individual strategy assessments over the evidence gathered by both foundations."""

from collections.abc import Iterable

from reexist.evidence.references import EvidenceIndex
from reexist.models import (
    EvidenceReference,
    InvestigationMode,
    InvestigationResult,
    InvestigationStatus,
    UnifiedVerdict,
)
from reexist.models.cross_lifecycle import CrossLifecycleDiscovery, RelationshipStatus
from reexist.models.investigation import StrategyApplicability, StrategyAssessment

_CREATION = frozenset({UnifiedVerdict.BUILD, UnifiedVerdict.REIMAGINE, UnifiedVerdict.PROTOTYPE})
_RECOVERY = frozenset({UnifiedVerdict.REVIVE, UnifiedVerdict.MODERNIZE, UnifiedVerdict.PRESERVE})


def _resolved(
    index: EvidenceIndex, references: Iterable[EvidenceReference]
) -> list[EvidenceReference]:
    resolved = {
        record.evidence_id: record.to_reference()
        for ref in references
        if (record := index.resolve(ref)) is not None
    }
    return list(resolved.values())


def evaluate_strategies(
    result: InvestigationResult,
    beforelife: InvestigationResult,
    afterlife: InvestigationResult,
) -> list[StrategyAssessment]:
    """Describe which strategies are supported, inapplicable or still unproven."""
    discovery = result.cross_lifecycle or CrossLifecycleDiscovery()
    index = EvidenceIndex(result.evidence)
    return [
        _assess_strategy(strategy, beforelife, afterlife, discovery, index)
        for strategy in UnifiedVerdict
    ]


def _assess_strategy(
    strategy: UnifiedVerdict,
    beforelife: InvestigationResult,
    afterlife: InvestigationResult,
    discovery: CrossLifecycleDiscovery,
    index: EvidenceIndex,
) -> StrategyAssessment:
    source = beforelife if strategy in _CREATION or strategy is UnifiedVerdict.EXTEND else afterlife
    creation = beforelife.beforelife_assessment
    competitors = creation.competitors if creation else None
    demand = creation.demand if creation else None
    context_verdict = source.opportunity_verdict
    feasibility = source.feasibility or (
        creation.feasibility if creation and source is beforelife else None
    )
    refs = _resolved(
        index,
        [
            *(context_verdict.key_evidence_refs if context_verdict else []),
            *(feasibility.evidence_refs if feasibility else []),
        ],
    )
    counterevidence = _resolved(
        index,
        [
            *(demand.contradictory_evidence_refs if demand else []),
            *(record.to_reference() for record in source.evidence if record.is_contradictory),
        ],
    )
    relationship = next(
        (link for link in discovery.relationships if link.status is RelationshipStatus.CONFIRMED),
        None,
    )
    sufficient = bool(competitors and competitors.existing_solutions_sufficient is True)
    applicable = not (
        (strategy in _CREATION and creation is None)
        or (strategy in _RECOVERY and not afterlife.evidence)
        or (strategy is UnifiedVerdict.EXTEND and not discovery.maintained_alternatives)
    )
    supports = bool(context_verdict and context_verdict.verdict is strategy and refs)
    complete = source.status is InvestigationStatus.COMPLETED
    rationale = (
        context_verdict.rationale
        if supports and context_verdict
        else "Evidence does not currently justify this strategy."
    )
    if strategy is UnifiedVerdict.INVESTIGATE:
        applicable = supports = complete = True
        rationale = (
            "Validate unresolved demand, capability, permission and effort before proceeding."
        )
    elif strategy is UnifiedVerdict.PASS:
        applicable = True
        refs = _resolved(index, competitors.evidence_refs) if competitors else []
        supports = sufficient and bool(refs)
        complete = beforelife.status is InvestigationStatus.COMPLETED
        if supports:
            rationale = "Evaluated alternatives already meet the identified need."
    elif strategy is UnifiedVerdict.REIMAGINE:
        supports = (
            creation is not None
            and relationship is not None
            and afterlife.verdict is UnifiedVerdict.REIMAGINE
            and beforelife.verdict is UnifiedVerdict.BUILD
            and bool(refs)
        )
        if supports:
            rationale = "Validated demand supports a new design for the existing workflow."
    applicability = (
        StrategyApplicability.ELIGIBLE
        if applicable and supports and complete
        else StrategyApplicability.INSUFFICIENT
        if applicable
        else StrategyApplicability.NOT_APPLICABLE
    )
    if not applicable:
        rationale = "No relevant foundation finding makes this strategy applicable."
    coupled = strategy in _CREATION or strategy in _RECOVERY or strategy is UnifiedVerdict.EXTEND
    return StrategyAssessment(
        strategy=strategy,
        foundation=(
            InvestigationMode.BEFORELIFE if source is beforelife else InvestigationMode.AFTERLIFE
        )
        if coupled
        else None,
        repository=(
            relationship.implementation.repository
            if relationship and strategy in _RECOVERY
            else None
        ),
        applicability=applicability,
        rationale=rationale,
        evidence_refs=refs if applicable else [],
        counterevidence_refs=counterevidence if applicable else [],
        feasibility=feasibility if coupled and applicable else None,
        demand=demand if applicable else None,
        differentiation=competitors.defensible_gaps if competitors and applicable else [],
        alternatives=source.alternatives if applicable else [],
        risks=source.risks if coupled and applicable else [],
        estimated_effort=feasibility.estimated_effort
        if feasibility and coupled and applicable
        else None,
        confidence=source.confidence_assessment if applicable else None,
        score=source.score_breakdown if supports and coupled and applicable else None,
        unknowns=list(dict.fromkeys(source.unknowns)) if applicable else [],
    )
