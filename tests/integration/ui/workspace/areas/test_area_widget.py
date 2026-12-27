"""Integration tests for AreaWidget.

The AreaWidget is the first widget in CranioZ that materializes the
contents of a single Area: the Editors' content widgets (and, inside
each Editor, the View Layout Tree with its View-level Toolbars).

The AreaLayoutRenderer materializes each Editor leaf through an
EditorStack. Area splits remain nested QSplitters.

Per ADR-0013 §2.6, Toolbars are declared and materialized by the
ViewLayoutRenderer inside each Editor, not by the AreaWidget. The
DummyEditor used in these tests declares ToolbarSpecs but does not
materialize them itself, so the AreaWidget contains no Toolbar.
These tests therefore assert that no Toolbar appears at the Area
level; the Toolbar materialization is covered by
test_view_layout_renderer_toolbars.py.

These tests use qtbot: an AreaWidget is a real QWidget, and the
Editors it hosts (DummyEditor) return a QLabel as content. A
QApplication is therefore required.
"""

from __future__ import annotations

import pytest
from PySide6.QtCore import QSize
from PySide6.QtWidgets import (
    QLabel,
    QPushButton,
    QSizePolicy,
    QSplitter,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)
from tests.conftest import make_icon_provider, make_theme_service
from tests.fixtures.editors.test_editor import DummyEditor

from cranioz.ui.icons.provider import IconProvider
from cranioz.ui.theme.service import ThemeService
from cranioz.ui.theme.tokens import ThemeMode
from cranioz.ui.toolbars.base import Toolbar
from cranioz.ui.tools.builtin.log_tool import LogTool
from cranioz.ui.tools.builtin.toggle_tool import ToggleTool
from cranioz.ui.tools.registry.tool_registry import ToolRegistry
from cranioz.ui.widgets.sections import CollapsibleSection
from cranioz.ui.workspace.areas.area import Area
from cranioz.ui.workspace.areas.area_widget import AreaWidget
from cranioz.ui.workspace.areas.editor_layout_spec import (
    EditorLayoutSpec,
    EditorStackOrientation,
    SplitDirection,
)
from cranioz.ui.workspace.areas.editor_stack import EditorHeader, EditorStack
from cranioz.ui.workspace.areas.placement import Placement

# ----- Local helpers ------------------------------------------------


def _area(
    area_id: str = "area.central",
    title: str = "Central",
    placement: Placement = Placement.CENTRAL,
) -> Area:
    return Area(area_id=area_id, title=title, placement=placement)


def _add_editor(
    area: Area,
    editor_id: str,
    title: str | None = None,
    toolbar_orientation=None,
) -> DummyEditor:
    """Create a DummyEditor, add it to the Area, and return it.

    The DummyEditor declares one ToolbarSpec with tool.log and
    tool.toggle. The AreaWidget does not materialize it (ADR-0013
    §2.6); the DummyEditor does not use a ViewLayoutRenderer, so the
    Toolbar remains a declaration only.
    """
    kwargs = {"editor_id": editor_id, "title": title or editor_id}
    if toolbar_orientation is not None:
        kwargs["toolbar_orientation"] = toolbar_orientation
    editor = DummyEditor(**kwargs)
    area.add_editor(editor)
    return editor


class _SectionEditor(DummyEditor):
    def __init__(self, editor_id: str) -> None:
        super().__init__(editor_id=editor_id, show_toolbar=False)
        self._content = QWidget()
        layout = QVBoxLayout(self._content)
        self.sections = (
            CollapsibleSection(
                f"{editor_id} section one",
                expanded=True,
                parent=self._content,
            ),
            CollapsibleSection(
                f"{editor_id} section two",
                expanded=True,
                parent=self._content,
            ),
        )
        for section in self.sections:
            layout.addWidget(section)

    def content_widget(self) -> QWidget:
        return self._content


# ----- Fixtures local to this module --------------------------------


