"""Architecture boundary tests for the configuration subsystem.

These tests inspect runtime imports with AST so they also cover modules
not exercised by the current test imports, and fail loudly if a package
path stops containing Python files.
"""

from __future__ import annotations

import ast
from collections.abc import Iterator
from pathlib import Path

SRC_ROOT = Path(__file__).parent.parent.parent / "src" / "cranioz"


def _is_type_checking_test(test: ast.expr) -> bool:
    if isinstance(test, ast.Name) and test.id == "TYPE_CHECKING":
        return True
    return bool(
        isinstance(test, ast.Attribute)
        and isinstance(test.value, ast.Name)
        and test.value.id == "typing"
        and test.attr == "TYPE_CHECKING"
    )


def _get_imports(file_path: Path) -> set[str]:
    tree = ast.parse(file_path.read_text(encoding="utf-8"))
    imports: set[str] = set()

    def _visit(node: ast.AST) -> None:
        if isinstance(node, ast.If) and _is_type_checking_test(node.test):
            for child in node.orelse:
                _visit(child)
            return

        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.add(alias.name)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.add(node.module)
            for alias in node.names:
                imports.add(f"{node.module}.{alias.name}")

        for child in ast.iter_child_nodes(node):
            _visit(child)

    _visit(tree)
    return imports


def _package_files(package_path: Path) -> list[Path]:
    files = sorted(package_path.rglob("*.py"))
    assert files, f"No Python files found under {package_path}."
    return files


def _iter_imports(files: list[Path]) -> Iterator[tuple[Path, str]]:
    for file_path in files:
        for imported in sorted(_get_imports(file_path)):
            yield file_path, imported


def _assert_no_forbidden_imports(
    package_path: Path,
    forbidden_prefixes: tuple[str, ...],
    reason: str,
) -> None:
    files = _package_files(package_path)
    for file_path, imported in _iter_imports(files):
        for prefix in forbidden_prefixes:
            assert not imported.startswith(prefix), (
                f"{file_path.relative_to(SRC_ROOT)} imports '{imported}'. "
                f"{reason}: must not depend on {prefix}."
            )


def test_config_has_no_higher_layer_runtime_imports() -> None:
    _assert_no_forbidden_imports(
        SRC_ROOT / "config",
        (
            "cranioz.application",
            "cranioz.infrastructure",
            "cranioz.ui",
            "cranioz.editors",
            "cranioz.modules",
            "cranioz.settings",
            "cranioz.main_window",
            "PySide6",
        ),
        "Config layer isolation",
    )


def test_builtin_setting_definitions_have_no_higher_layer_runtime_imports() -> None:
    _assert_no_forbidden_imports(
        SRC_ROOT / "settings",
        (
            "cranioz.application",
            "cranioz.infrastructure",
            "cranioz.ui",
            "cranioz.editors",
            "cranioz.modules",
            "cranioz.main_window",
            "PySide6",
        ),
        "Setting definitions isolation",
    )


def test_application_configuration_has_no_adapter_ui_or_qt_runtime_imports() -> None:
    _assert_no_forbidden_imports(
        SRC_ROOT / "application" / "configuration",
        (
            "cranioz.infrastructure",
            "cranioz.ui",
            "cranioz.editors",
            "cranioz.modules",
            "cranioz.main_window",
            "PySide6",
        ),
        "Application configuration isolation",
    )


def test_infrastructure_configuration_has_no_ui_editor_or_module_runtime_imports() -> None:
    _assert_no_forbidden_imports(
        SRC_ROOT / "infrastructure" / "configuration",
        (
            "cranioz.ui",
            "cranioz.editors",
            "cranioz.modules",
            "cranioz.main_window",
            "cranioz.infrastructure.settings",
            "PySide6",
        ),
        "Configuration infrastructure isolation",
    )
