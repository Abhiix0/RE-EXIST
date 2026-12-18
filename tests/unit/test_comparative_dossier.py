def test_dossier_exports_strategy_assessments() -> None:
    from reexist.dossiers import assemble_dossier, render_markdown
    from reexist.models import InvestigationResult, UnifiedVerdict
    from reexist.models.investigation import StrategyApplicability, StrategyAssessment

    result = InvestigationResult.model_validate(
        {
            "request_id": "run",
            "mode": "compare",
            "status": "partial",
            "summary": "Recovery was blocked.",
            "partial_info": {"is_partial": True},
        }
    )
    result.strategy_assessments = [
        StrategyAssessment(
            strategy=UnifiedVerdict.REVIVE,
            applicability=StrategyApplicability.BLOCKED,
            rationale="Recovery requires permission.",
            blockers=["Redistribution permission was denied."],
        )
    ]
    dossier = assemble_dossier(result)
    assert dossier.comparison is not None
    assert dossier.comparison.strategies == result.strategy_assessments
    assert "Redistribution permission was denied" in render_markdown(dossier)
    data = dossier.model_dump(mode="json")
    assert data["comparison"]["strategies"][0]["applicability"] == "blocked"