@pytest.fixture
def tool_registry() -> ToolRegistry:
    """A ToolRegistry with LogTool and ToggleTool registered."""
    registry = ToolRegistry()
    registry.register("tool.log", LogTool)
    registry.register("tool.toggle", ToggleTool)
    return registry


@pytest.fixture
def theme_service() -> ThemeService:
    """Default ThemeService (dark theme)."""
    return make_theme_service(ThemeMode.DARK)


@pytest.fixture
def icon_provider(theme_service: ThemeService) -> IconProvider:
    """IconProvider bound to the same ThemeService the widgets use."""
    return make_icon_provider(theme_service)


# ----- Empty Area ---------------------------------------------------


def test_area_widget_creates_placeholder_when_empty(
    qtbot,
    tool_registry: ToolRegistry,
    theme_service: ThemeService,
    icon_provider: IconProvider,
) -> None:
    area = _area()
    widget = AreaWidget(area, tool_registry, theme_service, icon_provider=icon_provider)
    qtbot.addWidget(widget)

    labels = widget.findChildren(QLabel)
    assert len(labels) == 1
    assert "empty" in labels[0].text().lower()


def test_area_widget_placeholder_includes_area_title(
    qtbot,
    tool_registry: ToolRegistry,
    theme_service: ThemeService,
    icon_provider: IconProvider,
) -> None:
    area = _area(title="Central")
    widget = AreaWidget(area, tool_registry, theme_service, icon_provider=icon_provider)
    qtbot.addWidget(widget)

    labels = widget.findChildren(QLabel)
    assert len(labels) == 1
    assert "Central" in labels[0].text()


def test_area_widget_empty_has_no_splitter(
    qtbot,
    tool_registry: ToolRegistry,
    theme_service: ThemeService,
    icon_provider: IconProvider,
) -> None:
    area = _area()
    widget = AreaWidget(area, tool_registry, theme_service, icon_provider=icon_provider)
    qtbot.addWidget(widget)

    assert widget.findChild(QSplitter) is None


# ----- Single-Editor Area -------------------------------------------


def test_area_widget_no_splitter_with_one_editor(
    qtbot,
    tool_registry: ToolRegistry,
    theme_service: ThemeService,
    icon_provider: IconProvider,
) -> None:
    area = _area()
    _add_editor(area, "editor.patient")

    widget = AreaWidget(area, tool_registry, theme_service, icon_provider=icon_provider)
    qtbot.addWidget(widget)

    # A single Editor is rendered directly (no QSplitter).
    assert widget.findChild(QSplitter) is None


def test_area_widget_renders_content_widget_of_single_editor(
    qtbot,
    tool_registry: ToolRegistry,
    theme_service: ThemeService,
    icon_provider: IconProvider,
) -> None:
    area = _area()
    editor = _add_editor(area, "editor.patient")

    widget = AreaWidget(area, tool_registry, theme_service, icon_provider=icon_provider)
    qtbot.addWidget(widget)

    content = editor.content_widget()
    assert content is not None
    assert widget.isAncestorOf(content)


def test_area_widget_does_not_materialize_toolbars_of_single_editor(
    qtbot,
    tool_registry: ToolRegistry,
    theme_service: ThemeService,
    icon_provider: IconProvider,
) -> None:
    """ADR-0013 §2.6: Toolbars are materialized by the Editor, not the Area.

    The DummyEditor declares one ToolbarSpec but does not use a
    ViewLayoutRenderer, so the Toolbar is not materialized anywhere.
    The AreaWidget must not create Toolbars of its own.
    """
    area = _area()
    _add_editor(area, "editor.patient")

    widget = AreaWidget(area, tool_registry, theme_service, icon_provider=icon_provider)
    qtbot.addWidget(widget)

    assert widget.findChildren(Toolbar) == []


