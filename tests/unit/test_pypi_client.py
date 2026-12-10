"""Unit tests for the read-only PyPI metadata provider."""

import httpx
import pytest

from reexist.intelligence.pypi import (
    PyPIClient,
    PyPIConfig,
    PyPINotFoundError,
    normalize_pypi_name,
)


@pytest.mark.unit
async def test_pypi_client_parses_metadata_yanked_and_repo_mapping() -> None:
    """PyPIClient parses releases, yanked versions, and verifies GitHub URL mappings."""

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/pypi/dormant-tool/json":
            return httpx.Response(
                200,
                json={
                    "info": {
                        "name": "dormant-tool",
                        "version": "1.2.0",
                        "summary": "A local dev CLI.",
                        "requires_python": ">=3.8",
                        "requires_dist": ["click>=8.0"],
                        "project_urls": {"Source": "https://github.com/org/dormant-tool"},
                        "package_url": "https://pypi.org/project/dormant-tool/",
                    },
                    "releases": {
                        "1.0.0": [
                            {
                                "upload_time_iso_8601": "2021-01-01T00:00:00Z",
                                "yanked": True,
                                "yanked_reason": "Broken wheel",
                            }
                        ],
                        "1.2.0": [
                            {"upload_time_iso_8601": "2023-01-01T00:00:00Z", "yanked": False}
                        ],
                    },
                },
            )
        return httpx.Response(404)

    async with PyPIClient(PyPIConfig(), http_transport=httpx.MockTransport(handler)) as client:
        pkg = await client.get_package("dormant_tool")
        assert pkg.name == "dormant-tool"
        assert pkg.yanked_versions == ["1.0.0"]
        assert pkg.recent_downloads is None
        assert pkg.matches_github_repository("org/dormant-tool") is True
        assert pkg.matches_github_repository("other/repo") is False

        with pytest.raises(PyPINotFoundError):
            await client.get_package("missing-pkg")


@pytest.mark.unit
@pytest.mark.parametrize("bad_name", ["", "../secret", "bad name", "-leading"])
def test_normalize_pypi_name_rejects_invalid_names(bad_name: str) -> None:
    """Invalid PyPI package names are rejected."""
    with pytest.raises(ValueError):
        normalize_pypi_name(bad_name)
