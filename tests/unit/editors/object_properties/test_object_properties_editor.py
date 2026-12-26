"""Unit tests for ObjectPropertiesEditor, PropertyComposer, and ObjectPropertiesWidget."""

from __future__ import annotations

from typing import Any

import numpy as np
import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QCheckBox, QLabel, QScrollArea

from cranioz.application.scene.commands.scene_commands import (
    RenameObjectCommand,
    SetObjectColorCommand,
    SetObjectLockCommand,
    SetObjectOpacityCommand,
    SetObjectTagsCommand,
    SetObjectVisibilityCommand,
)
from cranioz.application.selection.service import WorkspaceSelectionService
from cranioz.domain.geometry.coordinate_frame import CoordinateFrame
from cranioz.domain.geometry.mesh import Mesh
from cranioz.domain.scene.domain_object_store import DomainObjectStore
from cranioz.domain.scene.object_classification import ObjectClassification
from cranioz.editors.builtin.object_properties import (
    MIXED_VALUE,
    ObjectPropertiesEditor,
    ObjectPropertiesWidget,
    PropertyComposer,
)
from cranioz.editors.core.editor.editor_context import EditorContext


@pytest.fixture(scope="module")
def qapp() -> QApplication:
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    assert isinstance(app, QApplication)
    return app


def _make_mesh() -> Mesh:
    vertices = np.array(
        [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
        dtype=np.float32,
    )
    faces = np.array([[0, 1, 2]], dtype=np.uint32)
    return Mesh(vertices=vertices, faces=faces, coordinate_frame=CoordinateFrame.identity())


def _make_store() -> DomainObjectStore:
    store = DomainObjectStore()
    store.add(
        "mesh-1",
        _make_mesh(),
        display_name="Maxilla",
        classification=ObjectClassification(category="scans", subcategory="mesh"),
        visible=True,
        opacity=0.9,
        color="#aabbcc",
        manipulation_locked=False,
        tags=("upper", "scan"),
    )
    store.add(
        "mesh-2",
        _make_mesh(),
        display_name="Mandible",
        classification=ObjectClassification(category="scans", subcategory="mesh"),
        visible=False,
        opacity=0.9,
        color="#112233",
        manipulation_locked=True,
        tags=("lower",),
    )
    return store


def test_composer_empty_selection() -> None:
    composer = PropertyComposer(_make_store())
    assert composer.compose(()) == ()


def test_composer_single_mesh_populates_groups_and_classification() -> None:
    composer = PropertyComposer(_make_store())
    groups = {g.id: g for g in composer.compose(("mesh-1",))}

    assert "information" in groups
    assert "visibility" in groups
    assert "appearance" in groups
    assert "material" in groups
    assert groups["material"].available is False

    info = groups["information"]
    assert info.value_for("classification") is not None
    assert info.value_for("classification").value == "scans / mesh"
    assert info.value_for("data_type").value == "Mesh"
    assert info.value_for("mesh_vertices").value == 3
    assert info.value_for("mesh_faces").value == 1


def test_composer_multi_selection_reports_mixed_values() -> None:
    composer = PropertyComposer(_make_store())
    groups = {g.id: g for g in composer.compose(("mesh-1", "mesh-2"))}

    vis = groups["visibility"]
    assert vis.value_for("visible").value is MIXED_VALUE
    assert vis.value_for("opacity").value == 0.9
    assert vis.value_for("manipulation_locked").value is MIXED_VALUE

    info = groups["information"]
    assert info.value_for("display_name").availability == "read_only"
    assert info.value_for("classification").value == "scans / mesh"


def test_editor_reacts_to_selection_and_dispatches_commands(qapp: QApplication) -> None:
    store = _make_store()
    selection = WorkspaceSelectionService()
    dispatched: list[Any] = []

    class _RecordingDispatcher:
        def dispatch(self, command: Any) -> None:
            dispatched.append(command)

    editor = ObjectPropertiesEditor()
    editor.initialize(
        EditorContext(
            editor_id="editor.object_properties",
            domain_object_store=store,
            selection_service=selection,
            command_dispatcher=_RecordingDispatcher(),
        )
    )
    widget = editor.content_widget()
    assert isinstance(widget, ObjectPropertiesWidget)

    empty_label = widget.findChild(QLabel, "object_properties.empty")
    assert empty_label is not None
    # No object selected: content is rendered but inactive, not an empty panel.
    assert empty_label.isHidden()
    scroll = widget.findChild(QScrollArea, "object_properties.scroll")
    assert scroll is not None
    assert not scroll.isEnabled()

    selection.set_selected_object_id("mesh-1")
    assert len(editor.get_groups()) == 4

    assert editor.update_property("display_name", "Maxilla Edit") is True
    assert editor.update_property("visible", False) is True
    assert editor.update_property("manipulation_locked", True) is True
    assert editor.update_property("opacity", 0.5) is True
    assert editor.update_property("color", "#ffffff") is True
    assert editor.update_property("tags", ("a", "b")) is True

    assert [type(c) for c in dispatched] == [
        RenameObjectCommand,
        SetObjectVisibilityCommand,
        SetObjectLockCommand,
        SetObjectOpacityCommand,
        SetObjectColorCommand,
        SetObjectTagsCommand,
    ]
    editor.dispose()


def test_widget_renders_mixed_checkbox_tristate(qapp: QApplication) -> None:
    composer = PropertyComposer(_make_store())
    groups = composer.compose(("mesh-1", "mesh-2"))

    widget = ObjectPropertiesWidget()
    widget.set_groups(groups)

    checkbox = widget.findChild(QCheckBox, "object_properties.field.visible")
    assert checkbox is not None
    assert checkbox.isTristate()
    assert checkbox.checkState() == Qt.CheckState.PartiallyChecked
