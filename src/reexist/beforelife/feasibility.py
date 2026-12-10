"""Technical creation feasibility, effort range, and risk assessment for BEFORELIFE."""

from __future__ import annotations

from pydantic import Field

from reexist.models import (
    CompetitorAssessment,
    DemandAssessment,
    FeasibilityAssessment,
    FeasibilityStatus,
    InvestigationRequest,
    ProblemCluster,
    ReexistBaseModel,
    Risk,
    RiskSeverity,
)


class CreationFeasibilityResult(ReexistBaseModel):
    """Combined FeasibilityAssessment and structured Risk list from BL-07."""

    assessment: FeasibilityAssessment
    risks: list[Risk] = Field(default_factory=list)


class CreationFeasibilityAnalyzer:
    """Evaluates technical feasibility, licensing, security, and effort ranges."""

    def assess(
        self,
        request: InvestigationRequest,
        cluster: ProblemCluster,
        demand: DemandAssessment,
        competitors: CompetitorAssessment,
    ) -> CreationFeasibilityResult:
        """Produce a shared FeasibilityAssessment and justified Risk items."""
        text_lower = (f"{request.objective} {cluster.canonical_title} {cluster.summary}").lower()
        constraints_lower = " ".join(request.constraints).lower()

        languages = request.languages or ["python"]
        required_tech = [
            f"{lang} 3.12+" if lang.lower() == "python" else lang for lang in languages
        ]
        required_tech.extend(["Pydantic v2", "HTTPX (read-only)"])

        security_notes = [
            "Treat external community/web content as untrusted data.",
            "Enforce read-only API/HTTP operations and SSRF URL validation.",
        ]
        blockers: list[str] = []
        unknowns: list[str] = []
        risks: list[Risk] = []

        requires_paid_infra = any(
            kw in text_lower for kw in ("paid api", "gpu cluster", "enterprise saas")
        )
        zero_cost_enforced = not request.budget.allow_paid_providers or (
            "no paid" in constraints_lower or "free" in constraints_lower
        )

        estimated_cost: float | None = 0.0
        if requires_paid_infra and zero_cost_enforced:
            blockers.append("Problem scope requires paid infrastructure disallowed by budget.")
            estimated_cost = None
            risks.append(
                Risk(
                    title="Mandatory paid infrastructure conflict",
                    description="Target workflow appears to require paid external services.",
                    severity=RiskSeverity.CRITICAL,
                    mitigation="Restrict scope to local-first or free-tier APIs.",
                    is_blocker=True,
                    evidence_refs=list(demand.supporting_evidence_refs[:2]),
                )
            )

        if any(kw in text_lower for kw in ("reddit", "closed api", "proprietary")):
            unknowns.append("Third-party API access or licensing terms require verification.")
            risks.append(
                Risk(
                    title="External API access restriction",
                    description="Target data source may restrict automated API access.",
                    severity=RiskSeverity.HIGH,
                    mitigation="Use official public APIs or graceful fallback sources.",
                    is_blocker=False,
                )
            )

        if len(demand.supporting_evidence_refs) < 2:
            unknowns.append(
                "Limited independent evidence; technical edge cases may be undiscovered."
            )

        is_complex = any(
            kw in text_lower for kw in ("distributed", "compiler", "ast", "graph", "realtime")
        )
        effort_range = "3-6 weeks (bounded MVP)" if is_complex else "1-3 weeks (bounded CLI MVP)"

        risks.append(
            Risk(
                title="Adoption & switching friction",
                description="Developers may retain existing manual scripts despite new tooling.",
                severity=RiskSeverity.MEDIUM,
                mitigation="Keep MVP zero-config, local-first, and drop-in compatible.",
                is_blocker=False,
                evidence_refs=list(demand.supporting_evidence_refs[:1]),
            )
        )

        if blockers:
            status = FeasibilityStatus.INFEASIBLE
        elif unknowns:
            status = FeasibilityStatus.CONDITIONALLY_FEASIBLE
        else:
            status = FeasibilityStatus.FEASIBLE

        summary = (
            f"Feasible with {', '.join(required_tech)} at $0 mandatory cost; "
            f"estimated effort {effort_range}."
            if not blockers
            else f"Blocked: {'; '.join(blockers)}"
        )

        assessment = FeasibilityAssessment(
            status=status,
            technical_summary=summary[:2000],
            is_license_compatible=True if not blockers else None,
            license_name="Permissive OSS (Apache-2.0 / MIT compatible)",
            blockers=blockers,
            unknown_factors=unknowns,
            estimated_effort=effort_range,
            required_technologies=required_tech,
            security_considerations=security_notes,
            estimated_monthly_cost_usd=estimated_cost,
            evidence_refs=list(demand.supporting_evidence_refs[:3]),
        )
        return CreationFeasibilityResult(assessment=assessment, risks=risks)
