"""Integration coverage for Object List context actions that open editors."""

from __future__ import annotations

from dataclasses import dataclass

import pytest

from cranioz.domain.material.assignment import MaterialAssignment
from cranioz.domain.project.project_id import ProjectId
from cranioz.editors.builtin.material import MaterialEditor
from cranioz.editors.builtin.object_list import ObjectListEditor
from cranioz.editors.builtin.object_list.context_menu import CONTEXT_ACTIONS_BY_ID
from cranioz.editors.builtin.object_properties import ObjectPropertiesEditor
from cranioz.editors.core.editor.editor_metadata import (
    MATERIAL_EDITOR_ID,
    OBJECT_PROPERTIES_EDITOR_ID,
)
from cranioz.ui.workspace.areas.placement import Placement


@dataclass(frozen=True)
class _NamedObject:
    name: str


def _open_workspace_with_object(window, qtbot):
    window.home().refresh()
    window.home().project_open_requested.emit(ProjectId("p-001"), "orthognathic")
    qtbot.waitUntil(lambda: window.current_workspace() is not None)
    workspace = window.current_workspace()
    assert workspace is not None
    workspace.set_area_visible(Placement.LEFT, True)
    store = workspace._domain_object_store  # noqa: SLF001
    scene = window._scene_provider.get_scene()  # noqa: SLF001
    assert store is not None
    store.add("obj.1", _NamedObject("Object 1"), display_name="Object 1")
    scene.add_object("obj.1")
    left_area = next(area for area in workspace.areas() if area.placement is Placement.LEFT)
    editor = left_area.editors()[0]
    assert isinstance(editor, ObjectListEditor)
    content = editor.content_widget()
    content.refresh()
    tree = content.tree_widget()
    item = tree.topLevelItem(0).child(0)
    tree.setCurrentItem(item)
    item.setSelected(True)
    return workspace, content


@pytest.mark.qt
def test_properties_action_loads_and_focuses_object_properties_editor(window, qtbot) -> None:
    workspace, content = _open_workspace_with_object(window, qtbot)
    right_area = next(area for area in workspace.areas() if area.placement is Placement.RIGHT)
    assert not right_area.contains(OBJECT_PROPERTIES_EDITOR_ID)

    content.invoke_context_action(CONTEXT_ACTIONS_BY_ID["object_list.object.properties"])

    assert right_area.contains(OBJECT_PROPERTIES_EDITOR_ID)
    assert right_area.visible
    assert right_area.active_editor_id == OBJECT_PROPERTIES_EDITOR_ID
    editor = right_area.get_editor(OBJECT_PROPERTIES_EDITOR_ID)
    assert isinstance(editor, ObjectPropertiesEditor)
    assert workspace.selection_service().selected_object_id == "obj.1"
    assert editor.get_groups()


@pytest.mark.qt
def test_material_action_loads_material_editor_and_selects_assignment(
    window,
    qtbot,
    monkeypatch,
) -> None:
    workspace, content = _open_workspace_with_object(window, qtbot)
    right_area = next(area for area in workspace.areas() if area.placement is Placement.RIGHT)
    removed = right_area.remove_editor(MATERIAL_EDITOR_ID)
    if removed is not None:
        removed.dispose()

    class _MaterialServiceStub:
        def get_assignment(self, object_id: str) -> MaterialAssignment:
            return MaterialAssignment(
                object_id=object_id,
                material_id="material.assigned",
                material_version=1,
            )

    monkeypatch.setattr(workspace, "_material_service", _MaterialServiceStub())
    selected: list[str] = []

    def _record_selection(self: MaterialEditor, material_id: str) -> bool:
        selected.append(material_id)
        return True

    monkeypatch.setattr(MaterialEditor, "select_material", _record_selection)

    content.invoke_context_action(CONTEXT_ACTIONS_BY_ID["object_list.object.material"])

    assert right_area.contains(MATERIAL_EDITOR_ID)
    assert right_area.visible
    assert right_area.active_editor_id == MATERIAL_EDITOR_ID
    assert isinstance(right_area.get_editor(MATERIAL_EDITOR_ID), MaterialEditor)
    assert selected == ["material.assigned"]
