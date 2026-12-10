"""Unit tests for bounded Python AST static analysis."""

import pytest

from reexist.afterlife.archaeology import analyze_python_source


@pytest.mark.unit
def test_analyze_python_source_extracts_symbols_and_obsolete_imports() -> None:
    """Extracts imports, classes, functions, __main__, and obsolete stdlib modules."""
    source = (
        "import imp\n"
        "from distutils.core import setup\n\n"
        "class Runner:\n"
        "    def run(self) -> None:\n"
        "        if True:\n"
        "            pass\n\n"
        'if __name__ == "__main__":\n'
        "    Runner().run()\n"
    )
    result = analyze_python_source("src/app.py", source)
    assert result.parsed_successfully is True
    assert result.imports == ["distutils", "imp"]
    assert result.classes == ["Runner"]
    assert result.functions == ["run"]
    assert result.has_main_entrypoint is True
    assert len(result.obsolete_constructs) == 2
    assert result.max_nesting_depth >= 1


@pytest.mark.unit
def test_analyze_python_source_handles_syntax_errors_and_oversized_files() -> None:
    """Syntax errors (e.g. Python 2 print) and oversized files are handled safely."""
    py2_result = analyze_python_source("legacy.py", "print 'hello world'\n")
    assert py2_result.parsed_successfully is False
    assert py2_result.parse_error is not None

    huge_result = analyze_python_source("huge.py", "x = 1\n" * 1000, max_bytes=100)
    assert huge_result.parsed_successfully is False
    assert "max_bytes" in (huge_result.parse_error or "")
