"""Unit tests for ObjectPropertiesEditor, PropertyComposer, and ObjectPropertiesWidget."""

from __future__ import annotations

from typing import Any

import numpy as np
import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSlider,
)

from cranioz.application.material.commands import (
    AssignMaterialCommand,
    RemoveMaterialAssignmentCommand,
)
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
from cranioz.domain.material.assignment import MaterialAssignment
from cranioz.domain.scene.domain_object_store import DomainObjectStore
from cranioz.domain.scene.object_classification import ObjectClassification
from cranioz.editors.builtin.object_properties import (
    MIXED_VALUE,
    ObjectPropertiesEditor,
    ObjectPropertiesWidget,
    PropertyComposer,
    PropertyGroup,
)
from cranioz.editors.core.editor.editor_context import EditorContext
from cranioz.ui.widgets.sections import DragList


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
    # No object selected: content is rendered and active, not an empty panel.
    assert empty_label.isHidden()
    scroll = widget.findChild(QScrollArea, "object_properties.scroll")
    assert scroll is not None
    assert scroll.isEnabled()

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


def test_editor_remains_active_after_deselection(qapp: QApplication) -> None:
    store = _make_store()
    selection = WorkspaceSelectionService()

    class _NoOpDispatcher:
        def dispatch(self, command: Any) -> None:
            return None

    editor = ObjectPropertiesEditor()
    editor.initialize(
        EditorContext(
            editor_id="editor.object_properties",
            domain_object_store=store,
            selection_service=selection,
            command_dispatcher=_NoOpDispatcher(),
        )
    )
    widget = editor.content_widget()
    selection.set_selected_object_id("mesh-1")
    scroll = widget.findChild(QScrollArea, "object_properties.scroll")
    assert scroll is not None
    assert scroll.isEnabled()

    selection.clear_selection()
    qapp.processEvents()
    # Editor stays active (not disabled) even without a selection.
    assert scroll.isEnabled()
    # Content is re-rendered as read-only defaults (no editable checkbox).
    assert widget.findChild(QCheckBox, "object_properties.field.visible") is None
    editor.dispose()


class _FakeMaterialDefinition:
    def __init__(self, id: str, name: str) -> None:
        self.id = id
        self.name = name


class _FakeMaterialService:
    def __init__(self, assignment: MaterialAssignment | None) -> None:
        self.assignment = assignment

    def get_assignment(self, object_id: str) -> MaterialAssignment | None:
        return self.assignment

    def list_definitions(self) -> tuple[_FakeMaterialDefinition, ...]:
        return (_FakeMaterialDefinition("mat.1", "Bone Ivory"),)

    def list_built_in_definitions(self) -> tuple[_FakeMaterialDefinition, ...]:
        return (_FakeMaterialDefinition("mat.builtin", "Tooth Enamel"),)

    def get_definition(self, material_id: str) -> _FakeMaterialDefinition | None:
        for definition in self.list_definitions() + self.list_built_in_definitions():
            if definition.id == material_id:
                return definition
        return None


def test_material_controls_use_ids_labels_and_dispatch_removal(
    qapp: QApplication,
) -> None:
    store = _make_store()
    store.set_material_assignment("mesh-1", "mat.1", 1)
    selection = WorkspaceSelectionService()
    selection.set_selected_object_id("mesh-1")
    dispatched: list[Any] = []

    class _RecordingDispatcher:
        def dispatch(self, command: Any) -> None:
            dispatched.append(command)

    service = _FakeMaterialService(
        MaterialAssignment(object_id="mesh-1", material_id="mat.1", material_version=1)
    )
    editor = ObjectPropertiesEditor(
        domain_object_store=store,
        selection_service=selection,
        command_dispatcher=_RecordingDispatcher(),
        material_service=service,  # type: ignore[arg-type]
    )
    editor.initialize(
        EditorContext(
            editor_id="editor.object_properties",
            domain_object_store=store,
            selection_service=selection,
            command_dispatcher=_RecordingDispatcher(),
        )
    )
    widget = editor.content_widget()
    combo = widget.findChild(QComboBox, "object_properties.combo.change_material")
    assert combo is not None
    assert [combo.itemText(i) for i in range(combo.count())] == [
        "—",
        "Bone Ivory",
        "Tooth Enamel",
    ]
    assert [combo.itemData(i) for i in range(combo.count())] == [
        None,
        "mat.1",
        "mat.builtin",
    ]
    assert combo.currentIndex() == 1

    requested: list[str] = []
    editor.edit_material_requested.connect(requested.append)
    edit_button = widget.findChild(QPushButton, "object_properties.material.edit")
    remove_button = widget.findChild(QPushButton, "object_properties.material.remove")
    assert edit_button is not None and edit_button.isEnabled()
    assert remove_button is not None and remove_button.isEnabled()
    edit_button.click()
    assert requested == ["mat.1"]

    combo.setCurrentIndex(0)
    assert len(dispatched) == 1
    assert isinstance(dispatched[0], RemoveMaterialAssignmentCommand)
    assert dispatched[0].object_id == "mesh-1"

    widget = editor.content_widget()
    combo = widget.findChild(QComboBox, "object_properties.combo.change_material")
    assert combo is not None
    combo.setCurrentIndex(2)
    assert len(dispatched) == 2
    assert isinstance(dispatched[1], AssignMaterialCommand)
    assert dispatched[1].material_id == "mat.builtin"
    editor.dispose()


