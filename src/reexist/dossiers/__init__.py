"""Typed, evidence-backed opportunity dossiers for RE:EXIST."""

from reexist.dossiers.assembly import assemble_dossier
from reexist.dossiers.json_export import render_json
from reexist.dossiers.markdown import render_markdown
from reexist.dossiers.models import OpportunityDossier

__all__ = ["OpportunityDossier", "assemble_dossier", "render_json", "render_markdown"]
