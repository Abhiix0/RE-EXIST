"""Recovery assessment synthesis service for AFTERLIFE."""

from __future__ import annotations

from reexist.afterlife.archaeology import TechnicalArchaeologyAssessment
from reexist.afterlife.demand import DemandAssessment
from reexist.afterlife.dependencies import (
    DependencyHealthAssessment,
    VulnerabilityAssessment,
)
from reexist.afterlife.dormancy import DormancyAssessment
from reexist.afterlife.history import HistoricalAssessment
from reexist.afterlife.licensing import LicenseAssessment, LicenseEligibilityStatus
from reexist.afterlife.recovery.blockers import detect_recovery_blockers
from reexist.afterlife.recovery.models import RecoveryAssessment
from reexist.afterlife.recovery.roadmap import build_modernization_roadmap
from reexist.afterlife.recovery.strategies import compare_recovery_strategies
from reexist.models import EvidenceRecord, FeasibilityStatus, Risk


def assess_recovery(
    repository: str,
    *,
    dormancy: DormancyAssessment | None = None,
    history: HistoricalAssessment | None = None,
    demand: DemandAssessment | None = None,
    archaeology: TechnicalArchaeologyAssessment | None = None,
    dependency_health: DependencyHealthAssessment | None = None,
    vulnerabilities: VulnerabilityAssessment | None = None,
    license_assessment: LicenseAssessment | None = None,
) -> RecoveryAssessment:
    """Synthesize all AFTERLIFE findings into a structured RecoveryAssessment."""
    blockers = detect_recovery_blockers(
        license_assessment=license_assessment,
        archaeology=archaeology,
        dependency_health=dependency_health,
        vulnerabilities=vulnerabilities,
    )
    roadmap = build_modernization_roadmap(
        archaeology=archaeology,
        dependency_health=dependency_health,
        vulnerabilities=vulnerabilities,
        history=history,
    )
    has_successor = bool(history and history.successors.has_maintained_fork)
    strategies = compare_recovery_strategies(
        dormancy=dormancy,
        demand=demand,
        blockers=blockers,
        roadmap=roadmap,
        has_maintained_successor=has_successor,
    )

    hard_blockers = [b for b in blockers if b.is_hard_blocker]
    if license_assessment is None and archaeology is None:
        feasibility = FeasibilityStatus.UNKNOWN
    elif any(
        b.category.value
        in {"missing_redistribution_rights", "license_conflict", "missing_critical_source"}
        for b in hard_blockers
    ):
        feasibility = FeasibilityStatus.INFEASIBLE
    elif hard_blockers:
        feasibility = FeasibilityStatus.UNKNOWN
    elif roadmap or blockers:
        feasibility = FeasibilityStatus.CONDITIONALLY_FEASIBLE
    else:
        feasibility = FeasibilityStatus.FEASIBLE

    if license_assessment is None:
        is_lic_compat: bool | None = None
        lic_name: str | None = None
    else:
        lic_name = license_assessment.spdx_id
        if license_assessment.status in {
            LicenseEligibilityStatus.PERMISSIVE_COMPATIBLE,
            LicenseEligibilityStatus.COPYLEFT_OBLIGATIONS,
        }:
            is_lic_compat = True
        elif license_assessment.status in {
            LicenseEligibilityStatus.MISSING_LICENSE,
            LicenseEligibilityStatus.CONFLICTING,
        }:
            is_lic_compat = False
        else:
            is_lic_compat = None

    unknowns: list[str] = []
    for source_unknowns in (
        dormancy.unknowns if dormancy else [],
        history.unknowns if history else [],
        demand.unknowns if demand else [],
        archaeology.unknowns if archaeology else [],
        dependency_health.unknowns if dependency_health else [],
        vulnerabilities.unknowns if vulnerabilities else [],
        license_assessment.legal_questions if license_assessment else [],
    ):
        for item in source_unknowns:
            if item not in unknowns:
                unknowns.append(item)

    risks: list[Risk] = []
    if archaeology:
        risks.extend(archaeology.technical_risks)
    if dependency_health:
        risks.extend(dependency_health.migration_risks)
    if vulnerabilities:
        risks.extend(vulnerabilities.security_risks)

    evidence: list[EvidenceRecord] = []
    seen_ev_ids: set[str] = set()
    for ev_list in (
        dormancy.evidence_records if dormancy else [],
        history.evidence if history else [],
        demand.evidence if demand else [],
        archaeology.evidence if archaeology else [],
        dependency_health.evidence if dependency_health else [],
        vulnerabilities.evidence if vulnerabilities else [],
        license_assessment.evidence if license_assessment else [],
    ):
        for ev in ev_list:
            if ev.evidence_id not in seen_ev_ids:
                seen_ev_ids.add(ev.evidence_id)
                evidence.append(ev)

    effort: str | None = None
    if len(roadmap) == 0 and feasibility == FeasibilityStatus.FEASIBLE:
        effort = "minimal (< 1 day)"
    elif len(roadmap) <= 2:
        effort = "small (1-5 days, provisional estimate)"
    elif len(roadmap) <= 5:
        effort = "moderate (1-3 weeks, provisional estimate)"
    else:
        effort = "substantial (3+ weeks, provisional estimate)"

    skills = ["Python"]
    if any("ci" in t.category.value for t in roadmap):
        skills.append("GitHub Actions CI")
    if any("security" in t.category.value or "dependency" in t.category.value for t in roadmap):
        skills.append("Dependency & security remediation")

    summary = (
        f"Recovery feasibility={feasibility.value}; "
        f"{len(hard_blockers)} hard blocker(s), {len(roadmap)} modernization task(s), "
        f"{len(unknowns)} open uncertainty item(s)."
    )

    return RecoveryAssessment(
        repository=repository,
        feasibility_status=feasibility,
        technical_summary=summary,
        is_license_compatible=is_lic_compat,
        license_name=lic_name,
        blockers=blockers,
        risks=risks,
        modernization_tasks=roadmap,
        strategy_options=strategies,
        required_skills=skills,
        estimated_effort_range=effort,
        unknowns=unknowns,
        evidence=evidence,
        evidence_refs=[ev.to_reference() for ev in evidence],
    )