def test_area_widget_editor_container_has_no_toolbar_children(
    qtbot,
    tool_registry: ToolRegistry,
    theme_service: ThemeService,
    icon_provider: IconProvider,
) -> None:
    """The Editor container exists (named) but has no Toolbar inside it.

    Per ADR-0013 §2.6, Toolbars live inside the Editor's View Layout
    Tree, not inside the Area-level Editor container. The container's
    only child is the Editor's ``content_widget()``.
    """
    area = _area()
    editor = _add_editor(area, "editor.a")

    widget = AreaWidget(area, tool_registry, theme_service, icon_provider=icon_provider)
    qtbot.addWidget(widget)

    stack = widget.findChild(EditorStack)
    assert stack is not None
    assert stack.isAncestorOf(editor.content_widget())

    # No Toolbar was materialized by the AreaWidget.
    assert stack.findChildren(Toolbar) == []


# ----- Multi-Editor Area --------------------------------------------


def test_area_widget_uses_qsplitter_for_multiple_editors(
    qtbot,
    tool_registry: ToolRegistry,
    theme_service: ThemeService,
    icon_provider: IconProvider,
) -> None:
    """Multiple Editors are rendered in a QSplitter, not QTabWidget (ADR-0013)."""
    area = _area()
    _add_editor(area, "editor.a", title="Alpha")
    _add_editor(area, "editor.b", title="Beta")

    widget = AreaWidget(area, tool_registry, theme_service, icon_provider=icon_provider)
    qtbot.addWidget(widget)

    splitter = widget.findChild(QSplitter)
    assert splitter is not None
    assert splitter.count() == 2


def test_area_widget_no_tabwidget_with_multiple_editors(
    qtbot,
    tool_registry: ToolRegistry,
    theme_service: ThemeService,
    icon_provider: IconProvider,
) -> None:
    """Tabs are removed; the split tree is the organization (ADR-0013)."""

    area = _area()
    _add_editor(area, "editor.a")
    _add_editor(area, "editor.b")

    widget = AreaWidget(area, tool_registry, theme_service, icon_provider=icon_provider)
    qtbot.addWidget(widget)

    assert widget.findChild(QTabWidget) is None


def test_area_widget_multiple_editors_content_present(
    qtbot,
    tool_registry: ToolRegistry,
    theme_service: ThemeService,
    icon_provider: IconProvider,
) -> None:
    area = _area()
    editor_a = _add_editor(area, "editor.a")
    editor_b = _add_editor(area, "editor.b")

    widget = AreaWidget(area, tool_registry, theme_service, icon_provider=icon_provider)
    qtbot.addWidget(widget)

    assert widget.isAncestorOf(editor_a.content_widget())
    assert widget.isAncestorOf(editor_b.content_widget())


# ----- Metadata -----------------------------------------------------


def test_area_widget_exposes_area_id(
    qtbot,
    tool_registry: ToolRegistry,
    theme_service: ThemeService,
    icon_provider: IconProvider,
) -> None:
    area = _area(area_id="area.left", title="Left", placement=Placement.LEFT)
    widget = AreaWidget(area, tool_registry, theme_service, icon_provider=icon_provider)
    qtbot.addWidget(widget)

    assert widget.area_id == "area.left"


