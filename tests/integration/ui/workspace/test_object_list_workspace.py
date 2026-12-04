"""Integration coverage for the default LEFT object-list editor."""

from __future__ import annotations

import pytest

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
