"""Unit tests for SegmentedControl."""

from __future__ import annotations

import pytest
from PySide6.QtCore import QEvent, Qt
from PySide6.QtWidgets import QFrame, QPushButton

from cranioz.ui.icons.provider import IconProvider
from cranioz.ui.theme.service import ThemeService
from cranioz.ui.theme.tokens import ThemeMode
from cranioz.ui.widgets.navigation import SegmentedControl, SegmentItem


def _buttons(control: SegmentedControl) -> list[QPushButton]:
    return control.findChildren(QPushButton)


def _indicator(control: SegmentedControl) -> QFrame:
    indicator = control.findChild(QFrame, "CraniozSegmentedControlIndicator")
    assert indicator is not None
    return indicator


def test_construction_with_items_and_defaults(qtbot) -> None:
    items = [
        SegmentItem("axial", "Axial"),
        SegmentItem("coronal", "Coronal"),
        SegmentItem("sagittal", "Sagittal"),
    ]
    control = SegmentedControl(items)
    qtbot.addWidget(control)

    assert control.segment_keys() == ["axial", "coronal", "sagittal"]
    assert control.selected_key() is None
    assert control.variant() == "accent"
    assert control.is_animated() is True
    assert len(_buttons(control)) == 3
    assert _indicator(control).isHidden() is True


def test_rejects_empty_duplicate_keys_and_invalid_variant(qtbot) -> None:
    with pytest.raises(ValueError, match="variant"):
        SegmentedControl(variant="invalid")  # type: ignore[arg-type]

    control = SegmentedControl()
    qtbot.addWidget(control)
    with pytest.raises(ValueError, match="empty"):
        control.add_segment("", "Empty")
    control.add_segment("a", "A")
    with pytest.raises(ValueError, match="duplicate"):
        control.add_segment("a", "A2")


def test_click_selects_segment_and_emits_signal(qtbot) -> None:
    control = SegmentedControl([SegmentItem("2d", "2D"), SegmentItem("3d", "3D")])
    qtbot.addWidget(control)
    first, second = _buttons(control)

    with qtbot.waitSignal(control.selection_changed, timeout=500) as blocker:
        second.click()

    assert blocker.args == ["3d"]
    assert control.selected_key() == "3d"
    assert first.isChecked() is False
    assert second.isChecked() is True


def test_set_selected_respects_emit_and_raises_for_unknown(qtbot) -> None:
    control = SegmentedControl([SegmentItem("a", "A"), SegmentItem("b", "B")])
    qtbot.addWidget(control)

    emitted: list[str] = []
    control.selection_changed.connect(emitted.append)

    control.set_selected("a")
    assert control.selected_key() == "a"
    assert emitted == []

    control.set_selected("b", emit=True)
    assert control.selected_key() == "b"
    assert emitted == ["b"]

    # Re-selecting active key does not emit duplicate signal.
    control.set_selected("b", emit=True)
    assert emitted == ["b"]

    with pytest.raises(KeyError):
        control.set_selected("missing")


def test_remove_and_clear_segments(qtbot) -> None:
    control = SegmentedControl(
        [
            SegmentItem("a", "A"),
            SegmentItem("b", "B"),
            SegmentItem("c", "C"),
        ]
    )
    qtbot.addWidget(control)
    control.set_selected("b")

    control.remove_segment("b")
    assert control.segment_keys() == ["a", "c"]
    assert control.selected_key() is None
    assert _indicator(control).isHidden() is True

    control.clear()
    assert control.segment_keys() == []
    assert control.selected_key() is None


def test_dynamic_label_tooltip_and_enabled_updates(qtbot) -> None:
    control = SegmentedControl([SegmentItem("a", "Alpha")])
    qtbot.addWidget(control)
    button = _buttons(control)[0]

    control.set_segment_label("a", "Updated")
    assert button.text() == "Updated"
    assert button.accessibleName() == "Updated"

    control.set_segment_tooltip("a", "Updated tooltip")
    assert button.toolTip() == "Updated tooltip"
    assert button.accessibleName() == "Updated tooltip"

    control.set_segment_enabled("a", False)
    assert button.isEnabled() is False


def test_keyboard_navigation_skips_disabled_segments(qtbot) -> None:
    control = SegmentedControl(
        [
            SegmentItem("a", "A"),
            SegmentItem("b", "B", enabled=False),
            SegmentItem("c", "C"),
        ],
        animated=False,
    )
    qtbot.addWidget(control)
    control.show()
    control.set_selected("a")
    first = _buttons(control)[0]
    first.setFocus()

    qtbot.keyClick(first, Qt.Key.Key_Right)
    assert control.selected_key() == "c"

    third = _buttons(control)[2]
    qtbot.keyClick(third, Qt.Key.Key_Home)
    assert control.selected_key() == "a"

    qtbot.keyClick(first, Qt.Key.Key_End)
    assert control.selected_key() == "c"


def test_indicator_tracks_selected_button_geometry(qtbot) -> None:
    control = SegmentedControl(
        [
            SegmentItem("one", "One"),
            SegmentItem("two", "Two"),
            SegmentItem("three", "Three"),
        ],
        animated=False,
    )
    qtbot.addWidget(control)
    control.resize(360, 40)
    control.show()
    qtbot.wait(10)

    buttons = _buttons(control)
    indicator = _indicator(control)

    control.set_selected("two")
    assert indicator.isVisible() is True
    assert indicator.geometry() == buttons[1].geometry()

    control.resize(480, 40)
    qtbot.wait(10)
    assert indicator.geometry() == buttons[1].geometry()


def test_variant_switch_updates_dynamic_properties(qtbot) -> None:
    control = SegmentedControl([SegmentItem("a", "A"), SegmentItem("b", "B")])
    qtbot.addWidget(control)

    control.set_variant("tonal")
    assert control.variant() == "tonal"
    assert control.property("variant") == "tonal"
    assert _indicator(control).property("variant") == "tonal"
    for button in _buttons(control):
        assert button.property("variant") == "tonal"

    with pytest.raises(ValueError, match="variant"):
        control.set_variant("unknown")  # type: ignore[arg-type]


def test_icon_provider_and_theme_refresh(
    qtbot,
    icon_provider: IconProvider,
    theme_service: ThemeService,
) -> None:
    control = SegmentedControl(
        [
            SegmentItem("profile", "Profile", icon_name="professional_profile"),
            SegmentItem("settings", "Settings", icon_name="settings"),
        ],
        icon_provider=icon_provider,
    )
    qtbot.addWidget(control)
    first = _buttons(control)[0]
    assert first.icon().isNull() is False

    dark = first.icon().pixmap(20, 20).toImage()
    theme_service.set_mode(ThemeMode.LIGHT)
    control.refresh_icons()
    light = first.icon().pixmap(20, 20).toImage()
    assert light != dark


def test_icon_only_falls_back_to_text_glyph(
    qtbot,
    null_icon_provider: IconProvider,
) -> None:
    control = SegmentedControl(
        [SegmentItem("search", "", icon_name="search", tooltip="Search")],
        icon_provider=null_icon_provider,
    )
    qtbot.addWidget(control)
    assert _buttons(control)[0].text() == "⌕"


def test_language_change_keeps_accessible_name(qtbot) -> None:
    control = SegmentedControl([SegmentItem("a", "A")])
    qtbot.addWidget(control)
    event = QEvent(QEvent.Type.LanguageChange)
    control.changeEvent(event)
    assert control.accessibleName() != ""