def test_material_buttons_disabled_without_assignment(qapp: QApplication) -> None:
    store = _make_store()
    service = _FakeMaterialService(None)
    composer = PropertyComposer(store, material_service=service)  # type: ignore[arg-type]
    groups = composer.compose(("mesh-1",))

    widget = ObjectPropertiesWidget()
    widget.set_object_id("mesh-1")
    widget.set_groups(groups)

    edit_button = widget.findChild(QPushButton, "object_properties.material.edit")
    remove_button = widget.findChild(QPushButton, "object_properties.material.remove")
    assert edit_button is not None and not edit_button.isEnabled()
    assert remove_button is not None and not remove_button.isEnabled()


def test_widget_opacity_slider_commits_click_and_keyboard(qapp: QApplication) -> None:
    store = _make_store()
    groups = PropertyComposer(store).compose(("mesh-1",))

    widget = ObjectPropertiesWidget()
    widget.set_object_id("mesh-1")
    widget.set_groups(groups)
    widget.resize(500, 700)
    widget.show()
    qapp.processEvents()

    received: list[tuple[str, object]] = []
    widget.property_change_requested.connect(
        lambda definition_id, value: received.append((definition_id, value))
    )

    slider = widget.findChild(QSlider, "object_properties.slider.opacity")
    assert slider is not None
    QTest.mouseClick(
        slider,
        Qt.MouseButton.LeftButton,
        pos=QPoint(slider.width() // 4, slider.height() // 2),
    )
    qapp.processEvents()
    assert received
    assert received[0][0] == "opacity"

    received.clear()
    slider.setFocus()
    QTest.keyClick(slider, Qt.Key.Key_Left)
    qapp.processEvents()
    assert received
    assert received[0][0] == "opacity"
    widget.close()


def _make_selected_editor(
    *,
    selection_id: str = "mesh-1",
    material_service: Any | None = None,
) -> tuple[ObjectPropertiesEditor, ObjectPropertiesWidget, WorkspaceSelectionService, list[Any]]:
    store = _make_store()
    selection = WorkspaceSelectionService()
    selection.set_selected_object_id(selection_id)
    dispatched: list[Any] = []

    class _RecordingDispatcher:
        def dispatch(self, command: Any) -> None:
            dispatched.append(command)
            if isinstance(command, SetObjectVisibilityCommand):
                store.update_record(command.object_id, visible=command.new_visible)

    editor = ObjectPropertiesEditor(material_service=material_service)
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
    return editor, widget, selection, dispatched


def test_collapse_state_and_order_survive_property_update(qapp: QApplication) -> None:
    editor, widget, _selection, dispatched = _make_selected_editor()
    section_list = widget.findChild(DragList, "object_properties.sections")
    assert section_list is not None
    information = section_list.section("information")
    information.set_expanded(False)
    section_list.move_section("appearance", 0)
    expected_order = ["appearance", "information", "visibility", "material"]

    assert editor.update_property("visible", False) is True
    assert len(dispatched) == 1
    assert section_list.keys() == expected_order
    assert section_list.section("information") is information
    assert information.expanded is False
    checkbox = widget.findChild(QCheckBox, "object_properties.field.visible")
    assert checkbox is not None
    assert checkbox.isChecked() is False
    editor.dispose()


def test_section_state_survives_selection_change(qapp: QApplication) -> None:
    editor, widget, selection, _dispatched = _make_selected_editor()
    section_list = widget.findChild(DragList, "object_properties.sections")
    assert section_list is not None
    appearance = section_list.section("appearance")
    appearance.set_expanded(False)
    section_list.move_section("material", 0)
    expected_order = ["material", "information", "visibility", "appearance"]

    selection.set_selected_object_id("mesh-2")
    qapp.processEvents()

    assert section_list.keys() == expected_order
    assert section_list.section("appearance") is appearance
    assert appearance.expanded is False
    name_field = widget.findChild(QLineEdit, "object_properties.field.display_name")
    assert name_field is not None
    assert name_field.text() == "Mandible"
    editor.dispose()


def test_set_groups_removes_absent_sections_and_adds_new_ones(qapp: QApplication) -> None:
    groups = PropertyComposer(_make_store()).compose(("mesh-1",))
    widget = ObjectPropertiesWidget()
    widget.set_object_id("mesh-1")
    widget.set_groups(groups)
    section_list = widget.findChild(DragList, "object_properties.sections")
    assert section_list is not None
    visibility = section_list.section("visibility")
    information = section_list.section("information")
    custom = PropertyGroup(id="custom", label="Custom")

    widget.set_groups((*groups[1:], custom))

    assert section_list.keys() == ["visibility", "appearance", "material", "custom"]
    assert section_list.section("visibility") is visibility
    assert information.parentWidget() is None
    widget.deleteLater()


def test_material_assignment_survives_unrelated_property_update(qapp: QApplication) -> None:
    store = _make_store()
    store.set_material_assignment("mesh-1", "mat.1", 1)
    selection = WorkspaceSelectionService()
    selection.set_selected_object_id("mesh-1")
    dispatched: list[Any] = []

    class _RecordingDispatcher:
        def dispatch(self, command: Any) -> None:
            dispatched.append(command)

    service = _FakeMaterialService(
        MaterialAssignment(object_id="mesh-1", material_id="mat.1", material_version=1)
    )
    editor = ObjectPropertiesEditor(material_service=service)  # type: ignore[arg-type]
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
    requested: list[str] = []
    editor.edit_material_requested.connect(requested.append)

    assert editor.update_property("visible", False) is True
    edit_button = widget.findChild(QPushButton, "object_properties.material.edit")
    assert edit_button is not None
    assert edit_button.isEnabled()
    edit_button.click()
    assert requested == ["mat.1"]
    editor.dispose()
