"""Preferences Window host for the shared settings view."""

from __future__ import annotations

import logging
from dataclasses import dataclass

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QMessageBox, QPushButton, QWidget

from cranioz.application.configuration.context import ConfigurationContext
from cranioz.application.configuration.errors import ConfigurationError
from cranioz.application.configuration.manager import ConfigurationManager
from cranioz.config.schema import ConfigurationScope
from cranioz.infrastructure.i18n import tr
from cranioz.ui.dialogs.base.base_dialog import BaseDialog
from cranioz.ui.icons.provider import IconProvider
from cranioz.ui.settings.catalog import editable_scope
from cranioz.ui.settings.configuration_view import ConfigurationView
from cranioz.ui.settings.controls import scope_label
from cranioz.ui.settings.descriptors import SettingsGroupDescriptor

_logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class SettingsRequest:
    """Request produced after the Preferences Window commits pending changes."""


class SettingsDialog(BaseDialog[SettingsRequest]):
    """Standalone modal Preferences Window hosting ``ConfigurationView``.

    The dialog owns the window shell, transaction actions, and Restore
    Defaults confirmation only. Navigation, search, controls, and page
    rendering belong to the shared view. All configuration reads, validation,
    pending changes, commits, and restores go through ``ConfigurationManager``.
    """

    def __init__(
        self,
        *,
        icon_provider: IconProvider,
        configuration_manager: ConfigurationManager,
        configuration_context: ConfigurationContext,
        groups: tuple[SettingsGroupDescriptor, ...] | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(
            tr("settings.window.title", "Settings"),
            parent=parent,
            window_icon=self._settings_window_icon(icon_provider),
        )
        self.resize(900, 600)
        self.setMinimumSize(720, 480)

        self._icon_provider = icon_provider
        self._manager = configuration_manager
        self._context = configuration_context

        self._view = ConfigurationView(
            icon_provider=icon_provider,
            configuration_manager=configuration_manager,
            configuration_context=configuration_context,
            groups=groups,
            parent=self,
        )
        self.set_content(self._view)

        self._restore_button = self.add_leading_action(
            tr("settings.actions.restore_defaults", "Restore Defaults")
        )
        self._restore_button.clicked.connect(self._on_restore_defaults_clicked)

        self._apply_button = self.add_secondary_action(tr("settings.actions.apply", "Apply"))
        self._apply_button.clicked.connect(self._on_apply_clicked)

        self.add_cancel_action(tr("settings.actions.cancel", "Cancel"))
        self.set_primary_action(tr("settings.actions.ok", "OK"))

        self._view.state_changed.connect(self._update_action_state)
        self._update_action_state()

    # ----- Public API -------------------------------------------------

    @property
    def configuration_view(self) -> ConfigurationView:
        return self._view

    @property
    def apply_button(self) -> QPushButton:
        return self._apply_button

    @property
    def restore_defaults_button(self) -> QPushButton:
        return self._restore_button

    # ----- BaseDialog hooks -------------------------------------------

    def _build_request(self) -> SettingsRequest | None:
        if not self._commit_pending():
            return None
        return SettingsRequest()

    def reject(self) -> None:
        try:
            self._manager.discard_pending(self._context)
        except ConfigurationError:
            _logger.exception("failed to discard pending configuration changes")
        super().reject()

    def retranslate_ui(self) -> None:
        super().retranslate_ui()
        title = tr("settings.window.title", "Settings")
        self.setWindowTitle(title)
        self.setAccessibleName(title)
        self._view.retranslate_ui()

        restore_text = tr("settings.actions.restore_defaults", "Restore Defaults")
        self._restore_button.setText(restore_text)
        self._restore_button.setAccessibleName(restore_text)

        apply_text = tr("settings.actions.apply", "Apply")
        self._apply_button.setText(apply_text)
        self._apply_button.setAccessibleName(apply_text)

        cancel_text = tr("settings.actions.cancel", "Cancel")
        if self._cancel_button is not None:
            self._cancel_button.setText(cancel_text)
            self._cancel_button.setAccessibleName(cancel_text)

        ok_text = tr("settings.actions.ok", "OK")
        if self._primary_button is not None:
            self._primary_button.setText(ok_text)
            self._primary_button.setAccessibleName(ok_text)

        self._update_action_state()

    # ----- Actions ----------------------------------------------------

    def _commit_pending(self) -> bool:
        if self._view.has_errors():
            QMessageBox.warning(
                self,
                tr("settings.messages.invalid_title", "Invalid settings"),
                tr(
                    "settings.messages.fix_errors",
                    "Fix the invalid settings before continuing.",
                ),
            )
            return False
        try:
            self._manager.commit(self._context)
        except ConfigurationError as exc:
            QMessageBox.warning(
                self,
                tr("settings.messages.commit_failed_title", "Could not save settings"),
                tr(
                    "settings.messages.commit_failed",
                    "The configuration could not be saved: {detail}",
                    detail=exc,
                ),
            )
            return False
        self._view.refresh_values()
        self._update_action_state()
        return True

    def _on_apply_clicked(self) -> None:
        self._commit_pending()

    def _on_restore_defaults_clicked(self) -> None:
        setting_ids = self._view.current_page_setting_ids()
        if not setting_ids:
            return
        grouped: dict[ConfigurationScope, list[str]] = {}
        for setting_id in setting_ids:
            try:
                definition = self._manager.get_definition(setting_id)
            except ConfigurationError:
                continue
            scope = editable_scope(definition, self._context)
            if scope is not None:
                grouped.setdefault(scope, []).append(setting_id)
        if not grouped:
            return

        scopes = ", ".join(
            scope_label(scope, machine_local=False)
            for scope in sorted(grouped, key=lambda candidate: candidate.value)
        )
        answer = QMessageBox.question(
            self,
            tr("settings.actions.restore_defaults", "Restore Defaults"),
            tr(
                "settings.restore.confirm_message",
                "Restore default values for the settings on the '{page}' page? "
                "This affects the following configuration scopes: {scopes}. "
                "Non-immediate restorations remain pending until you apply them.",
                page=self._view.current_page_title(),
                scopes=scopes,
            ),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return

        try:
            for scope, ids in sorted(grouped.items(), key=lambda item: item[0].value):
                self._manager.restore_defaults(
                    ids,
                    scope=scope,
                    context=self._context,
                )
        except ConfigurationError as exc:
            QMessageBox.warning(
                self,
                tr("settings.messages.restore_failed_title", "Could not restore defaults"),
                tr(
                    "settings.messages.restore_failed",
                    "The defaults could not be restored: {detail}",
                    detail=exc,
                ),
            )
        self._view.refresh_values()
        self._update_action_state()

    def _update_action_state(self) -> None:
        has_errors = self._view.has_errors()
        has_pending = bool(self._manager.pending_changes(self._context))
        self._apply_button.setEnabled(has_pending and not has_errors)
        self._restore_button.setEnabled(bool(self._view.current_page_setting_ids()))
        if has_errors:
            self.set_primary_action_enabled(
                False,
                tr(
                    "settings.validation.fix_errors",
                    "Fix invalid settings before continuing.",
                ),
            )
        else:
            self.set_primary_action_enabled(True)

    @staticmethod
    def _settings_window_icon(icon_provider: IconProvider) -> QIcon | None:
        icon = icon_provider.icon("settings")
        return None if icon.isNull() else icon
