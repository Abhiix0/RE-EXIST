"""Unit tests for GitHub intelligence configuration."""

import pytest
from pydantic import SecretStr, ValidationError

from reexist.intelligence.github import DEFAULT_GITHUB_API_VERSION, GitHubConfig


@pytest.mark.unit
def test_default_config_works_without_credentials() -> None:
    """GitHubConfig initializes cleanly for unauthenticated usage."""
    config = GitHubConfig.from_env({})
    assert config.token is None
    assert config.is_authenticated is False
    assert config.api_version == DEFAULT_GITHUB_API_VERSION
    assert str(config.base_url).rstrip("/") == "https://api.github.com"
    assert config.request_budget == 50


@pytest.mark.unit
def test_token_is_redacted_in_repr_and_serialization() -> None:
    """Configured tokens must not leak via repr, str, JSON, or redacted_summary."""
    secret = "ghp_super_secret_token_value_12345"
    config = GitHubConfig(token=SecretStr(secret))

    assert config.is_authenticated is True
    assert secret not in repr(config)
    assert secret not in str(config)
    assert secret not in config.model_dump_json()
    assert secret not in str(config.redacted_summary())


@pytest.mark.unit
def test_from_env_parses_overrides_and_treats_blank_token_as_none() -> None:
    """Environment overrides populate typed fields and ignore blank tokens."""
    config = GitHubConfig.from_env(
        {
            "GITHUB_TOKEN": "   ",
            "REEXIST_GITHUB_TIMEOUT_SECONDS": "20.5",
            "REEXIST_GITHUB_MAX_RETRIES": "2",
            "REEXIST_GITHUB_PER_PAGE": "50",
            "REEXIST_GITHUB_REQUEST_BUDGET": "100",
            "REEXIST_GITHUB_USER_AGENT": "reexist-test/1.0",
        }
    )
    assert config.token is None
    assert config.is_authenticated is False
    assert config.timeout_seconds == 20.5
    assert config.max_retries == 2
    assert config.per_page == 50
    assert config.request_budget == 100
    assert config.user_agent == "reexist-test/1.0"


@pytest.mark.unit
@pytest.mark.parametrize(
    "invalid_kwargs",
    [
        {"base_url": "http://api.github.com"},
        {"timeout_seconds": 0},
        {"max_retries": -1},
        {"max_concurrent_requests": 0},
        {"per_page": 101},
        {"max_pages": 0},
        {"request_budget": 0},
        {"user_agent": "ab"},
    ],
)
def test_invalid_github_config_rejected(invalid_kwargs: dict[str, object]) -> None:
    """Invalid bounds or non-HTTPS remote URLs are rejected."""
    with pytest.raises(ValidationError):
        GitHubConfig.model_validate(invalid_kwargs)
