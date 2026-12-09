"""Foundation import and CLI entrypoint smoke tests."""

import importlib

import pytest

MODULE_PATHS = [
    "reexist",
    "reexist.afterlife",
    "reexist.beforelife",
    "reexist.agent",
    "reexist.intelligence",
    "reexist.models",
    "reexist.tools",
    "reexist.evidence",
    "reexist.scoring",
    "reexist.memory",
    "reexist.dossiers",
    "reexist.config",
    "reexist.cli",
]


@pytest.mark.unit
@pytest.mark.parametrize("module_path", MODULE_PATHS)
def test_package_modules_import_cleanly(module_path: str) -> None:
    """Every foundation module boundary must import without external credentials."""
    module = importlib.import_module(module_path)
    assert module.__name__ == module_path


@pytest.mark.unit
def test_cli_entrypoint_executes_without_credentials(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """The foundation CLI entrypoint must run cleanly without API keys."""
    from reexist import __version__
    from reexist.cli import main

    exit_code = main()
    captured = capsys.readouterr()

    assert exit_code == 0
    assert __version__ in captured.out

