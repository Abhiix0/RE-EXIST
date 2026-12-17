"""Deterministic Markdown export for opportunity dossiers."""

from __future__ import annotations

import re
from html import escape
from unicodedata import category

from reexist.dossiers.export_text import export_text
from reexist.dossiers.models import (
    CreationDossierAssessment,
    DossierFinding,
    OpportunityDossier,
    RecoveryDossierAssessment,
)
from reexist.models import AlternativeSolution, EvidenceReference, FeasibilityAssessment, Risk
from reexist.models.enums import InvestigationStatus, ScoreDimension

_MARKDOWN = re.compile(r"([\\\x60*_[\]{}()#!|~])")


def _text(value: object) -> str:
    plain = " ".join(export_text(str(value)).split())
    safe = "".join(
        f"\\u{ord(char):04x}" if category(char) in {"Cc", "Cf", "Cs"} else char for char in plain
    )
    return _MARKDOWN.sub(r"\\\1", escape(safe, quote=False))


class _Report:
    def __init__(self, dossier: OpportunityDossier) -> None:
        self.lines = ["# RE:EXIST opportunity dossier"]
        self.sources = {
            record.evidence_id: index for index, record in enumerate(dossier.evidence, 1)
        }

    def heading(self, label: str, level: int = 2) -> None:
        self.lines.extend(["", f"{'#' * level} {_text(label)}", ""])

    def row(self, label: str, value: object, refs: list[EvidenceReference] | None = None) -> None:
        if value is None:
            return
        labels = [
            f"E{self.sources[ref.evidence_id]}"
            for ref in refs or []
            if ref.evidence_id in self.sources
        ]
        citation = f" (evidence {', '.join(labels)})" if labels else ""
        self.lines.append(f"- **{_text(label)}** — {_text(value)}{citation}")

    def items(self, label: str, items: list[str]) -> None:
        for item in items:
            self.row(label, item)

    def findings(self, findings: list[DossierFinding]) -> None:
        for finding in findings:
            self.row(finding.label, finding.detail, finding.evidence_refs)


def _feasibility(report: _Report, assessment: FeasibilityAssessment | None) -> None:
    if assessment is None:
        return
    report.row("Technical feasibility", assessment.status.value, assessment.evidence_refs)
    report.row("Technical summary", assessment.technical_summary, assessment.evidence_refs)
    report.row("License", assessment.license_name)
    compatibility = {True: "Compatible", False: "Incompatible", None: "Unknown"}
    report.row("License eligibility", compatibility[assessment.is_license_compatible])
    report.row("Estimated effort", assessment.estimated_effort)
    report.items("Blocker", assessment.blockers)
    report.items("Unknown factor", assessment.unknown_factors)
    report.items("Security consideration", assessment.security_considerations)


def _alternatives(report: _Report, alternatives: list[AlternativeSolution]) -> None:
    for item in alternatives:
        detail = f"{item.maintenance_status.value} | {item.summary}"
        report.row(item.name, detail, item.evidence_refs)
        report.row("Source", item.url)
        report.items("Strength", item.strengths)
        report.items("Gap", item.gaps)


def _risks(report: _Report, risks: list[Risk]) -> None:
    for risk in risks:
        qualifier = "Blocker" if risk.is_blocker else risk.severity.value
        report.row(risk.title, f"{qualifier} | {risk.description}", risk.evidence_refs)
        report.row("Mitigation", risk.mitigation)


def _assessment(report: _Report, dossier: OpportunityDossier) -> None:
    report.heading("Opportunity assessment")
    total = dossier.opportunity_score
    report.row("Score", total if total is not None else "Unknown")
    report.row("Confidence", dossier.confidence.value)
    if dossier.confidence_assessment is not None:
        confidence = dossier.confidence_assessment
        report.row("Source quality", confidence.source_reliability_summary)
        report.row("Confidence rationale", confidence.rationale)
        report.items("Missing information", confidence.missing_information)
    recommendation = dossier.recommendation
    if recommendation is None:
        report.row("Strategy", "Unrecorded")
    else:
        decision = recommendation.assessment
        label = "Shared-agent recommendation" if decision else "Preliminary proposal"
        report.row(label, recommendation.strategy.value.upper())
        report.row(
            "Rationale", recommendation.rationale, decision.key_evidence_refs if decision else []
        )
        if decision is not None:
            status = "Passed" if decision.eligibility_gate_passed else "Open or blocked"
            report.row("Eligibility gate", status)
            report.items("Decision uncertainty", decision.unresolved_uncertainties)

    score = dossier.score_breakdown
    if score is not None:
        report.heading("Score breakdown", 3)
        for dimension in ScoreDimension:
            value = getattr(score, f"{dimension.value}_score")
            weight = score.weights.get(dimension)
            label = dimension.value.replace("_", " ").capitalize()
            if weight is not None:
                label += f" · {weight:.0%} weight"
            detail = "Unknown" if value is None else f"{value:g}/100"
            rationale = score.dimension_rationales.get(dimension)
            report.row(label, f"{detail} — {rationale}" if rationale else detail)
    _feasibility(report, dossier.feasibility)


