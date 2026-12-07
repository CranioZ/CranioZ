"""Unit tests for AreaEditorController."""

from __future__ import annotations

import logging

import pytest
from tests.fixtures.editors.test_editor import DummyEditor

from cranioz.editors.core.editor.base_editor import Editor
from cranioz.editors.core.editor.editor_catalog import EditorCatalog
from cranioz.editors.core.editor.editor_registry import EditorRegistry
from cranioz.ui.workspace.areas.area import Area
from cranioz.ui.workspace.areas.area_editor_controller import (
    AreaEditorController,
    AreaEditorControllerError,
)
from cranioz.ui.workspace.areas.area_manager import AreaManager
from cranioz.ui.workspace.areas.editor_layout_spec import (
    EditorLayoutSpec,
    EditorStackOrientation,
    LayoutType,
    SplitDirection,
)
from cranioz.ui.workspace.areas.placement import Placement


class SpyEditor(DummyEditor):
    """DummyEditor that counts lifecycle calls."""

    def __init__(self, editor_id: str = "editor.spy") -> None:
        super().__init__(editor_id=editor_id)
        self.initialize_calls = 0
        self.dispose_calls = 0
        self.activate_calls = 0
        self.deactivate_calls = 0

    def initialize(self, context) -> None:  # type: ignore[override]
        self.initialize_calls += 1
        super().initialize(context)

    def dispose(self) -> None:  # type: ignore[override]
        self.dispose_calls += 1
        super().dispose()

    def activate(self) -> None:
        self.activate_calls += 1
        super().activate()

    def deactivate(self) -> None:
        self.deactivate_calls += 1
        super().deactivate()


def _area(area_id: str = "area.central", placement: Placement = Placement.CENTRAL) -> Area:
    return Area(area_id=area_id, title=area_id, placement=placement)


@pytest.fixture
def manager() -> AreaManager:
    return AreaManager()


@pytest.fixture
def controller(manager: AreaManager) -> AreaEditorController:
    return AreaEditorController(manager)


def test_attach_adds_editor_and_sets_flat_spec(
    manager: AreaManager, controller: AreaEditorController
) -> None:
    area = _area()
    manager.register(area)
    editor = DummyEditor(editor_id="editor.a")

    controller.attach(editor, "area.central")

    assert area.contains("editor.a")
    assert area.editor_layout_spec is not None
    assert area.editor_layout_spec.type is LayoutType.LEAF


def test_area_operations_are_logged_to_the_areas_namespace(
    manager: AreaManager,
    controller: AreaEditorController,
    caplog: pytest.LogCaptureFixture,
) -> None:
    area = _area()
    manager.register(area)

    with caplog.at_level(
        logging.INFO,
        logger="cranioz.ui.workspace.areas.area_editor_controller",
    ):
        controller.attach(DummyEditor(editor_id="editor.a"), "area.central")
        controller.detach("editor.a", "area.central")

    messages = "\n".join(record.getMessage() for record in caplog.records)
    assert "attached editor_id='editor.a' to area_id='area.central'" in messages
    assert "detached editor_id='editor.a' from area_id='area.central'" in messages


def test_attach_does_not_dispose_or_initialize(
    manager: AreaManager, controller: AreaEditorController
) -> None:
    area = _area()
    manager.register(area)
    editor = SpyEditor(editor_id="editor.a")

    controller.attach(editor, "area.central")

    assert editor.dispose_calls == 0
    assert editor.initialize_calls == 0


def test_attach_same_area_is_noop(manager: AreaManager, controller: AreaEditorController) -> None:
    area = _area()
    manager.register(area)
    editor = DummyEditor(editor_id="editor.a")
    controller.attach(editor, "area.central")

    controller.attach(editor, "area.central")

    assert area.editor_count() == 1


def test_attach_unknown_area_raises(manager: AreaManager, controller: AreaEditorController) -> None:
    editor = DummyEditor(editor_id="editor.a")
    with pytest.raises(AreaEditorControllerError):
        controller.attach(editor, "area.missing")


