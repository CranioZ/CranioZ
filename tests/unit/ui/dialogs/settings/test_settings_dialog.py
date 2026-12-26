"""Unit tests for the Preferences Window host (SettingsDialog)."""

from __future__ import annotations

from typing import Any

import pytest
from PySide6.QtCore import QEvent, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QComboBox, QDialog, QLabel, QLineEdit, QMessageBox
from tests.conftest import make_configuration_manager

import cranioz.ui.dialogs.settings.preferences_dialog as preferences_module
from cranioz.application.configuration.errors import ConfigurationStoreError
from cranioz.config.schema import ConfigurationScope
from cranioz.settings.preferences import (
    PROFESSIONAL_LAST_SECTION_SETTING_ID,
    THEME_MODE_SETTING_ID,
)
from cranioz.ui.dialogs.settings import SettingsDialog, SettingsRequest
from cranioz.ui.settings import ConfigurationView, SettingField, SettingsNavigation
from cranioz.ui.widgets.advanced.search_field import SearchField


def _make_dialog(qtbot, icon_provider, *, manager=None, context=None) -> SettingsDialog:
    if manager is None:
        manager, context, _ = make_configuration_manager()
    assert context is not None
    dialog = SettingsDialog(
        icon_provider=icon_provider,
        configuration_manager=manager,
        configuration_context=context,
    )
    qtbot.addWidget(dialog)
    return dialog


def _field(dialog: SettingsDialog, setting_id: str) -> SettingField:
    for field in dialog.findChildren(SettingField):
        if field.setting_id == setting_id:
            return field
    raise AssertionError(f"setting field not found: {setting_id}")


def _change_theme(dialog: SettingsDialog, mode: str) -> None:
    dialog.configuration_view.select_page("appearance")
    combo = _field(dialog, THEME_MODE_SETTING_ID).editor.findChild(QComboBox)
    assert combo is not None
    index = combo.findData(mode)
    assert index >= 0
    combo.setCurrentIndex(index)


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
    assert dialog.restore_defaults_button.isEnabled() is True
    assert dialog.leading_button is dialog.restore_defaults_button
    assert dialog.secondary_button is dialog.apply_button
    assert dialog.apply_button.property("class") == "secondary"
    assert dialog.restore_defaults_button.property("class") == "secondary"


def test_cancel_discards_pending_and_rejects(qtbot, icon_provider) -> None:
    manager, context, _ = make_configuration_manager()
    dialog = _make_dialog(
        qtbot,
        icon_provider,
        manager=manager,
        context=context,
    )
    dialog.show()
    _change_theme(dialog, "light")
    assert manager.pending_changes(context)
    assert dialog.apply_button.isEnabled() is True

    cancel = dialog.cancel_button
    assert cancel is not None
    QTest.mouseClick(cancel, Qt.MouseButton.LeftButton)

    assert dialog.result() == QDialog.DialogCode.Rejected
    assert dialog.request() is None
    assert manager.pending_changes(context) == ()
    assert manager.resolve(THEME_MODE_SETTING_ID, context=context).value == "dark"


def test_ok_commits_pending_and_accepts(qtbot, icon_provider) -> None:
    manager, context, _ = make_configuration_manager()
    dialog = _make_dialog(
        qtbot,
        icon_provider,
        manager=manager,
        context=context,
    )
    dialog.show()
    _change_theme(dialog, "light")
    primary = dialog.primary_button
    assert primary is not None

    QTest.mouseClick(primary, Qt.MouseButton.LeftButton)

    assert dialog.result() == QDialog.DialogCode.Accepted
    assert dialog.request() == SettingsRequest()
    assert manager.pending_changes(context) == ()
    assert manager.resolve(THEME_MODE_SETTING_ID, context=context).value == "light"
    assert _field(dialog, THEME_MODE_SETTING_ID).is_dirty is False


def test_apply_commits_without_closing_or_accepting(qtbot, icon_provider) -> None:
    manager, context, _ = make_configuration_manager()
    dialog = _make_dialog(
        qtbot,
        icon_provider,
        manager=manager,
        context=context,
    )
    dialog.show()
    _change_theme(dialog, "light")
    assert dialog.apply_button.isEnabled() is True

    QTest.mouseClick(dialog.apply_button, Qt.MouseButton.LeftButton)

    assert dialog.result() != QDialog.DialogCode.Accepted
    assert dialog.request() is None
    assert dialog.isVisible() is True
    assert manager.pending_changes(context) == ()
    assert manager.resolve(THEME_MODE_SETTING_ID, context=context).value == "light"
    assert dialog.apply_button.isEnabled() is False


