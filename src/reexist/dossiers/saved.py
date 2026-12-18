"""Regenerate a dossier from the existing local investigation record."""

from reexist.dossiers.assembly import assemble_dossier
from reexist.dossiers.models import OpportunityDossier
from reexist.memory import InvestigationRepository
from reexist.runtime import FoundationDetails


def load_dossier(
    repository: InvestigationRepository, investigation_id: str
) -> OpportunityDossier | None:
    """Reassemble saved findings without initializing providers or repeating research."""
    saved = repository.get_saved(investigation_id)
    if saved is None:
        return None
    request, result, payload = saved
    details = FoundationDetails.model_validate_json(payload) if payload else FoundationDetails()
    return assemble_dossier(
        result,
        objective=request.objective,
        target_repository=request.target_repository,
        beforelife_details=details.beforelife,
        afterlife_details=details.afterlife,
    )