def test_attach_moves_instance_from_other_area(
    manager: AreaManager, controller: AreaEditorController
) -> None:
    left = _area("area.left", Placement.LEFT)
    central = _area()
    manager.register(left)
    manager.register(central)
    editor = DummyEditor(editor_id="editor.a")
    controller.attach(editor, "area.left")

    controller.attach(editor, "area.central")

    assert not left.contains("editor.a")
    assert central.contains("editor.a")
    assert central.get_editor("editor.a") is editor
    assert left.editor_layout_spec is None


def test_detach_removes_without_dispose(
    manager: AreaManager, controller: AreaEditorController
) -> None:
    area = _area()
    manager.register(area)
    editor = SpyEditor(editor_id="editor.a")
    controller.attach(editor, "area.central")

    removed = controller.detach("editor.a", "area.central")

    assert removed is editor
    assert not area.contains("editor.a")
    assert editor.dispose_calls == 0
    assert area.editor_layout_spec is None


def test_detach_unknown_is_noop(manager: AreaManager, controller: AreaEditorController) -> None:
    area = _area()
    manager.register(area)
    assert controller.detach("editor.missing", "area.central") is None


def test_move_between_areas(manager: AreaManager, controller: AreaEditorController) -> None:
    left = _area("area.left", Placement.LEFT)
    central = _area()
    manager.register(left)
    manager.register(central)
    editor = DummyEditor(editor_id="editor.a")
    controller.attach(editor, "area.left")

    moved = controller.move("editor.a", "area.left", "area.central")

    assert moved is editor
    assert central.contains("editor.a")
    assert not left.contains("editor.a")


def test_attach_second_editor_converts_leaf_to_stack(
    manager: AreaManager, controller: AreaEditorController
) -> None:
    area = _area()
    manager.register(area)
    controller.attach(DummyEditor(editor_id="editor.a"), "area.central")

    controller.attach(DummyEditor(editor_id="editor.b"), "area.central")

    spec = area.editor_layout_spec
    assert spec is not None
    assert spec.type is LayoutType.SPLIT
    assert spec.direction is SplitDirection.HORIZONTAL
    assert spec.stacked is True
    assert spec.orientation is EditorStackOrientation.BOTTOM
    assert len(spec.children) == 2


def test_detach_collapses_split_to_leaf(
    manager: AreaManager, controller: AreaEditorController
) -> None:
    area = _area()
    manager.register(area)
    controller.attach(DummyEditor(editor_id="editor.a"), "area.central")
    controller.attach(DummyEditor(editor_id="editor.b"), "area.central")

    controller.detach("editor.b", "area.central")

    spec = area.editor_layout_spec
    assert spec is not None
    assert spec.type is LayoutType.LEAF
    assert spec.editor_id == "editor.a"


def test_split_with_duplicate_creates_two_panes(
    manager: AreaManager,
    controller: AreaEditorController,
) -> None:
    area = _area()
    manager.register(area)
    controller.attach(DummyEditor(editor_id="editor.a"), "area.central")

    controller.split_with_duplicate(
        "area.central",
        "editor.a",
        DummyEditor(editor_id="editor.a.2"),
        SplitDirection.VERTICAL,
    )

    spec = area.editor_layout_spec
    assert spec is not None
    assert spec.type is LayoutType.SPLIT
    assert spec.direction is SplitDirection.VERTICAL
    assert spec.stacked is False
    assert tuple(child.editor_id for child in spec.children) == (
        "editor.a",
        "editor.a.2",
    )
    assert tuple(editor.editor_id for editor in area.editors()) == (
        "editor.a",
        "editor.a.2",
    )


