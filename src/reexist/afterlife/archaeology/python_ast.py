"""Bounded Python AST static analysis for AFTERLIFE technical archaeology."""

from __future__ import annotations

import ast

from pydantic import Field

from reexist.models import ReexistBaseModel

_OBSOLETE_MODULES = {
    "imp": "Uses removed/deprecated stdlib 'imp' module (use importlib).",
    "optparse": "Uses legacy 'optparse' (superseded by argparse/typer).",
    "distutils": "Uses 'distutils' (removed in Python 3.12).",
    "cgi": "Uses 'cgi' (removed in Python 3.13).",
    "cgitb": "Uses 'cgitb' (removed in Python 3.13).",
    "pkg_resources": "Uses legacy 'pkg_resources' (prefer importlib.metadata).",
}


class PythonFileAnalysis(ReexistBaseModel):
    """Static AST summary for a single Python source file."""

    file_path: str = Field(min_length=1)
    parsed_successfully: bool = Field(default=True)
    parse_error: str | None = Field(default=None)
    line_count: int = Field(default=0, ge=0)
    imports: list[str] = Field(default_factory=list)
    classes: list[str] = Field(default_factory=list)
    functions: list[str] = Field(default_factory=list)
    has_main_entrypoint: bool = Field(default=False)
    obsolete_constructs: list[str] = Field(default_factory=list)
    max_nesting_depth: int = Field(default=0, ge=0)


def _compute_max_depth(node: ast.AST, depth: int = 0) -> int:
    block_types = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.With, ast.AsyncWith, ast.Try)
    next_depth = depth + 1 if isinstance(node, block_types) else depth
    best = next_depth
    for child in ast.iter_child_nodes(node):
        best = max(best, _compute_max_depth(child, next_depth))
    return best


def _is_main_guard(node: ast.If) -> bool:
    test = node.test
    if not isinstance(test, ast.Compare) or len(test.comparators) != 1:
        return False
    left = test.left
    right = test.comparators[0]
    return (
        isinstance(left, ast.Name)
        and left.id == "__name__"
        and isinstance(right, ast.Constant)
        and right.value == "__main__"
    )


def analyze_python_source(
    file_path: str,
    source: str,
    *,
    max_bytes: int = 250_000,
) -> PythonFileAnalysis:
    """Safely parse Python source via stdlib AST without executing or importing it."""
    line_count = len(source.splitlines())
    if len(source.encode("utf-8", errors="replace")) > max_bytes:
        return PythonFileAnalysis(
            file_path=file_path,
            parsed_successfully=False,
            parse_error=f"Source exceeds max_bytes ({max_bytes}).",
            line_count=line_count,
        )

    try:
        tree = ast.parse(source, filename=file_path)
    except (SyntaxError, ValueError, RecursionError) as exc:
        return PythonFileAnalysis(
            file_path=file_path,
            parsed_successfully=False,
            parse_error=f"{type(exc).__name__}: {exc}",
            line_count=line_count,
        )

    imports: set[str] = set()
    classes: list[str] = []
    functions: list[str] = []
    obsolete: set[str] = set()
    has_main = False

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root_mod = alias.name.split(".")[0]
                imports.add(root_mod)
                if root_mod in _OBSOLETE_MODULES:
                    obsolete.add(_OBSOLETE_MODULES[root_mod])
        elif isinstance(node, ast.ImportFrom) and node.module:
            root_mod = node.module.split(".")[0]
            imports.add(root_mod)
            if root_mod in _OBSOLETE_MODULES:
                obsolete.add(_OBSOLETE_MODULES[root_mod])
        elif isinstance(node, ast.ClassDef):
            classes.append(node.name)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            functions.append(node.name)
        elif isinstance(node, ast.If) and _is_main_guard(node):
            has_main = True

    return PythonFileAnalysis(
        file_path=file_path,
        parsed_successfully=True,
        line_count=line_count,
        imports=sorted(imports),
        classes=classes,
        functions=functions,
        has_main_entrypoint=has_main,
        obsolete_constructs=sorted(obsolete),
        max_nesting_depth=_compute_max_depth(tree),
    )
