"""Project existing BEFORELIFE findings into the creation assessment."""

from __future__ import annotations

from reexist.beforelife.pipeline import BeforelifeInvestigationOutput
from reexist.dossiers.models import CreationDossierAssessment, DossierFinding
from reexist.models import InvestigationMode, InvestigationResult


def assemble_creation(
    result: InvestigationResult, details: BeforelifeInvestigationOutput | None
) -> CreationDossierAssessment | None:
    """Preserve the strongest available typed findings, including incomplete detail."""
    assessment = result.beforelife_assessment or (details.assessment if details else None)
    if assessment is None and details is None:
        return None

    problem = (
        assessment.primary_cluster
        if assessment
        else (details.clusters[0].cluster if details and details.clusters else None)
    )
    demand = assessment.demand if assessment else (details.demand if details else None)
    competitors = (
        assessment.competitors if assessment else (details.competitors if details else None)
    )
    feasibility = assessment.feasibility if assessment else None
    mvp = assessment.mvp_plan if assessment else None
    workflows: list[DossierFinding] = []
    adversarial = [
        DossierFinding(label="Counterargument", detail=argument)
        for argument in (competitors.adversarial_counter_arguments if competitors else [])
    ]
    if details is not None:
        members = set(problem.member_problem_ids) if problem else None
        for observation in details.observations:
            if members is not None and observation.observation_id not in members:
                continue
            ref = observation.source_evidence.to_reference()
            scope = "Inferred" if observation.is_model_interpretation else "Reported"
            for label, value in (
                (f"{scope} workflow", observation.affected_workflow),
                (f"{scope} users", observation.relevant_users),
            ):
                if value:
                    workflows.append(DossierFinding(label=label, detail=value, evidence_refs=[ref]))
        if details.adversarial is not None:
            existing = {item.detail for item in adversarial}
            adversarial.extend(
                DossierFinding(label="Counterargument", detail=argument)
                for argument in details.adversarial.counter_arguments
                if argument not in existing
            )
            adversarial.extend(
                DossierFinding(label="Rejection reason", detail=reason)
                for reason in details.adversarial.rejection_reasons
            )
            adversarial.extend(
                DossierFinding(
                    label="Counterevidence",
                    detail=record.claim,
                    evidence_refs=[record.to_reference()],
                )
                for record in details.adversarial.contradictory_evidence
            )
        if details.feasibility is not None and feasibility is None:
            feasibility = details.feasibility.assessment
        if details.mvp_output is not None and mvp is None:
            mvp = details.mvp_output.plan

    standalone = result.mode is InvestigationMode.BEFORELIFE
    return CreationDossierAssessment(
        problem=problem,
        related_problems=assessment.secondary_clusters if assessment else [],
        observed_workflows=workflows,
        demand=demand,
        competitors=competitors,
        adversarial_findings=adversarial,
        feasibility=feasibility or (result.feasibility if standalone else None),
        risks=(
            details.feasibility.risks
            if details and details.feasibility is not None
            else result.risks
            if standalone
            else []
        ),
        mvp=mvp,
        roadmap=details.mvp_output.roadmap if details and details.mvp_output else [],
    )
