"""Unit tests for AFTERLIFE dependency vulnerability exposure assessment."""

import httpx
import pytest

from reexist.afterlife.archaeology import parse_manifest_file
from reexist.afterlife.dependencies import (
    VulnerabilityExposureStatus,
    assess_dependency_vulnerabilities,
    build_dependency_inventory,
)
from reexist.intelligence.osv import OSVClient


@pytest.mark.unit
async def test_vulnerability_assessment_distinguishes_confirmed_unresolved_and_empty() -> None:
    """Distinguishes confirmed affected, unresolved range, and empty OSV response."""
    manifest = parse_manifest_file(
        "pyproject.toml",
        '[project]\nname="app"\ndependencies=["vuln==1.0.0", "unpinned>=1.0", "clean==2.0.0"]\n',
    )
    inventory = build_dependency_inventory([manifest])

    def handler(request: httpx.Request) -> httpx.Response:
        import json

        body = json.loads(request.content.decode("utf-8"))
        name = body["package"]["name"]
        if name in {"vuln", "unpinned"}:
            return httpx.Response(
                200,
                json={
                    "vulns": [
                        {
                            "id": f"GHSA-{name}",
                            "summary": f"Issue in {name}",
                            "affected": [
                                {
                                    "package": {"ecosystem": "PyPI", "name": name},
                                    "ranges": [{"events": [{"fixed": "9.9.9"}]}],
                                }
                            ],
                        }
                    ]
                },
            )
        return httpx.Response(200, json={})

    async with OSVClient(http_transport=httpx.MockTransport(handler)) as osv:
        assessment = await assess_dependency_vulnerabilities(
            inventory,
            osv_client=osv,
            investigation_id="inv-vuln-01",
        )

    by_name = {item.dependency.normalized_name: item for item in assessment.items}
    assert by_name["vuln"].status == VulnerabilityExposureStatus.CONFIRMED_AFFECTED
    assert by_name["unpinned"].status == VulnerabilityExposureStatus.POTENTIALLY_AFFECTED_UNRESOLVED
    assert by_name["clean"].status == VulnerabilityExposureStatus.NO_KNOWN_VULNERABILITIES_RETURNED
    assert len(assessment.evidence) == 2
    assert len(assessment.security_risks) == 2
