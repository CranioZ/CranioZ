"""Tests for the TomographyEditor View Layout Tree switching (Slice 4B.5).

The View Layout Tree lives inside the Editor (ADR-0013), not in the
Workspace. These tests verify that:

* the default layout is the 2x2 grid;
* ``set_view_layout()`` accepts a valid ``ViewLayoutSpec`` and replaces
  the current layout;
* ``set_view_layout()`` rejects a spec referencing an unknown ``view_id``;
* the convenience methods (1x1, 2 vertical, 2 horizontal, 1x3, 3x1,
  3x3, panoramic, ATM) each produce the expected spec;
* ``content_widget()`` re-renders after a layout change.

VTK is not initialized in these tests: the conftest patches
``Viewport3DView`` so no OpenGL context is created.
"""

from __future__ import annotations

import gc
from unittest.mock import MagicMock

import pytest
from PySide6.QtWidgets import QWidget

from cranioz.editors.builtin.tomography.editor import TomographyEditor
from cranioz.editors.core.editor.editor_context import EditorContext
from cranioz.editors.core.view.view_layout_spec import (
    SplitDirection,
    ViewLayoutSpec,
    ViewLayoutType,
)

# ----- Helpers ---------------------------------------------------------


def _make_editor() -> TomographyEditor:
    """Build a TomographyEditor with a minimal EditorContext.

    The conftest fixture ``_patch_viewport_3d_view`` (autouse) already
    disables VTK initialization, so the real ``Viewport3DView`` is
    replaced by a fake that behaves like a QWidget without OpenGL.
    """
    editor = TomographyEditor()
    context = EditorContext(
        editor_id=editor.editor_id,
        tool_registry=MagicMock(name="tool_registry"),
        theme_service=MagicMock(name="theme_service"),
        icon_provider=MagicMock(name="icon_provider"),
        translation_service=None,
    )
    editor.initialize(context)
    return editor


# ----- Default layout --------------------------------------------------


def test_default_view_layout_is_2x2() -> None:
    """The default View Layout Tree is the 2x2 grid."""
    editor = _make_editor()
    try:
        spec = editor.view_layout()
        assert spec.type is ViewLayoutType.SPLIT
        assert spec.direction is SplitDirection.VERTICAL
        assert len(spec.children) == 2
        top_row, bottom_row = spec.children
        assert top_row.direction is SplitDirection.HORIZONTAL
        assert bottom_row.direction is SplitDirection.HORIZONTAL
        leaf_ids = [leaf.view_id for row in spec.children for leaf in row.children]
        assert leaf_ids == ["view.axial", "view.coronal", "view.sagittal", "view.3d"]
    finally:
        editor.dispose()


# ----- set_view_layout -------------------------------------------------


def test_set_view_layout_replaces_layout() -> None:
    """set_view_layout() replaces the current layout spec."""
    editor = _make_editor()
    try:
        editor.set_single_view("view.axial")
        spec = editor.view_layout()
        assert spec.type is ViewLayoutType.LEAF
        assert spec.view_id == "view.axial"
    finally:
        editor.dispose()


def test_set_view_layout_clears_cached_content() -> None:
    """set_view_layout() clears _content so content_widget() re-renders."""
    editor = _make_editor()
    try:
        editor.content_widget()  # builds the 2x2 content
        assert editor._content is not None  # noqa: SLF001
        editor.set_single_view("view.axial")
        assert editor._content is None  # noqa: SLF001
    finally:
        editor.dispose()


def test_set_view_layout_invalid_view_id_raises() -> None:
    """set_view_layout() rejects a spec referencing an unknown view_id."""
    editor = _make_editor()
    try:
        bad_spec = ViewLayoutSpec.leaf("view.unknown")
        with pytest.raises(ValueError, match="Unknown view_id"):
            editor.set_view_layout(bad_spec)
        # The layout is unchanged after a failed call.
        assert editor.view_layout().type is ViewLayoutType.SPLIT
    finally:
        editor.dispose()


def test_set_view_layout_invalid_split_child_raises() -> None:
    """set_view_layout() rejects a split with an unknown leaf deep inside."""
    editor = _make_editor()
    try:
        bad_spec = ViewLayoutSpec.split(
            SplitDirection.HORIZONTAL,
            (
                ViewLayoutSpec.leaf("view.axial"),
                ViewLayoutSpec.leaf("view.unknown"),
            ),
        )
        with pytest.raises(ValueError, match="Unknown view_id"):
            editor.set_view_layout(bad_spec)
    finally:
        editor.dispose()