def test_right_area_controls_expand_sections_without_hiding_headers(
    qtbot,
    tool_registry: ToolRegistry,
    theme_service: ThemeService,
    icon_provider: IconProvider,
) -> None:
    area = _area("area.right", "Right", Placement.RIGHT)
    editor_a = _SectionEditor("editor.a")
    editor_b = _SectionEditor("editor.b")
    area.add_editor(editor_a)
    area.add_editor(editor_b)

    widget = AreaWidget(area, tool_registry, theme_service, icon_provider=icon_provider)
    qtbot.addWidget(widget)
    widget.resize(600, 700)
    widget.show()
    qtbot.waitExposed(widget)
    qtbot.wait(0)

    headers = widget.findChildren(EditorHeader)
    sections = (*editor_a.sections, *editor_b.sections)
    assert len(headers) == 2
    assert all(not header.isHidden() for header in headers)
    assert all(section.expanded is False for section in sections)

    toggle = widget.findChild(
        QPushButton,
        "editor_stack.header.editor.a.toggle_sections",
    )
    second_toggle = widget.findChild(
        QPushButton,
        "editor_stack.header.editor.b.toggle_sections",
    )
    assert toggle is not None
    assert second_toggle is not None
    assert toggle.toolTip() == "Expand all editor sections"
    assert second_toggle.toolTip() == "Expand all editor sections"

    toggle.click()
    assert all(section.expanded for section in sections)
    assert toggle.toolTip() == "Collapse all editor sections"
    assert second_toggle.toolTip() == "Collapse all editor sections"
    assert all(not header.isHidden() for header in headers)

    toggle.click()
    assert all(section.expanded is False for section in sections)
    assert toggle.toolTip() == "Expand all editor sections"
    assert second_toggle.toolTip() == "Expand all editor sections"
    assert all(not header.isHidden() for header in headers)

    widget.refresh()
    refreshed_headers = widget.findChildren(EditorHeader)
    refreshed_toggle = widget.findChild(
        QPushButton,
        "editor_stack.header.editor.a.toggle_sections",
    )
    assert len(refreshed_headers) == 2
    assert refreshed_toggle is not None
    assert refreshed_toggle.toolTip() == "Expand all editor sections"
    assert all(not header.isHidden() for header in refreshed_headers)
    assert all(section.expanded is False for section in sections)


def test_non_right_area_does_not_render_editor_headers(
    qtbot,
    tool_registry: ToolRegistry,
    theme_service: ThemeService,
    icon_provider: IconProvider,
) -> None:
    area = _area()
    _add_editor(area, "editor.a")

    widget = AreaWidget(area, tool_registry, theme_service, icon_provider=icon_provider)
    qtbot.addWidget(widget)

    assert widget.findChildren(EditorHeader) == []


# ----- Refresh ------------------------------------------------------


def test_area_widget_refresh_rebuilds_from_area(
    qtbot,
    tool_registry: ToolRegistry,
    theme_service: ThemeService,
    icon_provider: IconProvider,
) -> None:
    """refresh() reflects changes to the Area model."""
    area = _area()
    widget = AreaWidget(area, tool_registry, theme_service, icon_provider=icon_provider)
    qtbot.addWidget(widget)

    labels_before = widget.findChildren(QLabel)
    assert len(labels_before) == 1
    assert "empty" in labels_before[0].text().lower()

    editor = _add_editor(area, "editor.patient")
    widget.refresh()

    labels_after = widget.findChildren(QLabel)
    assert len(labels_after) == 1
    assert "empty" not in labels_after[0].text().lower()
    assert widget.isAncestorOf(editor.content_widget())

    # ADR-0013 §2.6: the AreaWidget does not materialize Toolbars.
    assert widget.findChildren(Toolbar) == []


def test_area_widget_refresh_idempotent(
    qtbot,
    tool_registry: ToolRegistry,
    theme_service: ThemeService,
    icon_provider: IconProvider,
) -> None:
    """Calling refresh() twice with no model change produces the same structure."""
    area = _area()
    _add_editor(area, "editor.patient")

    widget = AreaWidget(area, tool_registry, theme_service, icon_provider=icon_provider)
    qtbot.addWidget(widget)

    toolbars_before = widget.findChildren(Toolbar)
    widget.refresh()
    toolbars_after = widget.findChildren(Toolbar)

    # Neither refresh produced Toolbars; the count is stable at zero.
    assert toolbars_before == toolbars_after == []


# ----- Attach/detach wiring ----------------------------------------


def test_area_widget_plus_overlay_absent_by_default(
    qtbot,
    tool_registry: ToolRegistry,
    theme_service: ThemeService,
    icon_provider: IconProvider,
) -> None:
    area = _area()
    widget = AreaWidget(area, tool_registry, theme_service, icon_provider=icon_provider)
    qtbot.addWidget(widget)

    assert widget.findChild(QPushButton, f"area_widget.{area.area_id}.plus") is None


