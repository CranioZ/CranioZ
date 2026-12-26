"""Unit tests for the structural Preferences Window (SettingsDialog)."""

from __future__ import annotations

from PySide6.QtCore import QEvent, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QDialog, QLineEdit

import cranioz.ui.dialogs.settings.preferences_dialog as preferences_module
from cranioz.ui.dialogs.settings import SettingsDialog, SettingsRequest
from cranioz.ui.settings import ConfigurationView, SettingsNavigation
from cranioz.ui.widgets.advanced.search_field import SearchField


def _make_dialog(qtbot, icon_provider) -> SettingsDialog:
    dialog = SettingsDialog(icon_provider=icon_provider)
    qtbot.addWidget(dialog)
    return dialog


def test_shell_contract(qtbot, icon_provider) -> None:
    dialog = _make_dialog(qtbot, icon_provider)

    assert dialog.windowTitle() == "Settings"
    assert dialog.accessibleName() == "Settings"
    assert dialog.windowModality() is Qt.WindowModality.WindowModal
    assert dialog.size().width() == 900
    assert dialog.size().height() == 600
    assert dialog.minimumWidth() == 720
    assert dialog.minimumHeight() == 480
    assert dialog.findChild(ConfigurationView) is not None
    assert dialog.findChild(SettingsNavigation) is not None


def test_host_actions_and_enabled_states(qtbot, icon_provider) -> None:
    dialog = _make_dialog(qtbot, icon_provider)

    assert dialog.primary_button is not None
    assert dialog.primary_button.text() == "OK"
    assert dialog.primary_button.isEnabled() is True
    assert dialog.cancel_button is not None
    assert dialog.cancel_button.text() == "Cancel"
    assert dialog.cancel_button.isEnabled() is True
    assert dialog.apply_button.text() == "Apply"
    assert dialog.apply_button.isEnabled() is False
    assert dialog.restore_defaults_button.text() == "Restore Defaults"
    assert dialog.restore_defaults_button.isEnabled() is False
    assert dialog.leading_button is dialog.restore_defaults_button
    assert dialog.secondary_button is dialog.apply_button
    assert dialog.apply_button.property("class") == "secondary"
    assert dialog.restore_defaults_button.property("class") == "secondary"


def test_cancel_rejects_without_request(qtbot, icon_provider) -> None:
    dialog = _make_dialog(qtbot, icon_provider)
    dialog.show()
    cancel = dialog.cancel_button
    assert cancel is not None

    QTest.mouseClick(cancel, Qt.MouseButton.LeftButton)

    assert dialog.result() == QDialog.DialogCode.Rejected
    assert dialog.request() is None


def test_ok_accepts_with_placeholder_request(qtbot, icon_provider) -> None:
    dialog = _make_dialog(qtbot, icon_provider)
    dialog.show()
    primary = dialog.primary_button
    assert primary is not None

    QTest.mouseClick(primary, Qt.MouseButton.LeftButton)

    assert dialog.result() == QDialog.DialogCode.Accepted
    assert dialog.request() == SettingsRequest()


def test_apply_does_not_close_or_accept(qtbot, icon_provider) -> None:
    dialog = _make_dialog(qtbot, icon_provider)
    dialog.show()

    QTest.mouseClick(dialog.apply_button, Qt.MouseButton.LeftButton)

    assert dialog.result() != QDialog.DialogCode.Accepted
    assert dialog.request() is None
    assert dialog.isVisible() is True


def test_search_escape_clears_query_without_rejecting_dialog(qtbot, icon_provider) -> None:
    dialog = _make_dialog(qtbot, icon_provider)
    dialog.show()
    dialog.configuration_view.select_page("processing")
    search = dialog.findChild(SearchField)
    assert search is not None
    input_field = search.findChild(QLineEdit)
    assert input_field is not None
    search.set_text("GPU")
    rejected: list[bool] = []
    dialog.rejected.connect(lambda: rejected.append(True))

    QTest.keyClick(input_field, Qt.Key.Key_Escape)

    assert search.text() == ""
    assert rejected == []
    assert dialog.isVisible() is True


def test_language_change_retranslates_host_texts(qtbot, icon_provider, monkeypatch) -> None:
    dialog = _make_dialog(qtbot, icon_provider)

    def fake_tr(key: str, source_text: str, **params: object) -> str:
        del key, params
        return f"T:{source_text}"

    monkeypatch.setattr(preferences_module, "tr", fake_tr)
    dialog.changeEvent(QEvent(QEvent.Type.LanguageChange))

    assert dialog.windowTitle() == "T:Settings"
    assert dialog.accessibleName() == "T:Settings"
    assert dialog.primary_button is not None
    assert dialog.primary_button.text() == "T:OK"
    assert dialog.cancel_button is not None
    assert dialog.cancel_button.text() == "T:Cancel"
    assert dialog.apply_button.text() == "T:Apply"
    assert dialog.apply_button.accessibleName() == "T:Apply"
    assert dialog.restore_defaults_button.text() == "T:Restore Defaults"
    assert dialog.restore_defaults_button.accessibleName() == "T:Restore Defaults"
    assert dialog.configuration_view.current_page_id() == "general"