def test_split_with_duplicate_preserves_existing_stack(
    manager: AreaManager,
    controller: AreaEditorController,
) -> None:
    area = _area()
    manager.register(area)
    a = DummyEditor(editor_id="editor.a")
    b = DummyEditor(editor_id="editor.b")
    area.add_editor(a)
    area.add_editor(b)
    area.set_editor_layout_spec(
        EditorLayoutSpec.stack(
            children=(
                EditorLayoutSpec.leaf("editor.a"),
                EditorLayoutSpec.leaf("editor.b"),
            )
        )
    )

    controller.split_with_duplicate(
        "area.central",
        "editor.a",
        DummyEditor(editor_id="editor.a.2"),
        SplitDirection.HORIZONTAL,
    )

    spec = area.editor_layout_spec
    assert spec is not None
    assert spec.type is LayoutType.SPLIT
    assert spec.direction is SplitDirection.HORIZONTAL
    assert spec.stacked is False
    assert spec.children[0].stacked is True
    assert spec.children[1] == EditorLayoutSpec.leaf("editor.a.2")


def test_attach_preserves_stack_direction_and_orientation(
    manager: AreaManager, controller: AreaEditorController
) -> None:
    area = _area()
    manager.register(area)
    a = DummyEditor(editor_id="editor.a")
    b = DummyEditor(editor_id="editor.b")
    area.add_editor(a)
    area.add_editor(b)
    area.set_editor_layout_spec(
        EditorLayoutSpec.stack(
            children=(
                EditorLayoutSpec.leaf("editor.a"),
                EditorLayoutSpec.leaf("editor.b"),
            ),
            direction=SplitDirection.VERTICAL,
            orientation=EditorStackOrientation.LEFT,
        )
    )

    c = DummyEditor(editor_id="editor.c")
    controller.attach(c, "area.central")

    spec = area.editor_layout_spec
    assert spec is not None
    assert spec.stacked is True
    assert spec.direction is SplitDirection.VERTICAL
    assert spec.orientation is EditorStackOrientation.LEFT
    assert len(spec.children) == 3


def test_attach_by_id_requires_registry(manager: AreaManager) -> None:
    controller = AreaEditorController(manager)
    area = _area()
    manager.register(area)
    with pytest.raises(AreaEditorControllerError):
        controller.attach_by_id("editor.a", "area.central")


def test_attach_by_id_creates_via_registry(manager: AreaManager) -> None:
    registry = EditorRegistry()
    registry.register("editor.a", DummyEditor)
    controller = AreaEditorController(manager, editor_registry=registry)
    area = _area()
    manager.register(area)

    editor = controller.attach_by_id("editor.a", "area.central")

    assert isinstance(editor, Editor)
    assert area.contains("editor.a")
    assert editor.editor_id == "editor.a"


def test_candidates_for_without_catalog_returns_empty(
    manager: AreaManager,
) -> None:
    controller = AreaEditorController(manager)

    assert controller.candidates_for("area.missing") == ()


def test_candidates_for_uses_catalog_and_excludes_hosted_editors(
    manager: AreaManager,
) -> None:
    registry = EditorRegistry()
    registry.register("editor.a", DummyEditor)
    registry.register("editor.b", DummyEditor)
    catalog = EditorCatalog.empty(registry)
    controller = AreaEditorController(
        manager,
        editor_registry=registry,
        editor_catalog=catalog,
    )
    area = _area()
    manager.register(area)
    area.add_editor(DummyEditor(editor_id="editor.a"))

    candidates = controller.candidates_for("area.central")

    assert tuple(candidate.editor_id for candidate in candidates) == ("editor.b",)


def test_candidates_for_unknown_area_raises(manager: AreaManager) -> None:
    registry = EditorRegistry()
    registry.register("editor.a", DummyEditor)
    controller = AreaEditorController(
        manager,
        editor_catalog=EditorCatalog.empty(registry),
    )

    with pytest.raises(AreaEditorControllerError, match="area_id not registered"):
        controller.candidates_for("area.missing")


def test_available_editors_default_empty(controller: AreaEditorController) -> None:
    assert controller.available_editors() == ()


def test_set_available(controller: AreaEditorController) -> None:
    editor = DummyEditor(editor_id="editor.a")
    controller.set_available((editor,))
    assert controller.available_editors() == (editor,)