def _creation(report: _Report, creation: CreationDossierAssessment) -> None:
    report.heading("BEFORELIFE creation")
    if creation.problem is not None:
        problem = creation.problem
        report.row(problem.canonical_title, problem.summary, problem.representative_evidence_refs)
    report.findings(creation.observed_workflows)
    if creation.demand is not None:
        demand = creation.demand
        report.row("Demand strength", demand.demand_signal_strength.value)
        report.row("Independent reports", demand.independent_reports)
        report.row("Recency", demand.recency_summary)
        report.row("Demand rationale", demand.demand_rationale, demand.supporting_evidence_refs)
        if demand.contradictory_evidence_refs:
            report.row("Demand counterevidence", "Recorded", demand.contradictory_evidence_refs)
    if creation.competitors is not None:
        competitors = creation.competitors
        report.heading("Existing solutions and gaps", 3)
        report.row(
            "Competitive landscape",
            competitors.market_saturation_summary,
            competitors.evidence_refs,
        )
        report.items("Competitive gap", competitors.defensible_gaps)
        report.items("Adoption barrier", competitors.adoption_barriers)
        _alternatives(report, competitors.solutions_evaluated)
    report.findings(creation.adversarial_findings)
    _feasibility(report, creation.feasibility)
    _risks(report, creation.risks)
    if creation.mvp is not None:
        plan = creation.mvp
        report.heading("MVP scope", 3)
        report.row("Problem statement", plan.problem_statement)
        report.items("Target users", plan.target_users)
        report.items("Core functionality", plan.core_functionality)
        report.items("Out of scope", plan.non_goals)
        report.items("Acceptance criteria", plan.acceptance_criteria)
        report.row("Architecture", plan.architecture_overview)
        report.row("Estimated complexity", plan.estimated_complexity)
    if creation.roadmap or (creation.mvp is not None and creation.mvp.milestones):
        report.heading("Implementation roadmap", 3)
        for item in creation.roadmap:
            report.row(f"{item.step}. {item.title}", item.expected_outcome)
            report.items("Dependency", item.dependencies)
            report.row("Verification", item.verification_criteria)
        if not creation.roadmap and creation.mvp is not None:
            report.items("Milestone", creation.mvp.milestones)


def _recovery(report: _Report, recovery: RecoveryDossierAssessment) -> None:
    report.heading(f"AFTERLIFE recovery — {recovery.repository}")
    report.row("Repository source", recovery.source_url)
    report.row("Stated purpose", recovery.purpose)
    report.row("Maintenance", recovery.maintenance.value if recovery.maintenance else None)
    demand = recovery.surviving_demand
    report.row("Surviving demand", demand.value if demand else None)
    report.row("Preliminary recovery rationale", recovery.preliminary_rationale)
    for section in recovery.sections:
        report.heading(section.title, 3)
        report.findings(section.findings)
    _feasibility(report, recovery.feasibility)
    _alternatives(report, recovery.alternatives)
    _risks(report, recovery.risks)
    report.items("Recovery unknown", recovery.unknowns)
    for option in recovery.strategy_options:
        label = "Preliminary recommendation" if option.recommended else "Other recovery strategy"
        report.row(label, f"{option.strategy.value.upper()} | {option.suitability_summary}")
        report.items("Advantage", option.pros)
        report.items("Trade-off", option.cons)
    if recovery.roadmap:
        report.heading("Modernization roadmap", 3)
        for task in recovery.roadmap:
            report.row(task.title, task.supporting_finding, task.evidence_refs)
            report.row("Priority", task.priority)
            report.items("Dependency", task.dependencies)
            report.row("Expected outcome", task.expected_outcome)
            report.row("Validation", task.validation_criteria)


def _evidence(report: _Report, dossier: OpportunityDossier) -> None:
    report.heading("Evidence and sources")
    if not dossier.evidence:
        report.row("Collection", "No source records available.")
    for record in dossier.evidence:
        report.heading(f"E{report.sources[record.evidence_id]}", 3)
        report.row("Evidence ID", record.evidence_id)
        report.row("Claim", record.claim)
        report.row("Source URL", record.source_url)
        report.row("Source type", record.source_type.value)
        report.row("Retrieved", record.retrieved_at.isoformat())
        report.row("Published", record.published_at.isoformat() if record.published_at else None)
        report.row("Epistemic status", record.epistemic_status.value)
        report.row("Reliability", record.reliability.value)
        if record.is_contradictory:
            report.row("Counterevidence", "Flagged by the investigation")
        report.row("Source extract", record.extract)
    for issue in dossier.evidence_issues:
        report.row("Citation integrity", f"{issue.evidence_id} | {issue.reason} | {issue.location}")


