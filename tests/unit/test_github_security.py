"""Security regression tests for the read-only GitHub intelligence layer."""

import base64

import httpx
import pytest
from pydantic import SecretStr, ValidationError

from reexist.intelligence.github import (
    GitHubClient,
    GitHubConfig,
    GitHubRedirectError,
    GitHubTransport,
    validate_git_ref,
    validate_repo_path,
)


@pytest.mark.unit
def test_client_exposes_only_read_only_operations() -> None:
    """GitHubClient must not expose write, mutation, or shell execution methods."""
    forbidden_prefixes = ("create_", "delete_", "update_", "fork_", "post_", "merge_", "exec_")
    public_methods = [name for name in dir(GitHubClient) if not name.startswith("_")]
    for method in public_methods:
        assert not method.startswith(forbidden_prefixes), f"Unexpected write method: {method}"


@pytest.mark.unit
def test_header_injection_in_token_and_user_agent_is_rejected() -> None:
    """Tokens and user-agent strings containing CR/LF/NUL are rejected."""
    with pytest.raises(ValidationError):
        GitHubConfig(token="ghp_abc\r\nX-Injected: true")

    with pytest.raises(ValidationError):
        GitHubConfig(user_agent="reexist/0.1.0\nEvil-Header: 1")


@pytest.mark.unit
@pytest.mark.parametrize(
    "unsafe_path",
    [
        "README.md?ref=evil",
        "README.md#fragment",
        "src/\n/app.py",
        "../outside",
    ],
)
def test_repo_path_rejects_query_fragment_and_control_injection(unsafe_path: str) -> None:
    """Repository paths reject query strings, fragments, and control characters."""
    with pytest.raises(ValueError):
        validate_repo_path(unsafe_path)


@pytest.mark.unit
@pytest.mark.parametrize(
    "unsafe_ref",
    [
        "",
        "main?recursive=0",
        "main#frag",
        "main with spaces",
        "../other",
        "main\n",
    ],
)
def test_git_ref_rejects_injection_attempts(unsafe_ref: str) -> None:
    """Git refs reject whitespace, query/fragment markers, and path traversal."""
    with pytest.raises(ValueError):
        validate_git_ref(unsafe_ref)


@pytest.mark.unit
async def test_credentials_do_not_leak_in_exceptions_or_cross_origin_calls() -> None:
    """Auth tokens never appear in raised errors or cross-origin requests."""
    secret = "ghp_very_sensitive_token_999"
    config = GitHubConfig(token=SecretStr(secret))

    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            302, headers={"Location": f"https://attacker.example.com/?token={secret}"}
        )

    async with GitHubTransport(
        config,
        http_transport=httpx.MockTransport(handler),
    ) as transport:
        with pytest.raises(GitHubRedirectError) as redirect_exc:
            await transport.get_json("https://attacker.example.com/repos/a/b")
        assert secret not in str(redirect_exc.value)
        with pytest.raises(GitHubRedirectError) as provider_redirect_exc:
            await transport.get_json("/repos/a/b")
        assert secret not in str(provider_redirect_exc.value)


async def test_repository_file_paths_encode_literal_percent_signs() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.raw_path == b"/repos/a/b/contents/%252e%252e/module.py"
        return httpx.Response(
            200,
            json={
                "name": "module.py",
                "path": "%2e%2e/module.py",
                "sha": "1234567",
                "size": 0,
                "type": "file",
                "encoding": "base64",
                "content": "",
            },
        )

    async with GitHubClient(http_transport=httpx.MockTransport(handler)) as github:
        await github.get_file_content("a/b", "%2e%2e/module.py")


@pytest.mark.unit
async def test_oversized_base64_payload_with_spoofed_size_is_blocked() -> None:
    """Base64 payloads exceeding max_decoded_file_bytes are blocked even if size is spoofed."""
    huge_b64 = base64.b64encode(b"A" * 4096).decode("ascii")

    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "name": "spoofed.txt",
                "path": "spoofed.txt",
                "sha": "1234567",
                "size": 10,
                "type": "file",
                "encoding": "base64",
                "content": huge_b64,
            },
        )

    config = GitHubConfig(max_decoded_file_bytes=1024)
    async with GitHubClient(config, http_transport=httpx.MockTransport(handler)) as client:
        file_obj = await client.get_file_content("org/repo", "spoofed.txt")

    assert file_obj.truncated_or_oversized is True
    assert file_obj.decoded_text is None