def test_invalid_setting_blocks_ok_and_apply(qtbot, icon_provider) -> None:
    dialog = _make_dialog(qtbot, icon_provider)
    dialog.show()
    dialog.configuration_view.select_page("module_settings")
    line_edit = _field(dialog, PROFESSIONAL_LAST_SECTION_SETTING_ID).editor.findChild(QLineEdit)
    assert line_edit is not None
    line_edit.setText("")

    assert dialog.configuration_view.has_errors() is True
    assert dialog.primary_button is not None
    assert dialog.primary_button.isEnabled() is False
    assert dialog.apply_button.isEnabled() is False
    validation = dialog.findChild(QLabel, "cranioz.dialog.validation")
    assert validation is not None
    assert validation.isHidden() is False
    assert validation.text() == "Fix invalid settings before continuing."

    line_edit.setText("valid.section")
    assert dialog.primary_button.isEnabled() is True


def test_restore_defaults_confirms_and_restores_immediate(
    qtbot,
    icon_provider,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    manager, context, _ = make_configuration_manager()
    manager.set_value(
        PROFESSIONAL_LAST_SECTION_SETTING_ID,
        "demo.section",
        scope=ConfigurationScope.APPLICATION,
        context=context,
    )
    dialog = _make_dialog(
        qtbot,
        icon_provider,
        manager=manager,
        context=context,
    )
    dialog.show()
    dialog.configuration_view.select_page("module_settings")
    dialog.configuration_view.refresh_values()
    assert _field(dialog, PROFESSIONAL_LAST_SECTION_SETTING_ID).value() == "demo.section"
    calls: list[tuple[str, str]] = []

    def fake_question(
        parent: Any,
        title: str,
        text: str,
        *args: Any,
        **kwargs: Any,
    ) -> QMessageBox.StandardButton:
        del parent, args, kwargs
        calls.append((title, text))
        return QMessageBox.StandardButton.Yes

    monkeypatch.setattr(QMessageBox, "question", staticmethod(fake_question))

    QTest.mouseClick(dialog.restore_defaults_button, Qt.MouseButton.LeftButton)

    assert len(calls) == 1
    assert calls[0][0] == "Restore Defaults"
    assert "Module Settings" in calls[0][1]
    assert manager.resolve(PROFESSIONAL_LAST_SECTION_SETTING_ID, context=context).value == (
        "professional"
    )
    assert _field(dialog, PROFESSIONAL_LAST_SECTION_SETTING_ID).value() == "professional"


def test_restore_defaults_declined_keeps_value(
    qtbot,
    icon_provider,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    manager, context, _ = make_configuration_manager()
    manager.set_value(
        PROFESSIONAL_LAST_SECTION_SETTING_ID,
        "demo.section",
        scope=ConfigurationScope.APPLICATION,
        context=context,
    )
    dialog = _make_dialog(
        qtbot,
        icon_provider,
        manager=manager,
        context=context,
    )
    dialog.show()
    dialog.configuration_view.select_page("module_settings")
    dialog.configuration_view.refresh_values()

    monkeypatch.setattr(
        QMessageBox,
        "question",
        staticmethod(lambda *args, **kwargs: QMessageBox.StandardButton.No),
    )

    QTest.mouseClick(dialog.restore_defaults_button, Qt.MouseButton.LeftButton)

    assert manager.resolve(PROFESSIONAL_LAST_SECTION_SETTING_ID, context=context).value == (
        "demo.section"
    )


def test_commit_failure_shows_warning_and_keeps_dialog_open(
    qtbot,
    icon_provider,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    manager, context, _ = make_configuration_manager()
    dialog = _make_dialog(
        qtbot,
        icon_provider,
        manager=manager,
        context=context,
    )
    dialog.show()
    _change_theme(dialog, "light")
    calls: list[tuple[str, str]] = []

    def failing_commit(_context: Any) -> None:
        raise ConfigurationStoreError("disk full")

    def fake_warning(parent: Any, title: str, text: str) -> None:
        del parent
        calls.append((title, text))

    monkeypatch.setattr(manager, "commit", failing_commit)
    monkeypatch.setattr(QMessageBox, "warning", staticmethod(fake_warning))

    QTest.mouseClick(dialog.apply_button, Qt.MouseButton.LeftButton)

    assert calls == [("Could not save settings", "The configuration could not be saved: disk full")]
    assert dialog.isVisible() is True
    assert dialog.result() != QDialog.DialogCode.Accepted
    assert manager.pending_changes(context)
    assert dialog.apply_button.isEnabled() is True


def test_ok_commit_failure_does_not_accept_or_clear_pending(
    qtbot,
    icon_provider,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    manager, context, _ = make_configuration_manager()
    dialog = _make_dialog(
        qtbot,
        icon_provider,
        manager=manager,
        context=context,
    )
    dialog.show()
    _change_theme(dialog, "light")
    calls: list[tuple[str, str]] = []

    def failing_commit(_context: Any) -> None:
        raise ConfigurationStoreError("read-only store")

    def fake_warning(parent: Any, title: str, text: str) -> None:
        del parent
        calls.append((title, text))

    monkeypatch.setattr(manager, "commit", failing_commit)
    monkeypatch.setattr(QMessageBox, "warning", staticmethod(fake_warning))

    primary = dialog.primary_button
    assert primary is not None
    QTest.mouseClick(primary, Qt.MouseButton.LeftButton)

    assert calls == [
        ("Could not save settings", "The configuration could not be saved: read-only store")
    ]
    assert dialog.result() != QDialog.DialogCode.Accepted
    assert dialog.request() is None
    assert dialog.isVisible() is True
    assert manager.pending_changes(context)
    assert dialog.apply_button.isEnabled() is True


def test_restore_defaults_failure_shows_warning_and_keeps_pending_state(
    qtbot,
    icon_provider,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    manager, context, _ = make_configuration_manager()
    manager.set_value(
        PROFESSIONAL_LAST_SECTION_SETTING_ID,
        "demo.section",
        scope=ConfigurationScope.APPLICATION,
        context=context,
    )
    dialog = _make_dialog(
        qtbot,
        icon_provider,
        manager=manager,
        context=context,
    )
    dialog.show()
    dialog.configuration_view.select_page("module_settings")
    dialog.configuration_view.refresh_values()
    calls: list[tuple[str, str]] = []

    def failing_restore(
        _setting_ids: Any,
        *,
        scope: ConfigurationScope,
        context: Any,
    ) -> None:
        del scope, context
        raise ConfigurationStoreError("restore denied")

    def fake_question(
        parent: Any,
        title: str,
        text: str,
        *args: Any,
        **kwargs: Any,
    ) -> QMessageBox.StandardButton:
        del parent, title, text, args, kwargs
        return QMessageBox.StandardButton.Yes

    def fake_warning(parent: Any, title: str, text: str) -> None:
        del parent
        calls.append((title, text))

    monkeypatch.setattr(manager, "restore_defaults", failing_restore)
    monkeypatch.setattr(QMessageBox, "question", staticmethod(fake_question))
    monkeypatch.setattr(QMessageBox, "warning", staticmethod(fake_warning))

    QTest.mouseClick(dialog.restore_defaults_button, Qt.MouseButton.LeftButton)

    assert calls == [
        ("Could not restore defaults", "The defaults could not be restored: restore denied")
    ]
    assert dialog.isVisible() is True
    assert manager.resolve(PROFESSIONAL_LAST_SECTION_SETTING_ID, context=context).value == (
        "demo.section"
    )


def test_escape_discards_preview_and_rejects_dialog(
    qtbot,
    icon_provider,
) -> None:
    manager, context, _ = make_configuration_manager()
    dialog = _make_dialog(
        qtbot,
        icon_provider,
        manager=manager,
        context=context,
    )
    dialog.show()
    _change_theme(dialog, "light")
    assert manager.pending_changes(context)

    QTest.keyClick(dialog, Qt.Key.Key_Escape)

    assert dialog.result() == QDialog.DialogCode.Rejected
    assert dialog.request() is None
    assert manager.pending_changes(context) == ()
    assert manager.resolve(THEME_MODE_SETTING_ID, context=context).value == "dark"


def test_restore_defaults_disabled_when_page_has_no_editable_settings(
    qtbot,
    icon_provider,
) -> None:
    dialog = _make_dialog(
        qtbot,
        icon_provider,
    )
    dialog.show()
    dialog.configuration_view.set_catalog(())

    assert dialog.configuration_view.current_page_id() is None
    assert dialog.restore_defaults_button.isEnabled() is False


def test_search_escape_clears_query_without_rejecting_dialog(qtbot, icon_provider) -> None:
    dialog = _make_dialog(qtbot, icon_provider)
    dialog.show()
    dialog.configuration_view.select_page("module_settings")
    search = dialog.findChild(SearchField)
    assert search is not None
    input_field = search.findChild(QLineEdit)
    assert input_field is not None
    search.set_text("Professional")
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
    assert dialog.configuration_view.current_page_id() == "appearance"
