"""Unit tests for GitHub technical intelligence operations (tree, files, README, license)."""

import base64

import httpx
import pytest

from reexist.intelligence.github import (
    GitHubClient,
    GitHubConfig,
    GitHubNotFoundError,
    GitHubQueryError,
    validate_repo_path,
)


@pytest.mark.unit
async def test_get_repository_tree_preserves_truncation_and_special_entries() -> None:
    """Tree retrieval preserves truncated flag, symlinks, and submodules."""

    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "sha": "1234567abcdef",
                "truncated": True,
                "tree": [
                    {
                        "path": "pyproject.toml",
                        "mode": "100644",
                        "type": "blob",
                        "sha": "aaaaaaa",
                        "size": 120,
                    },
                    {
                        "path": "docs-link",
                        "mode": "120000",
                        "type": "blob",
                        "sha": "bbbbbbb",
                    },
                    {
                        "path": "vendor/sub",
                        "mode": "160000",
                        "type": "commit",
                        "sha": "ccccccc",
                    },
                ],
            },
        )

    async with GitHubClient(http_transport=httpx.MockTransport(handler)) as client:
        tree = await client.get_repository_tree("org/repo", ref="main")

    assert tree.truncated is True
    assert [entry.type for entry in tree.entries] == ["blob", "blob", "commit"]
    assert tree.entries[1].mode == "120000"


@pytest.mark.unit
async def test_get_file_content_decodes_text_and_handles_binary_oversized_and_dirs() -> None:
    """File retrieval decodes UTF-8, flags binary/oversized files, and rejects directories."""
    hello_b64 = base64.b64encode(b"print('hello')\n").decode("ascii")
    binary_b64 = base64.b64encode(b"\x89PNG\r\n\x1a\n\x00\x00").decode("ascii")

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path.endswith("/contents/src/app.py"):
            return httpx.Response(
                200,
                json={
                    "name": "app.py",
                    "path": "src/app.py",
                    "sha": "1111111",
                    "size": 15,
                    "type": "file",
                    "encoding": "base64",
                    "content": hello_b64,
                },
            )
        if path.endswith("/contents/logo.png"):
            return httpx.Response(
                200,
                json={
                    "name": "logo.png",
                    "path": "logo.png",
                    "sha": "2222222",
                    "size": 10,
                    "type": "file",
                    "encoding": "base64",
                    "content": binary_b64,
                },
            )
        if path.endswith("/contents/big.bin"):
            return httpx.Response(
                200,
                json={
                    "name": "big.bin",
                    "path": "big.bin",
                    "sha": "3333333",
                    "size": 5000,
                    "type": "file",
                    "encoding": None,
                    "content": None,
                },
            )
        if path.endswith("/contents/src"):
            return httpx.Response(200, json=[{"name": "app.py", "type": "file"}])
        return httpx.Response(404)

    config = GitHubConfig(max_decoded_file_bytes=1024)
    async with GitHubClient(config, http_transport=httpx.MockTransport(handler)) as client:
        py_file = await client.get_file_content("org/repo", "src/app.py")
        assert py_file.decoded_text == "print('hello')\n"
        assert py_file.is_binary is False

        bin_file = await client.get_file_content("org/repo", "logo.png")
        assert bin_file.decoded_text is None
        assert bin_file.is_binary is True

        big_file = await client.get_file_content("org/repo", "big.bin")
        assert big_file.decoded_text is None
        assert big_file.truncated_or_oversized is True

        with pytest.raises(GitHubQueryError):
            await client.get_file_content("org/repo", "src")

        with pytest.raises(GitHubNotFoundError):
            await client.get_file_content("org/repo", "missing.txt")


@pytest.mark.unit
async def test_get_readme_and_license() -> None:
    """README and license retrieval decode text and preserve NOASSERTION licenses."""
    readme_b64 = base64.b64encode(b"# RE:EXIST\n").decode("ascii")
    lic_b64 = base64.b64encode(b"Custom license text").decode("ascii")

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/readme"):
            return httpx.Response(
                200,
                json={
                    "name": "README.md",
                    "path": "README.md",
                    "sha": "4444444",
                    "size": 11,
                    "type": "file",
                    "encoding": "base64",
                    "content": readme_b64,
                },
            )
        if request.url.path.endswith("/license"):
            return httpx.Response(
                200,
                json={
                    "name": "LICENSE",
                    "path": "LICENSE",
                    "sha": "5555555",
                    "size": 19,
                    "encoding": "base64",
                    "content": lic_b64,
                    "license": {"key": "other", "name": "Other", "spdx_id": "NOASSERTION"},
                },
            )
        return httpx.Response(404)

    async with GitHubClient(http_transport=httpx.MockTransport(handler)) as client:
        readme = await client.get_readme("org/repo")
        license_info = await client.get_license("org/repo")

    assert readme.decoded_text == "# RE:EXIST\n"
    assert license_info.decoded_text == "Custom license text"
    assert license_info.license is not None
    assert license_info.license.spdx_id == "NOASSERTION"


@pytest.mark.unit
@pytest.mark.parametrize(
    "bad_path", ["", "/etc/passwd", "../secret", "a//b", "a\\b", "file\x00.py"]
)
def test_validate_repo_path_rejects_unsafe_paths(bad_path: str) -> None:
    """Path traversal, absolute paths, and NUL bytes are rejected."""
    with pytest.raises(ValueError):
        validate_repo_path(bad_path)
