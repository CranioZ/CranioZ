"""Unit tests for IconButton."""

from __future__ import annotations

import pytest
from PySide6.QtCore import QSize, Qt

from cranioz.ui.icons.provider import IconProvider
from cranioz.ui.widgets.buttons import IconButton


def test_default_state_and_accessibility(qtbot) -> None:
    btn = IconButton(icon_name="edit", tooltip="Edit item")
    qtbot.addWidget(btn)
    assert btn.icon_name() == "edit"
    assert btn.toolTip() == "Edit item"
    assert btn.accessibleName() == "Edit item"
    assert btn.isCheckable() is False
    assert btn.isChecked() is False
    assert btn.isEnabled() is True
    assert btn.property("class") == "icon-button"
    assert btn.size() == QSize(28, 28)


def test_uses_real_icon_when_provider_returns_non_null(qtbot, icon_provider: IconProvider) -> None:
    btn = IconButton(icon_name="eye-open", icon_provider=icon_provider, tooltip="Show")
    qtbot.addWidget(btn)
    assert btn.icon().isNull() is False
    assert btn.text() == ""
    assert btn.toolButtonStyle() == Qt.ToolButtonStyle.ToolButtonIconOnly


def test_falls_back_to_text_glyph_when_icon_is_null(
    qtbot, null_icon_provider: IconProvider
) -> None:
    btn = IconButton(icon_name="eye-open", icon_provider=null_icon_provider)
    qtbot.addWidget(btn)
    assert btn.icon().isNull() is True
    assert btn.text() == "👁"
    assert btn.toolButtonStyle() == Qt.ToolButtonStyle.ToolButtonTextOnly


def test_falls_back_to_initial_without_provider(qtbot) -> None:
    btn = IconButton(icon_name="delete")
    qtbot.addWidget(btn)
    assert btn.text() == "D"
    assert btn.icon().isNull() is True


def test_checkable_emits_toggled_signal(qtbot) -> None:
    btn = IconButton(icon_name="lock", checkable=True, checked=False)
    qtbot.addWidget(btn)
    with qtbot.waitSignal(btn.toggled, timeout=500) as blocker:
        btn.click()
    assert blocker.args == [True]
    assert btn.isChecked() is True


def test_set_button_size_updates_dimensions_and_validates(qtbot) -> None:
    btn = IconButton(icon_name="home", size=32)
    qtbot.addWidget(btn)
    assert btn.button_size() == 32
    assert btn.size() == QSize(32, 32)
    assert btn.iconSize() == QSize(24, 24)

    btn.set_button_size(24)
    assert btn.size() == QSize(24, 24)
    assert btn.iconSize() == QSize(16, 16)

    with pytest.raises(ValueError, match="positive"):
        btn.set_button_size(0)


def test_set_icon_name_and_provider_refresh(qtbot, icon_provider: IconProvider) -> None:
    btn = IconButton(icon_name="missing")
    qtbot.addWidget(btn)
    assert btn.text() == "M"

    btn.set_icon_name("eye-open")
    btn.set_icon_provider(icon_provider)
    assert btn.icon_name() == "eye-open"
    assert btn.icon().isNull() is False
    assert btn.text() == ""
