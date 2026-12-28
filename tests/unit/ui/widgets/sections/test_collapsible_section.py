"""Unit tests for CollapsibleSection."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QHBoxLayout, QLabel, QToolButton

from cranioz.ui.icons.provider import IconProvider
from cranioz.ui.widgets.lists import DragHandle
from cranioz.ui.widgets.sections import CollapsibleSection


@pytest.fixture(autouse=True)
def _isolate_application_stylesheet(qapp: QApplication) -> Iterator[None]:
    """Keep widget geometry independent of stylesheets applied by other tests."""
    previous_stylesheet = qapp.styleSheet()
    qapp.setStyleSheet("")
    try:
        yield
    finally:
        qapp.setStyleSheet(previous_stylesheet)


def test_defaults(qtbot) -> None:
    section = CollapsibleSection("Agenda")
    qtbot.addWidget(section)
    assert section.title == "Agenda"
    assert section.expanded is True
    assert section.draggable is False
    assert section.accessibleName() == "Agenda"
    assert section.property("variant") == "collapsible-section"


def test_header_uses_compact_margins(qtbot) -> None:
    section = CollapsibleSection("Agenda")
    qtbot.addWidget(section)
    layout = section.header_widget.layout()
    margins = layout.contentsMargins()

    assert (margins.left(), margins.top(), margins.right(), margins.bottom()) == (4, 2, 4, 2)
    assert layout.spacing() == 4


def test_compact_variant_reduces_header_and_handle_dimensions(qtbot) -> None:
    section = CollapsibleSection("Agenda", draggable=True, compact=True)
    qtbot.addWidget(section)
    layout = section.header_widget.layout()
    margins = layout.contentsMargins()
    handle = section.findChild(DragHandle)

    assert section.property("density") == "compact"
    assert (margins.left(), margins.top(), margins.right(), margins.bottom()) == (2, 0, 2, 0)
    assert layout.spacing() == 2
    arrow = section.findChild(QLabel, "CraniozCollapsibleSectionArrow")
    assert arrow is not None
    assert (arrow.width(), arrow.height()) == (18, 18)
    assert handle is not None
    assert (handle.width(), handle.height()) == (18, 18)
    assert (handle.iconSize().width(), handle.iconSize().height()) == (14, 14)


def test_toggle_emits_expanded_changed(qtbot) -> None:
    section = CollapsibleSection("Agenda")
    qtbot.addWidget(section)
    with qtbot.waitSignal(section.expanded_changed, timeout=500) as blocker:
        section.toggle()
    assert blocker.args == [False]
    assert section.expanded is False


def test_set_expanded_same_value_does_not_emit(qtbot) -> None:
    section = CollapsibleSection("Agenda")
    qtbot.addWidget(section)
    emitted: list[bool] = []
    section.expanded_changed.connect(emitted.append)
    section.set_expanded(True)
    assert emitted == []


def test_header_mouse_click_toggles(qtbot) -> None:
    section = CollapsibleSection("Agenda")
    qtbot.addWidget(section)
    section.show()
    QTest.mouseClick(
        section.header_widget,
        Qt.MouseButton.LeftButton,
        pos=QPoint(section.header_widget.width() // 2, 10),
    )
    assert section.expanded is False


def test_space_and_enter_toggle_header(qtbot) -> None:
    section = CollapsibleSection("Agenda")
    qtbot.addWidget(section)
    section.show()
    QTest.keyClick(section.header_widget, Qt.Key.Key_Space)
    assert section.expanded is False
    QTest.keyClick(section.header_widget, Qt.Key.Key_Return)
    assert section.expanded is True


def test_draggable_controls_handle_visibility(
    qtbot,
    null_icon_provider: IconProvider,
) -> None:
    section = CollapsibleSection(
        "Agenda",
        draggable=True,
        icon_provider=null_icon_provider,
    )
    qtbot.addWidget(section)
    handle = section.findChild(DragHandle)
    assert handle is not None
    assert handle.isHidden() is False

    section.set_draggable(False)
    assert handle.isHidden() is True
    section.set_draggable(True)
    assert handle.isHidden() is False


def test_arrow_icons_use_the_injected_svg_provider(
    qtbot,
    icon_provider: IconProvider,
) -> None:
    section = CollapsibleSection("Agenda", icon_provider=icon_provider)
    qtbot.addWidget(section)
    arrow = section.findChild(QLabel, "CraniozCollapsibleSectionArrow")
    assert arrow is not None
    assert arrow.text() == ""
    expanded_image = arrow.pixmap().toImage()
    assert expanded_image.isNull() is False

    section.toggle()

    assert arrow.text() == ""
    collapsed_image = arrow.pixmap().toImage()
    assert collapsed_image.isNull() is False
    assert collapsed_image != expanded_image


def test_drag_handle_is_positioned_at_header_right_edge(qtbot) -> None:
    section = CollapsibleSection("Agenda", draggable=True)
    qtbot.addWidget(section)
    handle = section.findChild(DragHandle)
    assert handle is not None

    layout = section.header_widget.layout()
    assert layout is not None
    assert layout.indexOf(handle) == layout.count() - 1


def test_drag_started_is_forwarded(qtbot) -> None:
    section = CollapsibleSection("Agenda", draggable=True)
    qtbot.addWidget(section)
    handle = section.findChild(DragHandle)
    assert handle is not None
    with qtbot.waitSignal(section.drag_started, timeout=500):
        handle.pressed.emit()


def test_body_widget_follows_expanded_state(qtbot) -> None:
    section = CollapsibleSection("Agenda", expanded=False)
    qtbot.addWidget(section)
    body = QLabel("Content")
    section.set_body_widget(body)
    assert section.body_widget is body
    assert body.isVisibleTo(section) is False

    section.set_expanded(True)
    assert body.isVisibleTo(section) is True


def test_subtitle_is_hidden_by_default(qtbot) -> None:
    section = CollapsibleSection("Agenda")
    qtbot.addWidget(section)
    subtitle = section.findChild(QLabel, "CraniozCollapsibleSectionSubtitle")
    assert subtitle is not None
    assert section.subtitle == ""
    assert subtitle.isHidden() is True


def test_subtitle_can_be_set_updated_and_cleared(qtbot) -> None:
    section = CollapsibleSection("Agenda", subtitle="Summary line")
    qtbot.addWidget(section)
    subtitle = section.findChild(QLabel, "CraniozCollapsibleSectionSubtitle")
    assert subtitle is not None
    assert section.subtitle == "Summary line"
    assert subtitle.text() == "Summary line"
    assert subtitle.isHidden() is False
    assert section.accessibleName() == "Agenda"

    section.set_subtitle("Updated summary")
    assert section.subtitle == "Updated summary"
    assert subtitle.text() == "Updated summary"
    assert subtitle.isHidden() is False

    section.set_subtitle("   ")
    assert section.subtitle == ""
    assert subtitle.isHidden() is True


def test_status_is_hidden_by_default(qtbot) -> None:
    section = CollapsibleSection("Agenda")
    qtbot.addWidget(section)
    status = section.findChild(QLabel, "CraniozCollapsibleSectionStatus")
    assert status is not None
    assert section.status == ""
    assert status.isHidden() is True
    assert status.property("severity") == "neutral"


def test_status_can_be_set_updated_and_cleared(qtbot) -> None:
    section = CollapsibleSection("Agenda")
    qtbot.addWidget(section)
    status = section.findChild(QLabel, "CraniozCollapsibleSectionStatus")
    assert status is not None

    section.set_status("1 invalid", "error")
    assert section.status == "1 invalid"
    assert status.isHidden() is False
    assert status.property("severity") == "error"

    section.set_status("1 modified", "pending")
    assert section.status == "1 modified"
    assert status.property("severity") == "pending"

    section.set_status("", "neutral")
    assert section.status == ""
    assert status.isHidden() is True


def test_header_widget_is_inserted_before_drag_handle(qtbot) -> None:
    section = CollapsibleSection("Library", draggable=True)
    qtbot.addWidget(section)
    action = QToolButton(section)
    action.setObjectName("header_action")
    section.add_header_widget(action)

    header_layout = section.header_widget.layout()
    assert isinstance(header_layout, QHBoxLayout)
    handle = section.findChild(DragHandle)
    assert handle is not None
    assert header_layout.indexOf(action) == header_layout.indexOf(handle) - 1
