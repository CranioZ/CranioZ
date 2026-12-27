"""Unit tests for PrimaryButton."""

from __future__ import annotations

from cranioz.ui.icons.provider import IconProvider
from cranioz.ui.widgets.buttons import PrimaryButton


def test_default_state_and_accessibility(qtbot) -> None:
    btn = PrimaryButton("Continue", tooltip="Go to next step")
    qtbot.addWidget(btn)
    assert btn.text() == "Continue"
    assert btn.toolTip() == "Go to next step"
    assert btn.accessibleName() == "Continue"
    assert btn.isEnabled() is True
    assert btn.autoDefault() is False
    assert btn.property("class") == "primary-button"
    assert btn.icon().isNull() is True


def test_emits_clicked_signal(qtbot) -> None:
    btn = PrimaryButton("Start")
    qtbot.addWidget(btn)
    with qtbot.waitSignal(btn.clicked, timeout=500):
        btn.click()


def test_uses_icon_from_provider_without_overwriting_text(
    qtbot, icon_provider: IconProvider
) -> None:
    btn = PrimaryButton("Show", icon_name="eye-open", icon_provider=icon_provider)
    qtbot.addWidget(btn)
    assert btn.text() == "Show"
    assert btn.icon_name() == "eye-open"
    assert btn.icon().isNull() is False


def test_null_icon_keeps_label_text_and_clears_icon(
    qtbot, null_icon_provider: IconProvider
) -> None:
    btn = PrimaryButton("Show", icon_name="eye-open", icon_provider=null_icon_provider)
    qtbot.addWidget(btn)
    assert btn.text() == "Show"
    assert btn.icon().isNull() is True


def test_set_icon_and_disabled_state(qtbot, icon_provider: IconProvider) -> None:
    btn = PrimaryButton("Save", enabled=False)
    qtbot.addWidget(btn)
    assert btn.isEnabled() is False

    btn.set_icon("eye-open", icon_provider)
    assert btn.icon_name() == "eye-open"
    assert btn.icon().isNull() is False

    btn.setEnabled(True)
    assert btn.isEnabled() is True
    assert btn.icon().isNull() is False