# ----- Convenience methods ---------------------------------------------


def test_set_single_view_is_leaf() -> None:
    editor = _make_editor()
    try:
        editor.set_single_view("view.3d")
        spec = editor.view_layout()
        assert spec.type is ViewLayoutType.LEAF
        assert spec.view_id == "view.3d"
    finally:
        editor.dispose()


def test_set_layout_two_vertical() -> None:
    editor = _make_editor()
    try:
        editor.set_layout_two_vertical()
        spec = editor.view_layout()
        assert spec.type is ViewLayoutType.SPLIT
        assert spec.direction is SplitDirection.VERTICAL
        assert [c.view_id for c in spec.children] == ["view.axial", "view.coronal"]
    finally:
        editor.dispose()


def test_set_layout_two_horizontal() -> None:
    editor = _make_editor()
    try:
        editor.set_layout_two_horizontal()
        spec = editor.view_layout()
        assert spec.type is ViewLayoutType.SPLIT
        assert spec.direction is SplitDirection.HORIZONTAL
        assert [c.view_id for c in spec.children] == ["view.axial", "view.coronal"]
    finally:
        editor.dispose()


def test_set_layout_2x2() -> None:
    editor = _make_editor()
    try:
        editor.set_single_view("view.axial")
        editor.set_layout_2x2()
        spec = editor.view_layout()
        assert spec.type is ViewLayoutType.SPLIT
        assert spec.direction is SplitDirection.VERTICAL
        leaf_ids = [leaf.view_id for row in spec.children for leaf in row.children]
        assert leaf_ids == ["view.axial", "view.coronal", "view.sagittal", "view.3d"]
    finally:
        editor.dispose()


def test_set_layout_1x3() -> None:
    editor = _make_editor()
    try:
        editor.set_layout_1x3()
        spec = editor.view_layout()
        assert spec.type is ViewLayoutType.SPLIT
        assert spec.direction is SplitDirection.HORIZONTAL
        assert [c.view_id for c in spec.children] == [
            "view.axial",
            "view.coronal",
            "view.sagittal",
        ]
    finally:
        editor.dispose()


def test_set_layout_3x1() -> None:
    editor = _make_editor()
    try:
        editor.set_layout_3x1()
        spec = editor.view_layout()
        assert spec.type is ViewLayoutType.SPLIT
        assert spec.direction is SplitDirection.VERTICAL
        assert [c.view_id for c in spec.children] == [
            "view.axial",
            "view.coronal",
            "view.sagittal",
        ]
    finally:
        editor.dispose()


def test_set_layout_3x3() -> None:
    editor = _make_editor()
    try:
        editor.set_layout_3x3()
        spec = editor.view_layout()
        assert spec.type is ViewLayoutType.SPLIT
        assert spec.direction is SplitDirection.VERTICAL
        assert len(spec.children) == 3
        for row in spec.children:
            assert row.direction is SplitDirection.HORIZONTAL
            assert [c.view_id for c in row.children] == [
                "view.axial",
                "view.coronal",
                "view.sagittal",
            ]
    finally:
        editor.dispose()


def test_set_layout_panoramic() -> None:
    editor = _make_editor()
    try:
        editor.set_layout_panoramic()
        spec = editor.view_layout()
        assert spec.type is ViewLayoutType.SPLIT
        assert spec.direction is SplitDirection.VERTICAL
        top, bottom = spec.children
        assert top.direction is SplitDirection.HORIZONTAL
        assert [c.view_id for c in top.children] == ["view.axial", "view.coronal"]
        assert bottom.direction is SplitDirection.HORIZONTAL
        assert [c.view_id for c in bottom.children] == ["view.sagittal", "view.3d"]
    finally:
        editor.dispose()


def test_set_layout_atm() -> None:
    editor = _make_editor()
    try:
        editor.set_layout_atm()
        spec = editor.view_layout()
        assert spec.type is ViewLayoutType.SPLIT
        assert spec.direction is SplitDirection.HORIZONTAL
        left, view_3d, sagittal = spec.children
        assert left.direction is SplitDirection.VERTICAL
        assert [c.view_id for c in left.children] == ["view.axial", "view.coronal"]
        assert view_3d.type is ViewLayoutType.LEAF
        assert view_3d.view_id == "view.3d"
        assert sagittal.type is ViewLayoutType.LEAF
        assert sagittal.view_id == "view.sagittal"
    finally:
        editor.dispose()


