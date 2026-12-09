"""Integration coverage for the default LEFT object-list editor."""

from __future__ import annotations

import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QLabel

from cranioz.domain.project.project_id import ProjectId
from cranioz.editors.builtin.object_list import ObjectListEditor
from cranioz.ui.workspace.areas.placement import Placement


@pytest.mark.qt
def test_default_workspace_hosts_object_list_in_left_area(window, qtbot) -> None:
    window.home().refresh()
    window.home().project_open_requested.emit(ProjectId("p-001"), "orthognathic")
    qtbot.waitUntil(lambda: window.current_workspace() is not None)

    workspace = window.current_workspace()
    assert workspace is not None
    left_area = next(area for area in workspace.areas() if area.placement is Placement.LEFT)

    editors = left_area.editors()
    assert len(editors) == 1
    assert isinstance(editors[0], ObjectListEditor)
    assert editors[0].editor_id == "editor.object_list"


@pytest.mark.qt
def test_empty_area_double_click_toggles_object_list_full_workspace(window, qtbot) -> None:
    window.resize(1000, 650)
    window.show()
    qtbot.waitExposed(window)
    window.home().refresh()
    window.home().project_open_requested.emit(ProjectId("p-001"), "orthognathic")
    qtbot.waitUntil(lambda: window.current_workspace() is not None)

    workspace = window.current_workspace()
    assert workspace is not None
    workspace.set_area_visible(Placement.LEFT, True)
    left_area = next(area for area in workspace.areas() if area.placement is Placement.LEFT)
    editor = left_area.editors()[0]
    assert isinstance(editor, ObjectListEditor)
    content = editor.content_widget()
    empty_state = content.findChild(QLabel, "object_list.empty")
    assert empty_state is not None
    qtbot.waitUntil(empty_state.isVisible)

    QTest.mouseDClick(
        empty_state,
        Qt.MouseButton.LeftButton,
        pos=empty_state.rect().center(),
    )
    qtbot.waitUntil(lambda: left_area.maximized_editor_id == editor.editor_id)
    assert workspace._maximized_stack is not None  # noqa: SLF001

    qtbot.waitUntil(empty_state.isVisible)
    QTest.mouseDClick(
        empty_state,
        Qt.MouseButton.LeftButton,
        pos=empty_state.rect().center(),
    )
    qtbot.waitUntil(lambda: left_area.maximized_editor_id is None)
    assert workspace._maximized_stack is None  # noqa: SLF001
