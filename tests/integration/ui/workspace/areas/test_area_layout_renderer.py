"""Integration tests for AreaLayoutRenderer (revised).

The AreaLayoutRenderer no longer materializes Toolbars; Toolbars
are the View's responsibility (ADR-0013 §2.6, §2.7). The tests
verify that the renderer still organizes Editors correctly and
that no Toolbar widget appears at the Area level.
"""

from __future__ import annotations

import pytest
from PySide6.QtWidgets import QPushButton, QSplitter, QWidget
from pytestqt.qtbot import QtBot
from tests.fixtures.editors.test_editor import DummyEditor

from cranioz.ui.toolbars.base import Toolbar
from cranioz.ui.workspace.areas.area import Area
from cranioz.ui.workspace.areas.area_layout_renderer import AreaLayoutRenderer
from cranioz.ui.workspace.areas.editor_layout_spec import (
    EditorLayoutSpec,
    EditorStackOrientation,
    SplitDirection,
)
from cranioz.ui.workspace.areas.editor_stack import EditorStack
from cranioz.ui.workspace.areas.placement import Placement


@pytest.fixture
def renderer() -> AreaLayoutRenderer:
    return AreaLayoutRenderer()


def _area() -> Area:
    return Area(area_id="area.central", title="Central", placement=Placement.CENTRAL)


def test_single_editor_materializes_an_editor_stack(
    qtbot: QtBot,
    renderer: AreaLayoutRenderer,
) -> None:
    area = _area()
    area.add_editor(DummyEditor(editor_id="editor.a"))
    content_widgets: dict[str, QWidget] = {}

    widget = renderer.render(area, content_widgets)
    qtbot.addWidget(widget)

    assert isinstance(widget, EditorStack)
    assert widget.findChild(QSplitter) is None


def test_left_area_shows_docked_top_editor_tab_bar(
    qtbot: QtBot,
    renderer: AreaLayoutRenderer,
) -> None:
    area = Area(area_id="area.left", title="Left", placement=Placement.LEFT)
    area.add_editor(DummyEditor(editor_id="editor.a"))
    content_widgets: dict[str, QWidget] = {}

    widget = renderer.render(area, content_widgets)
    qtbot.addWidget(widget)
    widget.resize(320, 480)
    widget.show()
    qtbot.wait(0)

    assert isinstance(widget, EditorStack)
    assert not widget._switcher.isHidden()
    assert widget._switcher.property("docked") is True
    assert widget._switcher.property("orientation") == "top"
    assert widget._switcher.width() == widget.width()
    assert widget._switcher.geometry().bottom() < widget._stack.geometry().top()
    assert widget.findChild(QPushButton, "editor_stack.add") is not None
    assert widget.findChild(QPushButton, "editor_stack.split.horizontal") is None
    assert widget.findChild(QPushButton, "editor_stack.split.vertical") is None


def test_right_area_shows_docked_right_editor_tab_bar(
    qtbot: QtBot,
    renderer: AreaLayoutRenderer,
) -> None:
    area = Area(area_id="area.right", title="Right", placement=Placement.RIGHT)
    area.add_editor(DummyEditor(editor_id="editor.a"))
    content_widgets: dict[str, QWidget] = {}

    widget = renderer.render(area, content_widgets)
    qtbot.addWidget(widget)
    widget.resize(320, 480)
    widget.show()
    qtbot.wait(0)

    assert isinstance(widget, EditorStack)
    assert not widget._switcher.isHidden()
    assert widget._switcher.property("docked") is True
    assert widget._switcher.property("orientation") == "right"
    assert widget._switcher.geometry().left() > widget._stack.geometry().right()
    assert widget.findChild(QPushButton, "editor_stack.add") is not None
    assert widget.findChild(QPushButton, "editor_stack.split.horizontal") is None
    assert widget.findChild(QPushButton, "editor_stack.split.vertical") is None


def test_left_area_stack_places_all_tabs_in_the_docked_bar(
    qtbot: QtBot,
    renderer: AreaLayoutRenderer,
) -> None:
    area = Area(area_id="area.left", title="Left", placement=Placement.LEFT)
    area.add_editor(DummyEditor(editor_id="editor.a"))
    area.add_editor(DummyEditor(editor_id="editor.b"))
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
    content_widgets: dict[str, QWidget] = {}

    widget = renderer.render(area, content_widgets)
    qtbot.addWidget(widget)

    assert isinstance(widget, EditorStack)
    assert widget._switcher.property("docked") is True
    assert (
        widget._switcher.findChild(
            QPushButton,
            "editor_stack.tab.editor.a.select",
        )
        is not None
    )
    assert (
        widget._switcher.findChild(
            QPushButton,
            "editor_stack.tab.editor.b.select",
        )
        is not None
    )


