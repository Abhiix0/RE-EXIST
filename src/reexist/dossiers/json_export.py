"""Validated JSON serialization for opportunity dossiers."""

from __future__ import annotations

import json

from reexist.dossiers.export_text import export_text
from reexist.dossiers.models import OpportunityDossier


def _redact(value: object) -> object:
    if isinstance(value, str):
        return export_text(value)
    if isinstance(value, list):
        return [_redact(item) for item in value]
    if isinstance(value, dict):
        output: dict[str, object] = {}
        for key, item in value.items():
            public_key = export_text(key)
            if public_key in output:
                raise ValueError("Credential redaction produced duplicate dossier keys.")
            output[public_key] = _redact(item)
        return output
    return value


def render_json(dossier: OpportunityDossier) -> str:
    """Redact and validate a portable, versioned JSON export."""
    checked = OpportunityDossier.model_validate(dossier.model_dump())
    redacted = _redact(checked.model_dump(mode="json"))
    validated = OpportunityDossier.model_validate(redacted)
    return (
        json.dumps(validated.model_dump(mode="json"), indent=2, sort_keys=True, allow_nan=False)
        + "\n"
    )
