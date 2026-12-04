"""Unit tests for the floating slice control."""

from __future__ import annotations

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QSlider

from cranioz.ui.widgets.sliders import SliceControl


def test_defaults(qtbot) -> None:
    control = SliceControl(object_name_prefix="test.slice")
    qtbot.addWidget(control)

    assert control.minimum == 0
    assert control.maximum == 0
    assert control.value == 0
    assert control.value_label.text() == "0 / 0"
    assert control.findChild(QSlider, "test.slice.slider") is control.slider
    assert control.opacity == pytest.approx(0.32)
    assert control.pointer_is_near is False


def test_set_range_updates_value_and_label_without_emitting(qtbot) -> None:
    control = SliceControl()
    qtbot.addWidget(control)
    emitted: list[int] = []
    control.value_changed.connect(emitted.append)

    control.set_range(0, 9, 4)

    assert control.value == 4
    assert control.value_label.text() == "5 / 10"
    assert emitted == []


def test_user_change_emits_value(qtbot) -> None:
    control = SliceControl()
    qtbot.addWidget(control)
    control.set_range(0, 9, 4)
    emitted: list[int] = []
    control.value_changed.connect(emitted.append)

    control.slider.setValue(7)

    assert control.value == 7
    assert control.value_label.text() == "8 / 10"
    assert emitted == [7]


def test_compact_height_includes_bottom_inset(qtbot) -> None:
    control = SliceControl(bottom_margin=6)
    qtbot.addWidget(control)

    assert control.height() == 34


def test_negative_bottom_margin_is_rejected() -> None:
    with pytest.raises(ValueError, match="bottom_margin"):
        SliceControl(bottom_margin=-1)


def test_reveals_near_pointer_and_fades_after_pointer_leaves(qtbot) -> None:
    control = SliceControl(fade_delay_ms=20)
    qtbot.addWidget(control)
    control.move(200, 200)
    control.show()
    qtbot.wait(10)

    near = control.mapToGlobal(QPoint(control.width() // 2, control.height() // 2))
    control.update_pointer_position(near)

    assert control.pointer_is_near is True
    qtbot.waitUntil(lambda: control.opacity > 0.99, timeout=500)

    far = control.mapToGlobal(QPoint(control.width() + 100, control.height() + 100))
    control.update_pointer_position(far)

    assert control.pointer_is_near is False
    qtbot.waitUntil(lambda: control.opacity <= 0.33, timeout=1000)


def test_click_on_control_reveals_immediately(qtbot) -> None:
    control = SliceControl()
    qtbot.addWidget(control)
    control.show()

    QTest.mouseClick(
        control.slider,
        Qt.MouseButton.LeftButton,
        pos=control.slider.rect().center(),
    )

    qtbot.waitUntil(lambda: control.opacity > 0.99, timeout=500)


def test_invalid_visibility_options_are_rejected() -> None:
    with pytest.raises(ValueError, match="idle_opacity"):
        SliceControl(idle_opacity=1.1)
    with pytest.raises(ValueError, match="reveal_distance"):
        SliceControl(reveal_distance=-1)
    with pytest.raises(ValueError, match="fade_delay_ms"):
        SliceControl(fade_delay_ms=-1)