def test_non_central_area_without_tab_bar_hides_switcher(
    qtbot: QtBot,
    renderer: AreaLayoutRenderer,
) -> None:
    area = Area(area_id="area.bottom", title="Bottom", placement=Placement.BOTTOM)
    area.add_editor(DummyEditor(editor_id="editor.a"))
    content_widgets: dict[str, QWidget] = {}

    widget = renderer.render(area, content_widgets)
    qtbot.addWidget(widget)

    assert isinstance(widget, EditorStack)
    assert widget._switcher.isHidden()
    assert widget._stack.currentWidget() is not None


def test_single_editor_content_is_present(
    qtbot: QtBot,
    renderer: AreaLayoutRenderer,
) -> None:
    area = _area()
    editor = DummyEditor(editor_id="editor.a")
    area.add_editor(editor)
    content_widgets: dict[str, QWidget] = {}

    widget = renderer.render(area, content_widgets)
    qtbot.addWidget(widget)

    assert widget.isAncestorOf(editor.content_widget())
    assert "editor.a" in content_widgets


def test_single_editor_no_toolbars_at_area_level(
    qtbot: QtBot,
    renderer: AreaLayoutRenderer,
) -> None:
    """ADR-0013 §2.7: the Area does not render Toolbars."""
    area = _area()
    area.add_editor(DummyEditor(editor_id="editor.a"))
    content_widgets: dict[str, QWidget] = {}

    widget = renderer.render(area, content_widgets)
    qtbot.addWidget(widget)

    assert widget.findChildren(Toolbar) == []


def test_multiple_editors_returns_splitter(
    qtbot: QtBot,
    renderer: AreaLayoutRenderer,
) -> None:
    area = _area()
    area.add_editor(DummyEditor(editor_id="editor.a"))
    area.add_editor(DummyEditor(editor_id="editor.b"))
    content_widgets: dict[str, QWidget] = {}

    widget = renderer.render(area, content_widgets)
    qtbot.addWidget(widget)

    splitter = widget if isinstance(widget, QSplitter) else widget.findChild(QSplitter)
    assert splitter is not None
    assert splitter.count() == 2
    assert all(isinstance(splitter.widget(index), EditorStack) for index in range(2))


def test_multiple_editors_content_is_present(
    qtbot: QtBot,
    renderer: AreaLayoutRenderer,
) -> None:
    area = _area()
    editor_a = DummyEditor(editor_id="editor.a")
    editor_b = DummyEditor(editor_id="editor.b")
    area.add_editor(editor_a)
    area.add_editor(editor_b)
    content_widgets: dict[str, QWidget] = {}

    widget = renderer.render(area, content_widgets)
    qtbot.addWidget(widget)

    assert widget.isAncestorOf(editor_a.content_widget())
    assert widget.isAncestorOf(editor_b.content_widget())
    assert set(content_widgets.keys()) == {
        "__editor_stack__",
        "editor.a",
        "editor.b",
    }


def test_empty_area_raises(renderer: AreaLayoutRenderer) -> None:
    area = _area()
    content_widgets: dict[str, QWidget] = {}
    with pytest.raises(ValueError, match="non-empty Area"):
        renderer.render(area, content_widgets)


def test_empty_area_renders_editor_shell(
    qtbot: QtBot,
    renderer: AreaLayoutRenderer,
) -> None:
    area = _area()
    content_widgets: dict[str, QWidget] = {}

    result = renderer.render_empty(area, content_widgets)
    qtbot.addWidget(result)

    assert isinstance(result, EditorStack)
    assert content_widgets["__editor_stack__"] is result
    assert result.findChild(QWidget, "area_widget.area.central.placeholder") is not None


