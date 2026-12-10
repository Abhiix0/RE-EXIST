"""Safe, non-executing parsers for Python ecosystem manifests and lockfiles."""

from __future__ import annotations

import ast
import configparser
import tomllib
from typing import Any

from pydantic import Field

from reexist.models import ReexistBaseModel


class ParsedManifest(ReexistBaseModel):
    """Normalized metadata extracted from a Python manifest or lockfile."""

    file_path: str = Field(min_length=1)
    format: str = Field(min_length=1)
    package_name: str | None = Field(default=None)
    requires_python: str | None = Field(default=None)
    build_backend: str | None = Field(default=None)
    dependencies: list[str] = Field(default_factory=list)
    dev_dependencies: list[str] = Field(default_factory=list)
    resolved_packages: dict[str, str] = Field(default_factory=dict)
    entry_points: dict[str, str] = Field(default_factory=dict)
    is_dynamic_incomplete: bool = Field(default=False)
    warnings: list[str] = Field(default_factory=list)


def _parse_pyproject(path: str, content: str) -> ParsedManifest:
    warnings: list[str] = []
    try:
        data: dict[str, Any] = tomllib.loads(content)
    except tomllib.TOMLDecodeError as exc:
        return ParsedManifest(
            file_path=path,
            format="pyproject.toml",
            is_dynamic_incomplete=True,
            warnings=[f"Invalid TOML syntax: {exc}"],
        )

    project = data.get("project", {}) if isinstance(data.get("project"), dict) else {}
    build_sys = data.get("build-system", {}) if isinstance(data.get("build-system"), dict) else {}
    deps = [str(d) for d in project.get("dependencies", []) if isinstance(d, str)]

    dev_deps: list[str] = []
    dep_groups = (
        data.get("dependency-groups", {}) if isinstance(data.get("dependency-groups"), dict) else {}
    )
    for grp_items in dep_groups.values():
        if isinstance(grp_items, list):
            dev_deps.extend(str(item) for item in grp_items if isinstance(item, str))

    opt_deps = (
        project.get("optional-dependencies", {})
        if isinstance(project.get("optional-dependencies"), dict)
        else {}
    )
    for opt_items in opt_deps.values():
        if isinstance(opt_items, list):
            dev_deps.extend(str(item) for item in opt_items if isinstance(item, str))

    # Poetry fallback
    tool_poetry = (
        data.get("tool", {}).get("poetry", {})
        if isinstance(data.get("tool"), dict) and isinstance(data["tool"].get("poetry"), dict)
        else {}
    )
    if not deps and isinstance(tool_poetry.get("dependencies"), dict):
        for pkg, spec in tool_poetry["dependencies"].items():
            if pkg.lower() == "python":
                continue
            deps.append(f"{pkg} ({spec})" if isinstance(spec, str) else str(pkg))

    scripts = project.get("scripts", {}) if isinstance(project.get("scripts"), dict) else {}
    entry_points = {str(k): str(v) for k, v in scripts.items()}

    return ParsedManifest(
        file_path=path,
        format="pyproject.toml",
        package_name=project.get("name") or tool_poetry.get("name"),
        requires_python=project.get("requires-python"),
        build_backend=build_sys.get("build-backend"),
        dependencies=deps,
        dev_dependencies=dev_deps,
        entry_points=entry_points,
        warnings=warnings,
    )


def _parse_requirements(path: str, content: str) -> ParsedManifest:
    deps: list[str] = []
    warnings: list[str] = []
    for raw_line in content.splitlines():
        line = raw_line.split("#", 1)[0].strip()
        if not line:
            continue
        if line.startswith(("-r ", "--requirement ", "-e ", "--editable ", "-c ")):
            warnings.append(f"Skipped directive '{line[:60]}' in {path}.")
            continue
        deps.append(line)
    return ParsedManifest(
        file_path=path, format="requirements", dependencies=deps, warnings=warnings
    )


