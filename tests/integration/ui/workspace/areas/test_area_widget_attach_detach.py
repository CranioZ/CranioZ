"""Integration tests for AreaWidget attach/detach wiring."""

from __future__ import annotations

import pytest
from PySide6.QtWidgets import QPushButton
from tests.conftest import make_icon_provider, make_theme_service
from tests.fixtures.editors.test_editor import DummyEditor

from cranioz.ui.icons.provider import IconProvider
from cranioz.ui.theme.service import ThemeService
from cranioz.ui.theme.tokens import ThemeMode
from cranioz.ui.tools.builtin.log_tool import LogTool
from cranioz.ui.tools.builtin.toggle_tool import ToggleTool
from cranioz.ui.tools.registry.tool_registry import ToolRegistry
from cranioz.ui.workspace.areas.area import Area
from cranioz.ui.workspace.areas.area_widget import AreaWidget
from cranioz.ui.workspace.areas.editor_stack import EditorStack
from cranioz.ui.workspace.areas.placement import Placement


@pytest.fixture
def tool_registry() -> ToolRegistry:
    registry = ToolRegistry()
    registry.register("tool.log", LogTool)
    registry.register("tool.toggle", ToggleTool)
    return registry


@pytest.fixture
def theme_service() -> ThemeService:
    return make_theme_service(ThemeMode.DARK)


@pytest.fixture
def icon_provider(theme_service: ThemeService) -> IconProvider:
    return make_icon_provider(theme_service)


def _area(area_id: str = "area.central") -> Area:
    return Area(area_id=area_id, title=area_id, placement=Placement.CENTRAL)


@pytest.mark.qt
def test_area_widget_emits_add_requested(
    qtbot, tool_registry, theme_service, icon_provider
) -> None:
    area = _area()
    area.add_editor(DummyEditor(editor_id="editor.a"))
    widget = AreaWidget(
        area,
        tool_registry,
        theme_service,
        icon_provider=icon_provider,
        attach_handler=lambda _area_id: None,
    )
    qtbot.addWidget(widget)
    widget.show()

    plus = widget.findChild(QPushButton, "editor_stack.add")
    assert plus is not None

    with qtbot.waitSignal(widget.editor_add_requested, timeout=500) as blocker:
        plus.click()

    assert blocker.args == [area.area_id]


@pytest.mark.qt
def test_area_widget_close_button_calls_detach_handler(
    qtbot, tool_registry, theme_service, icon_provider
) -> None:
    area = _area()
    editor = DummyEditor(editor_id="editor.a")
    area.add_editor(editor)
    captured: list[tuple[str, str]] = []

    widget = AreaWidget(
        area,
        tool_registry,
        theme_service,
        icon_provider=icon_provider,
        detach_handler=lambda area_id, editor_id: captured.append((area_id, editor_id)),
    )
    qtbot.addWidget(widget)
    widget.show()

    close_button = widget.findChild(QPushButton, f"editor_stack.tab.{editor.editor_id}.close")
    assert close_button is not None
    close_button.click()

    assert captured == [(area.area_id, editor.editor_id)]


@pytest.mark.qt
def test_empty_area_widget_keeps_tab_bar_without_an_editor(
    qtbot, tool_registry, theme_service, icon_provider
) -> None:
    area = _area()
    widget = AreaWidget(area, tool_registry, theme_service, icon_provider=icon_provider)
    qtbot.addWidget(widget)

    assert widget.findChild(EditorStack) is not None
    assert widget.findChild(QPushButton, "editor_stack.add") is not None
    assert widget.findChild(QPushButton, "editor_stack.split.horizontal") is not None
    assert widget.findChild(QPushButton, "editor_stack.split.vertical") is not None


@pytest.mark.qt
def test_empty_area_widget_can_request_an_editor(
    qtbot, tool_registry, theme_service, icon_provider
) -> None:
    area = _area()
    widget = AreaWidget(
        area,
        tool_registry,
        theme_service,
        icon_provider=icon_provider,
        attach_handler=lambda _area_id: None,
    )
    qtbot.addWidget(widget)
    widget.show()

    plus = widget.findChild(QPushButton, "editor_stack.add")
    assert plus is not None
    assert plus.isEnabled()

    with qtbot.waitSignal(widget.editor_add_requested, timeout=500) as blocker:
        plus.click()
    assert blocker.args == [area.area_id]


@pytest.mark.qt
def test_area_widget_plus_is_a_tab_bar_button(
    qtbot, tool_registry, theme_service, icon_provider
) -> None:
    """The add action belongs to the Tab Bar and is a QPushButton."""
    area = _area()
    area.add_editor(DummyEditor(editor_id="editor.a"))
    widget = AreaWidget(
        area,
        tool_registry,
        theme_service,
        icon_provider=icon_provider,
        attach_handler=lambda _area_id: None,
    )
    qtbot.addWidget(widget)

    plus = widget.findChild(QPushButton, "editor_stack.add")
    assert plus is not None
    assert isinstance(plus, QPushButton)
    assert plus.isEnabled()
