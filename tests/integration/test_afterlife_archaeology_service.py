"""Integration tests for TechnicalArchaeologyService."""

import base64

import httpx
import pytest

from reexist.afterlife.archaeology import TechnicalArchaeologyService
from reexist.intelligence.github import GitHubClient


@pytest.mark.integration
async def test_technical_archaeology_service_inspects_repo_read_only() -> None:
    """Inspects tree, manifests, Python ASTs, and CI workflows without executing code."""
    pyproject_b64 = base64.b64encode(
        b'[project]\nname = "demo"\nrequires-python = ">=3.8"\ndependencies = ["httpx>=0.25"]\n'
    ).decode("ascii")
    app_b64 = base64.b64encode(b"import imp\n\ndef main() -> None:\n    pass\n").decode("ascii")
    wf_b64 = base64.b64encode(b"python-version: ['3.11', '3.12']\nrun: pytest\n").decode("ascii")

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path == "/repos/org/demo/git/trees/HEAD":
            return httpx.Response(
                200,
                json={
                    "sha": "deadbeef12345",
                    "truncated": False,
                    "tree": [
                        {
                            "path": "pyproject.toml",
                            "mode": "100644",
                            "type": "blob",
                            "sha": "1111111",
                            "size": 90,
                        },
                        {
                            "path": "src/demo/main.py",
                            "mode": "100644",
                            "type": "blob",
                            "sha": "2222222",
                            "size": 45,
                        },
                        {
                            "path": ".github/workflows/ci.yml",
                            "mode": "100644",
                            "type": "blob",
                            "sha": "3333333",
                            "size": 50,
                        },
                    ],
                },
            )
        if path == "/repos/org/demo/contents/pyproject.toml":
            return httpx.Response(
                200,
                json={
                    "name": "pyproject.toml",
                    "path": "pyproject.toml",
                    "sha": "1111111",
                    "size": 90,
                    "type": "file",
                    "encoding": "base64",
                    "content": pyproject_b64,
                },
            )
        if path == "/repos/org/demo/contents/src/demo/main.py":
            return httpx.Response(
                200,
                json={
                    "name": "main.py",
                    "path": "src/demo/main.py",
                    "sha": "2222222",
                    "size": 45,
                    "type": "file",
                    "encoding": "base64",
                    "content": app_b64,
                },
            )
        if path == "/repos/org/demo/contents/.github/workflows/ci.yml":
            return httpx.Response(
                200,
                json={
                    "name": "ci.yml",
                    "path": ".github/workflows/ci.yml",
                    "sha": "3333333",
                    "size": 50,
                    "type": "file",
                    "encoding": "base64",
                    "content": wf_b64,
                },
            )
        return httpx.Response(404)

    async with GitHubClient(http_transport=httpx.MockTransport(handler)) as client:
        service = TechnicalArchaeologyService(client)
        assessment = await service.inspect("org/demo", investigation_id="inv-arch-01")

    assert assessment.commit_sha is None
    assert assessment.tree_sha == "deadbeef12345"
    assert assessment.inspected_files_count == 3
    assert len(assessment.manifests) == 1
    assert assessment.manifests[0].package_name == "demo"
    assert len(assessment.python_files) == 1
    assert assessment.python_files[0].obsolete_constructs
    assert assessment.testing_ci is not None
    assert assessment.testing_ci.declared_python_versions == ["3.11", "3.12"]
    assert any("Obsolete Python constructs" in r.title for r in assessment.technical_risks)
    assert len(assessment.evidence) == 2
