"""Architecture boundary tests for the object list tag filter.

Executable specification of the rules defined in ``scene.md``:

- The Scene is authoritative for object membership and spatial state.
- Editors access the Scene through read-only ``SceneQuery``.
- The UI must not mutate Scene membership or DomainObjectStore records
  when filtering objects by tag.

These tests use AST inspection so they enforce boundaries without
requiring runtime imports.
"""

from __future__ import annotations

import ast
from pathlib import Path

SRC_ROOT = Path(__file__).parent.parent.parent / "src" / "cranioz"


def _get_imports(file_path: Path) -> set[str]:
    if not file_path.exists():
        return set()

    tree = ast.parse(file_path.read_text(encoding="utf-8"))
    imports: set[str] = set()

    def _visit(node: ast.AST) -> None:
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


def test_object_list_widget_does_not_import_scene_mutating_apis() -> None:
    """ObjectListWidget must not import Scene write APIs or mutate store.

    The widget may import SceneQuery (read-only) and DomainObjectStore
    (read-only via get_record), but must not import Scene.add_object /
    remove_object or store mutators such as add / remove / update_record
    as a consequence of tag filtering.
    """
    target = SRC_ROOT / "editors" / "builtin" / "object_list" / "widget.py"
    imports = _get_imports(target)

    # Allowed read-only contracts.
    allowed = {
        "cranioz.application.scene.scene_query",
        "cranioz.domain.scene.domain_object_store",
    }

    # Scene mutation APIs are forbidden in the widget.
    forbidden_scene = {
        "cranioz.domain.scene.scene.Scene.add_object",
        "cranioz.domain.scene.scene.Scene.remove_object",
    }

    forbidden_store_mutators = {
        "cranioz.domain.scene.domain_object_store.DomainObjectStore.add",
        "cranioz.domain.scene.domain_object_store.DomainObjectStore.remove",
        "cranioz.domain.scene.domain_object_store.DomainObjectStore.update_record",
    }

    for imp in imports:
        assert imp not in forbidden_scene, (
            f"{target.name} imports '{imp}'. "
            f"Tag filter must not mutate Scene membership."
        )
        assert imp not in forbidden_store_mutators, (
            f"{target.name} imports '{imp}'. "
            f"Tag filter must not mutate DomainObjectStore records."
        )

    # Read-only contracts must remain available.
    assert any(
        imp.startswith("cranioz.application.scene.scene_query") for imp in imports
    ), (
        f"{target.name} must import SceneQuery for read-only Scene access."
    )