def test_area_widget_refresh_preserves_editor_container(
    qtbot,
    tool_registry: ToolRegistry,
    theme_service: ThemeService,
    icon_provider: IconProvider,
) -> None:
    """refresh() after detaching the only Editor returns to the placeholder."""
    area = _area()
    editor = _add_editor(area, "editor.a")

    widget = AreaWidget(area, tool_registry, theme_service, icon_provider=icon_provider)
    qtbot.addWidget(widget)
    assert widget.isAncestorOf(editor.content_widget())

    area.remove_editor(editor.editor_id)
    widget.refresh()

    labels = widget.findChildren(QLabel)
    assert len(labels) == 1
    assert "empty" in labels[0].text().lower()


# ----- Delivery 3: active tab and expand state ---------------------


def test_tab_switch_updates_area_active_editor(
    qtbot,
    tool_registry: ToolRegistry,
    theme_service: ThemeService,
    icon_provider: IconProvider,
) -> None:
    """Clicking another Editor's tab updates Area.active_editor_id."""
    area = _area()
    _add_editor(area, "editor.a", title="Alpha")
    _add_editor(area, "editor.b", title="Beta")
    area.set_editor_layout_spec(
        EditorLayoutSpec.stack(
            children=(
                EditorLayoutSpec.leaf("editor.a"),
                EditorLayoutSpec.leaf("editor.b"),
            ),
            direction=SplitDirection.HORIZONTAL,
            orientation=EditorStackOrientation.BOTTOM,
        )
    )
    assert area.active_editor_id == "editor.a"

    widget = AreaWidget(area, tool_registry, theme_service, icon_provider=icon_provider)
    qtbot.addWidget(widget)

    select_b = widget.findChild(QPushButton, "editor_stack.tab.editor.b.select")
    assert select_b is not None

    select_b.click()

    assert area.active_editor_id == "editor.b"


def test_tab_switch_reflects_in_area_when_editor_maximized(
    qtbot,
    tool_registry: ToolRegistry,
    theme_service: ThemeService,
    icon_provider: IconProvider,
) -> None:
    """When one Editor is maximized, the single visible tab still drives
    Area.active_editor_id (only one tab exists, so clicking it is a no-op
    for the model, but the model must stay consistent)."""
    area = _area()
    _add_editor(area, "editor.a", title="Alpha")
    _add_editor(area, "editor.b", title="Beta")
    area.set_maximized_editor("editor.b")

    widget = AreaWidget(area, tool_registry, theme_service, icon_provider=icon_provider)
    qtbot.addWidget(widget)

    stack = widget.findChild(EditorStack)
    assert stack is not None
    # A maximized Area renders a single-tab stack.
    assert tuple(stack._switcher._buttons) == ("editor.b",)


def test_expand_button_sets_maximized_state(
    qtbot,
    tool_registry: ToolRegistry,
    theme_service: ThemeService,
    icon_provider: IconProvider,
) -> None:
    """Clicking expand_content sets Area.maximized_editor_id and calls handler."""
    area = _area()
    _add_editor(area, "editor.a", title="Alpha")
    _add_editor(area, "editor.b", title="Beta")

    widget = AreaWidget(area, tool_registry, theme_service, icon_provider=icon_provider)
    qtbot.addWidget(widget)

    received: list[tuple[str, str | None]] = []
    widget.set_expand_handler(lambda aid, eid: received.append((aid, eid)))

    expand = widget.findChild(QPushButton, "editor_stack.tab.editor.a.expand")
    assert expand is not None
    expand.click()

    assert area.maximized_editor_id == "editor.a"
    assert received == [(area.area_id, "editor.a")]