def test_stack_spec_materializes_editor_stack(
    qtbot: QtBot,
    renderer: AreaLayoutRenderer,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """STACK materializes an EditorStack."""
    area = _area()
    area.add_editor(DummyEditor(editor_id="editor.a"))
    area.add_editor(DummyEditor(editor_id="editor.b"))
    content_widgets: dict[str, QWidget] = {}

    # Set a fake EditorLayoutSpec on the Area to trigger STACK materialization.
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

    result = renderer.render(area, content_widgets)
    qtbot.addWidget(result)

    assert isinstance(result, EditorStack)
    assert "__editor_stack__" in content_widgets
    assert content_widgets["__editor_stack__"] is result


def test_editor_stack_has_no_duplicate_close_header(
    qtbot: QtBot,
    renderer: AreaLayoutRenderer,
) -> None:
    area = _area()
    area.add_editor(DummyEditor(editor_id="editor.a"))
    content_widgets: dict[str, QWidget] = {}

    result = renderer.render(area, content_widgets)
    qtbot.addWidget(result)

    # The only close control is the action inside the Tab Bar.
    assert (
        result.findChild(
            QWidget,
            "area_widget.area.central.editor.editor.a.close",
        )
        is None
    )
    assert (
        result.findChild(
            QWidget,
            "editor_stack.tab.editor.a.close",
        )
        is not None
    )


# ----- Delivery 3: maximized Editor and expand handler -------------


def test_render_with_maximized_editor_renders_single_stack(
    qtbot: QtBot,
    renderer: AreaLayoutRenderer,
) -> None:
    """With maximized_editor_id set, render() produces an EditorStack with one tab."""
    area = _area()
    area.add_editor(DummyEditor(editor_id="editor.a"))
    area.add_editor(DummyEditor(editor_id="editor.b"))
    area.set_maximized_editor("editor.b")
    content_widgets: dict[str, QWidget] = {}

    widget = renderer.render(area, content_widgets)
    qtbot.addWidget(widget)

    assert isinstance(widget, EditorStack)
    assert tuple(widget._switcher._buttons) == ("editor.b",)


def test_render_without_maximized_renders_all_tabs(
    qtbot: QtBot,
    renderer: AreaLayoutRenderer,
) -> None:
    area = _area()
    area.add_editor(DummyEditor(editor_id="editor.a"))
    area.add_editor(DummyEditor(editor_id="editor.b"))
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
    area.set_maximized_editor(None)
    content_widgets: dict[str, QWidget] = {}

    widget = renderer.render(area, content_widgets)
    qtbot.addWidget(widget)

    assert isinstance(widget, EditorStack)
    assert len(widget._switcher._buttons) == 2


def test_expand_handler_is_called_when_switcher_toggles(
    qtbot: QtBot,
    renderer: AreaLayoutRenderer,
) -> None:
    received: list[tuple[str, str | None]] = []
    renderer.set_expand_handler(lambda aid, eid: received.append((aid, eid)))

    area = _area()
    area.add_editor(DummyEditor(editor_id="editor.a"))
    content_widgets: dict[str, QWidget] = {}

    widget = renderer.render(area, content_widgets)
    qtbot.addWidget(widget)

    expand = widget.findChild(QPushButton, "editor_stack.tab.editor.a.expand")
    assert expand is not None
    expand.click()

    assert received == [(area.area_id, "editor.a")]
    assert area.maximized_editor_id == "editor.a"


def test_split_handler_receives_direction_and_active_editor(
    qtbot: QtBot,
    renderer: AreaLayoutRenderer,
) -> None:
    received: list[tuple[str, str, SplitDirection]] = []
    renderer.set_split_handler(
        lambda area_id, editor_id, direction: received.append((area_id, editor_id, direction))
    )
    area = _area()
    area.add_editor(DummyEditor(editor_id="editor.a"))
    content_widgets: dict[str, QWidget] = {}

    widget = renderer.render(area, content_widgets)
    qtbot.addWidget(widget)
    split = widget.findChild(QPushButton, "editor_stack.split.horizontal")
    assert split is not None
    split.click()

    assert received == [(area.area_id, "editor.a", SplitDirection.HORIZONTAL)]


def test_render_clears_stale_maximized_state(
    qtbot: QtBot,
    renderer: AreaLayoutRenderer,
) -> None:
    """If maximized_editor_id references a removed Editor, render() clears it."""
    area = _area()
    area.add_editor(DummyEditor(editor_id="editor.a"))
    area.set_maximized_editor("editor.a")
    area.remove_editor("editor.a")
    area.add_editor(DummyEditor(editor_id="editor.b"))
    content_widgets: dict[str, QWidget] = {}

    widget = renderer.render(area, content_widgets)
    qtbot.addWidget(widget)

    assert isinstance(widget, EditorStack)
    assert area.maximized_editor_id is None
