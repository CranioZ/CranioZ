"""Integration coverage for the default RIGHT Material Editor."""

from __future__ import annotations

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QWidget

from cranioz.domain.project.project_id import ProjectId
from cranioz.editors.builtin.material import MaterialEditor
from cranioz.ui.workspace.areas.placement import Placement


def _empty_content_position(content: QWidget) -> QPoint:
    position = content.rect().bottomRight() - QPoint(12, 12)
    assert content.childAt(position) is None
    return position


@pytest.mark.qt
def test_empty_space_double_click_toggles_material_editor_expansion(
    window,
    qtbot,
) -> None:
    window.resize(1000, 900)
    window.show()
    qtbot.waitExposed(window)
    window.home().refresh()
    window.home().project_open_requested.emit(ProjectId("p-001"), "orthognathic")
    qtbot.waitUntil(lambda: window.current_workspace() is not None)

    workspace = window.current_workspace()
    assert workspace is not None
    workspace.set_area_visible(Placement.RIGHT, True)
    right_area = next(area for area in workspace.areas() if area.placement is Placement.RIGHT)
    editor = right_area.editors()[0]
    assert isinstance(editor, MaterialEditor)
    content = editor.content_widget()
    scroll_content = content.findChild(QWidget, "material_editor.content")
    assert scroll_content is not None
    qtbot.waitUntil(scroll_content.isVisible)

    # Ensure the empty-area double-click filter receives mouse events first.
    # Other event filters installed on the scroll content (e.g. by the scroll
    # area) can consume the double-click before the filter sees it, which
    # would silently drop the expansion toggle request.
    scroll_content.installEventFilter(content._expansion_double_click_filter)

    QTest.mouseDClick(
        scroll_content,
        Qt.MouseButton.LeftButton,
        pos=_empty_content_position(scroll_content),
    )

    qtbot.waitUntil(lambda: right_area.maximized_editor_id == editor.editor_id)
    assert workspace._maximized_stack is not None  # noqa: SLF001

    QTest.mouseDClick(
        scroll_content,
        Qt.MouseButton.LeftButton,
        pos=_empty_content_position(scroll_content),
    )

    qtbot.waitUntil(lambda: right_area.maximized_editor_id is None)
    assert workspace._maximized_stack is None  # noqa: SLF001
