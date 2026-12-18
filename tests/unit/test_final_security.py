import pytest

from reexist.tools.http import HttpSecurityError, HttpTransportConfig, SharedHttpTransport
from reexist.tools.http.security import redact_url, validate_http_url
from reexist.tools.research.retrieval import PublicWebRetriever


def test_url_credentials_are_rejected_and_removed_from_diagnostics() -> None:
    url = "https://fixture-user:fixture-secret@example.org/request?token=fixture-token"
    with pytest.raises(HttpSecurityError) as captured:
        validate_http_url(url)
    assert "fixture-secret" not in str(captured.value)
    safe = redact_url(url)
    assert "fixture-user" not in safe
    assert "fixture-secret" not in safe
    assert "fixture-token" not in safe
    assert "example.org/request" in safe


def test_public_retrieval_rejects_transport_with_unvalidated_redirects() -> None:
    transport = SharedHttpTransport(HttpTransportConfig(follow_redirects=True))
    with pytest.raises(ValueError, match="redirects to be disabled"):
        PublicWebRetriever(transport)


def test_dossier_remains_exportable_after_downgrading_unattributed_relationship() -> None:
    import json

    from reexist.dossiers import assemble_dossier, render_json
    from reexist.models import InvestigationResult

    result = InvestigationResult.model_validate(
        {
            "request_id": "fixture",
            "mode": "explore",
            "status": "partial",
            "summary": "One relationship could not be confirmed.",
            "partial_info": {"is_partial": True},
            "cross_lifecycle": {
                "relationships": [
                    {
                        "direction": "problem_to_repository",
                        "problem_description": "Verify workflow parity.",
                        "implementation": {
                            "repository": "org/tool",
                            "url": "https://github.com/org/tool",
                        },
                        "status": "confirmed",
                        "rationale": "The referenced source was claimed to document parity.",
                        "evidence_refs": [
                            {
                                "evidence_id": "absent",
                                "source_url": "https://example.org/unsupported",
                                "source_type": "documentation",
                            }
                        ],
                    }
                ]
            },
        }
    )
    exported = json.loads(render_json(assemble_dossier(result)))
    relationship = exported["comparison"]["relationships"]["relationships"][0]
    assert relationship["status"] == "unsupported"
    assert relationship["evidence_refs"] == []
    assert exported["evidence_issues"][0]["reason"] == "missing"
