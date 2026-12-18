"""Report local defaults and provider configuration without making requests."""

from __future__ import annotations

import argparse
from importlib.util import find_spec

from reexist.agent.config import ModelProviderConfig, ModelProviderKind
from reexist.cli.presentation import make_console, text
from reexist.cli.product import print_json
from reexist.intelligence.github import GitHubConfig
from reexist.models import InvestigationBudget


def register_config[P: argparse.ArgumentParser](subparsers: argparse._SubParsersAction[P]) -> None:
    config = subparsers.add_parser("config", help="Show local defaults and provider configuration.")
    config.add_argument(
        "--json", dest="json_output", action="store_true", default=argparse.SUPPRESS
    )


def run_config(args: argparse.Namespace, github: GitHubConfig | None = None) -> int:
    providers: dict[str, str] = {
        "github_rest": "anonymous",
        "github_discussions": "requires GITHUB_TOKEN",
        "pypi": "enabled by default",
        "osv": "enabled by default for recovery",
        "depsdev": "enabled by default for recovery",
        "hacker_news": "available for BEFORELIFE",
        "stack_exchange": "available for BEFORELIFE",
        "web_search": "optional adapter available" if find_spec("ddgs") else "adapter unavailable",
    }
    try:
        github = github if github is not None else GitHubConfig.from_env()
        if github.is_authenticated:
            providers["github_rest"] = "credential present"
            providers["github_discussions"] = "credential present"
    except ValueError:
        providers["github_rest"] = "invalid GitHub configuration"
        providers["github_discussions"] = "GitHub configuration needs review"

    try:
        model = ModelProviderConfig.from_env()
        provider = model.provider.value
        if model.provider is ModelProviderKind.TEST:
            model_status = "deterministic mode"
        elif model.requires_api_key and model.api_key is None:
            model_status = "credential missing"
        elif model.requires_api_key:
            model_status = "credential present; explicit opt-in required"
        else:
            model_status = "configured; endpoint and model availability unverified"
    except ValueError:
        provider = "unknown"
        model_status = "invalid model configuration; check REEXIST_LLM_PROVIDER and model setup"

    payload = {
        "database": {"path": str(args.db_path), "exists": args.db_path.is_file()},
        "cache": "enabled by default for supported recovery providers",
        "providers": providers,
        "inference": {"provider": provider, "status": model_status},
        "defaults": InvestigationBudget(max_duration_seconds=180, max_candidates=5).model_dump(
            mode="json"
        ),
    }
    if args.json_output:
        print_json(payload)
    else:
        console = make_console()
        console.print(text(args.db_path, style="brand"))
        console.print(text(f"Inference · {provider} · {model_status}"))
        for name, status in providers.items():
            console.print(text(name.replace("_", " "), style="muted"), text(status))
        console.print(text(payload["cache"]))
    return 0