def _parse_setup_cfg(path: str, content: str) -> ParsedManifest:
    parser = configparser.RawConfigParser()
    try:
        parser.read_string(content)
    except configparser.Error as exc:
        return ParsedManifest(
            file_path=path,
            format="setup.cfg",
            is_dynamic_incomplete=True,
            warnings=[f"Invalid setup.cfg syntax: {exc}"],
        )

    pkg_name = parser.get("metadata", "name", fallback=None)
    req_py = parser.get("options", "python_requires", fallback=None)
    raw_install = parser.get("options", "install_requires", fallback="")
    deps = [line.strip() for line in raw_install.splitlines() if line.strip()]
    return ParsedManifest(
        file_path=path,
        format="setup.cfg",
        package_name=pkg_name,
        requires_python=req_py,
        dependencies=deps,
    )


def _parse_pipfile(path: str, content: str) -> ParsedManifest:
    try:
        data = tomllib.loads(content)
    except tomllib.TOMLDecodeError as exc:
        return ParsedManifest(
            file_path=path,
            format="Pipfile",
            is_dynamic_incomplete=True,
            warnings=[f"Invalid Pipfile TOML: {exc}"],
        )
    pkgs = data.get("packages", {}) if isinstance(data.get("packages"), dict) else {}
    dev_pkgs = data.get("dev-packages", {}) if isinstance(data.get("dev-packages"), dict) else {}
    req = data.get("requires", {}) if isinstance(data.get("requires"), dict) else {}
    return ParsedManifest(
        file_path=path,
        format="Pipfile",
        requires_python=req.get("python_version"),
        dependencies=[str(k) for k in pkgs],
        dev_dependencies=[str(k) for k in dev_pkgs],
    )


def _parse_lockfile(path: str, content: str, fmt: str) -> ParsedManifest:
    try:
        data = tomllib.loads(content)
    except tomllib.TOMLDecodeError as exc:
        return ParsedManifest(
            file_path=path,
            format=fmt,
            is_dynamic_incomplete=True,
            warnings=[f"Invalid lockfile TOML: {exc}"],
        )
    resolved: dict[str, str] = {}
    for pkg in data.get("package", []):
        if isinstance(pkg, dict) and "name" in pkg and "version" in pkg:
            resolved[str(pkg["name"])] = str(pkg["version"])
    return ParsedManifest(file_path=path, format=fmt, resolved_packages=resolved)


def _parse_setup_py_static(path: str, content: str) -> ParsedManifest:
    """Inspect setup.py via AST literals only; never execute setup.py."""
    warnings = ["setup.py is dynamic; static extraction is incomplete and never executed."]
    deps: list[str] = []
    pkg_name: str | None = None
    req_py: str | None = None

    try:
        tree = ast.parse(content)
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == "setup"
            ):
                for kw in node.keywords:
                    if kw.arg == "name" and isinstance(kw.value, ast.Constant):
                        if isinstance(kw.value.value, str):
                            pkg_name = kw.value.value
                    elif kw.arg == "python_requires" and isinstance(kw.value, ast.Constant):
                        if isinstance(kw.value.value, str):
                            req_py = kw.value.value
                    elif kw.arg == "install_requires" and isinstance(kw.value, ast.List):
                        for elt in kw.value.elts:
                            if isinstance(elt, ast.Constant) and isinstance(elt.value, str):
                                deps.append(elt.value)
    except (SyntaxError, ValueError):
        warnings.append("Failed to parse setup.py AST.")

    return ParsedManifest(
        file_path=path,
        format="setup.py",
        package_name=pkg_name,
        requires_python=req_py,
        dependencies=deps,
        is_dynamic_incomplete=True,
        warnings=warnings,
    )


def parse_manifest_file(path: str, content: str) -> ParsedManifest:
    """Safely parse a supported Python manifest or lockfile without code execution."""
    name = path.rsplit("/", 1)[-1].lower()
    if name == "pyproject.toml":
        return _parse_pyproject(path, content)
    if name == "setup.cfg":
        return _parse_setup_cfg(path, content)
    if name == "pipfile":
        return _parse_pipfile(path, content)
    if name in {"uv.lock", "poetry.lock"}:
        return _parse_lockfile(path, content, name)
    if name == "setup.py":
        return _parse_setup_py_static(path, content)
    if "requirements" in name and name.endswith(".txt"):
        return _parse_requirements(path, content)
    return ParsedManifest(
        file_path=path,
        format="unsupported",
        is_dynamic_incomplete=True,
        warnings=[f"Unsupported manifest format: {path}"],
    )