# ----- content_widget re-render after layout change -------------------


def _mounted_view_ids(content: QWidget, renderer) -> set[str]:
    """Return the view_ids whose cached container is mounted in ``content``."""
    return {
        view_id
        for view_id, container in renderer._view_containers.items()  # noqa: SLF001
        if container is content or content.isAncestorOf(container)
    }


def test_content_widget_re_renders_after_layout_change(qtbot) -> None:
    """content_widget() builds widgets for the new layout after a switch."""
    editor = _make_editor()
    try:
        # 2x2: four view containers mounted in the content widget.
        content_2x2 = editor.content_widget()
        qtbot.addWidget(content_2x2)
        renderer = editor._view_layout_renderer  # noqa: SLF001
        assert renderer is not None
        assert _mounted_view_ids(content_2x2, renderer) == {
            "view.axial",
            "view.coronal",
            "view.sagittal",
            "view.3d",
        }

        # Switch to single view: only the axial container is mounted.
        editor.set_single_view("view.axial")
        content_1x1 = editor.content_widget()
        qtbot.addWidget(content_1x1)
        renderer = editor._view_layout_renderer  # noqa: SLF001
        assert renderer is not None
        assert _mounted_view_ids(content_1x1, renderer) == {"view.axial"}

        # Switch back to 2x2: all four containers mounted again.
        editor.set_layout_2x2()
        content_2x2_again = editor.content_widget()
        qtbot.addWidget(content_2x2_again)
        renderer = editor._view_layout_renderer  # noqa: SLF001
        assert renderer is not None
        assert _mounted_view_ids(content_2x2_again, renderer) == {
            "view.axial",
            "view.coronal",
            "view.sagittal",
            "view.3d",
        }
    finally:
        editor.dispose()


def test_layout_change_preserves_view_containers(qtbot) -> None:
    """Replacing layouts must not destroy widgets owned by the Views."""
    editor = _make_editor()
    try:
        editor.set_layout_2x2()
        content = editor.content_widget()
        qtbot.addWidget(content)
        del content

        # Releasing the old top-level widget exercises Qt ownership
        # before the 3D View is used by another layout.
        gc.collect()
        editor.set_layout_3x3()
        content = editor.content_widget()
        qtbot.addWidget(content)
        del content

        editor.set_layout_panoramic()
        content = editor.content_widget()
        qtbot.addWidget(content)

        view_3d = next(view for view in editor.views() if view.view_id == "view.3d")
        assert isinstance(view_3d.content_widget(), QWidget)
    finally:
        editor.dispose()


def test_content_widget_returns_qwidget(qtbot) -> None:
    """content_widget() returns a QWidget instance for every layout."""
    editor = _make_editor()
    try:
        editor.set_single_view("view.axial")
        content = editor.content_widget()
        qtbot.addWidget(content)
        assert isinstance(content, QWidget)

        editor.set_layout_two_vertical()
        content = editor.content_widget()
        qtbot.addWidget(content)
        assert isinstance(content, QWidget)

        editor.set_layout_two_horizontal()
        content = editor.content_widget()
        qtbot.addWidget(content)
        assert isinstance(content, QWidget)

        editor.set_layout_2x2()
        content = editor.content_widget()
        qtbot.addWidget(content)
        assert isinstance(content, QWidget)

        editor.set_layout_1x3()
        content = editor.content_widget()
        qtbot.addWidget(content)
        assert isinstance(content, QWidget)

        editor.set_layout_3x1()
        content = editor.content_widget()
        qtbot.addWidget(content)
        assert isinstance(content, QWidget)

        editor.set_layout_3x3()
        content = editor.content_widget()
        qtbot.addWidget(content)
        assert isinstance(content, QWidget)

        editor.set_layout_panoramic()
        content = editor.content_widget()
        qtbot.addWidget(content)
        assert isinstance(content, QWidget)

        editor.set_layout_atm()
        content = editor.content_widget()
        qtbot.addWidget(content)
        assert isinstance(content, QWidget)
    finally:
        editor.dispose()