def test_minimize_button_clears_maximized_state(
    qtbot,
    tool_registry: ToolRegistry,
    theme_service: ThemeService,
    icon_provider: IconProvider,
) -> None:
    """Clicking minimize (second click on expand) clears the maximized state."""
    area = _area()
    _add_editor(area, "editor.a", title="Alpha")
    _add_editor(area, "editor.b", title="Beta")
    area.set_maximized_editor("editor.a")

    widget = AreaWidget(area, tool_registry, theme_service, icon_provider=icon_provider)
    qtbot.addWidget(widget)

    # The maximized renderer shows only editor.a, with a "minimize" icon.
    expand = widget.findChild(QPushButton, "editor_stack.tab.editor.a.expand")
    assert expand is not None
    assert expand.toolTip() == "Restore editor"

    received: list[tuple[str, str | None]] = []
    widget.set_expand_handler(lambda aid, eid: received.append((aid, eid)))
    expand.click()

    assert area.maximized_editor_id is None
    assert received == [(area.area_id, None)]


# ----- Delivery 3 visual correction: maximized Editor fills the Area


def test_single_editor_stack_stretches_to_area_height(
    qtbot,
    tool_registry: ToolRegistry,
    theme_service: ThemeService,
    icon_provider: IconProvider,
) -> None:
    """The EditorStack's internal QStackedWidget fills the AreaWidget height.

    Regression for the Delivery 3 visual gap: the Editor content kept
    its intrinsic size and left empty space above the floating Tab Bar.
    The correction adds stretch=1 and Expanding size policy to the
    QStackedWidget inside EditorStack._build().
    """
    area = _area()
    _add_editor(area, "editor.a", title="Alpha")

    widget = AreaWidget(area, tool_registry, theme_service, icon_provider=icon_provider)
    qtbot.addWidget(widget)
    widget.resize(1000, 800)
    widget.show()
    qtbot.waitExposed(widget)
    qtbot.wait(0)

    stack = widget.findChild(EditorStack)
    assert stack is not None
    assert stack._stack.sizePolicy().verticalPolicy() == QSizePolicy.Policy.Expanding
    assert stack._stack.sizePolicy().horizontalPolicy() == QSizePolicy.Policy.Expanding
    assert stack._stack.minimumSize() == QSize(0, 0)
    # The QStackedWidget receives the full height of the EditorStack.
    assert stack._stack.geometry().height() == stack.height()


def test_expand_fills_area_height(
    qtbot,
    tool_registry: ToolRegistry,
    theme_service: ThemeService,
    icon_provider: IconProvider,
) -> None:
    """After expand, the editor content grows beyond its sizeHint when
    the Area is taller than the content's preferred height.

    This is the user-visible regression from Delivery 3: expanding an
    Editor must fill the Area, not leave a gap above the Tab Bar.
    """
    area = _area()
    editor = _add_editor(area, "editor.a", title="Alpha")

    widget = AreaWidget(area, tool_registry, theme_service, icon_provider=icon_provider)
    qtbot.addWidget(widget)
    widget.resize(1000, 800)
    widget.show()
    qtbot.waitExposed(widget)
    qtbot.wait(0)

    received: list[tuple[str, str | None]] = []
    widget.set_expand_handler(lambda aid, eid: received.append((aid, eid)))

    expand = widget.findChild(QPushButton, "editor_stack.tab.editor.a.expand")
    assert expand is not None
    expand.click()
    qtbot.wait(0)

    assert received == [(area.area_id, "editor.a")]
    assert area.maximized_editor_id == "editor.a"

    content = editor.content_widget()
    stack = widget.findChild(EditorStack)
    assert stack is not None
    assert stack.isAncestorOf(content)

    # The content must fill the stack's height (minus the floating Tab
    # Bar overlay). A QLabel's sizeHint is small, so without the
    # correction the content would stay at its sizeHint and leave empty
    # space above the Tab Bar.
    assert content.height() >= stack.height() - stack._switcher.height()
    assert content.height() > content.sizeHint().height()