def _comparison(report: _Report, dossier: OpportunityDossier) -> None:
    comparison = dossier.comparison
    if comparison is None:
        return
    report.heading("Strategy comparison")
    report.row("Foundation coverage", comparison.coverage.replace("_", " "))
    if comparison.relationships:
        for relationship in comparison.relationships.relationships:
            report.row(
                relationship.implementation.repository,
                f"{relationship.status.value} | {relationship.problem_description}",
                relationship.evidence_refs,
            )
            if relationship.surviving_problem:
                report.row("Current problem assessment", relationship.surviving_problem.value)
            report.items("Relationship uncertainty", relationship.uncertainties)
        for alternative in comparison.relationships.maintained_alternatives:
            report.row("Maintained alternative", alternative.repository, alternative.evidence_refs)
    for strategy in comparison.strategies:
        report.row(
            strategy.strategy.value.upper(),
            f"{strategy.applicability.value.replace('_', ' ')} | {strategy.rationale}",
            strategy.evidence_refs,
        )
        if strategy.estimated_effort:
            report.row("Estimated effort", strategy.estimated_effort)
        if strategy.feasibility:
            report.row("Feasibility", strategy.feasibility.technical_summary)
        if strategy.counterevidence_refs:
            report.row("Counterevidence", "Recorded", strategy.counterevidence_refs)
        report.items("Blockers", strategy.blockers)
        report.items("Tradeoffs", strategy.tradeoffs)
        report.items("Unknowns", strategy.unknowns)
        report.items("Risks", [risk.title for risk in strategy.risks])
    if dossier.recommendation and (verdict := dossier.recommendation.assessment):
        for strategy_name, rationale in verdict.rejected_strategies.items():
            report.row("Rejected strategy", f"{strategy_name.value.upper()} | {rationale}")
        report.items("Validation steps", verdict.validation_steps)
    synthesis = comparison.synthesis
    if synthesis is None:
        report.row("Synthesis", "Unavailable in this investigation result.")
        return
    report.row("Comparison rationale", synthesis.rationale)
    if synthesis.beforelife_verdict is not None:
        report.row("BEFORELIFE proposal", synthesis.beforelife_verdict.value.upper())
    if synthesis.afterlife_verdict is not None:
        report.row("AFTERLIFE proposal", synthesis.afterlife_verdict.value.upper())
    if synthesis.shared_evidence:
        report.row("Shared evidence", "Recorded", synthesis.shared_evidence)
    if synthesis.contradictory_evidence:
        report.row("Contradictory evidence", "Recorded", synthesis.contradictory_evidence)
    report.items("Comparison uncertainty", synthesis.uncertainties)


def render_markdown(dossier: OpportunityDossier) -> str:
    """Render a deterministic report with literal, escaped source text."""
    dossier = OpportunityDossier.model_validate(dossier.model_dump())
    report = _Report(dossier)
    report.heading("Executive summary")
    report.row("Investigation", dossier.investigation_id)
    report.row("Opportunity", dossier.opportunity_id)
    report.row("Mode", dossier.mode.value.upper())
    report.row("Status", dossier.status.value)
    report.row("Objective", dossier.objective)
    report.row("Target repository", dossier.target_repository)
    report.row("Started", dossier.started_at.isoformat())
    report.row("Completed", dossier.completed_at.isoformat() if dossier.completed_at else None)
    report.row("Summary", dossier.executive_summary)
    if dossier.status is not InvestigationStatus.COMPLETED or dossier.partial_info.is_partial:
        report.row("Coverage", dossier.partial_info.reason or "Investigation incomplete.")
        report.items("Completed stage", dossier.partial_info.completed_stages)
        report.items("Incomplete stage", dossier.partial_info.incomplete_stages)
        if dossier.partial_info.budget_exhausted:
            report.row("Budget", "Exhausted")
    for diagnostic in dossier.diagnostics:
        report.row("Diagnostic", f"{diagnostic.component} | {diagnostic.code}")

    _assessment(report, dossier)
    if dossier.creation is not None:
        _creation(report, dossier.creation)
    for recovery in dossier.recovery:
        _recovery(report, recovery)
    _comparison(report, dossier)
    if dossier.alternatives:
        report.heading("Alternative solutions")
        _alternatives(report, dossier.alternatives)
    if dossier.risks or dossier.assumptions or dossier.unknowns:
        report.heading("Risks, assumptions, and unknowns")
        _risks(report, dossier.risks)
        report.findings(dossier.assumptions)
        report.items("Unknown", dossier.unknowns)
    if dossier.next_actions:
        report.heading("Recommended next actions")
        report.items("Action", dossier.next_actions)
    _evidence(report, dossier)
    return "\n".join(report.lines) + "\n"
