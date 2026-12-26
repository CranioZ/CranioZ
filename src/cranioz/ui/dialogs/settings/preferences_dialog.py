"""Preferences Window host for the shared settings view."""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QPushButton, QWidget

from cranioz.infrastructure.i18n import tr
from cranioz.ui.dialogs.base.base_dialog import BaseDialog
from cranioz.ui.icons.provider import IconProvider
from cranioz.ui.settings.configuration_view import ConfigurationView
from cranioz.ui.settings.descriptors import SettingsGroupDescriptor


@dataclass(frozen=True)
class SettingsRequest:
    """Placeholder request for the structural Preferences Window.

    No configuration values are collected or committed yet.
    """


class SettingsDialog(BaseDialog[SettingsRequest]):
    """Standalone modal Preferences Window hosting ``ConfigurationView``.

    The dialog owns the window shell and host actions only. Navigation,
    search, and page rendering belong to the shared view and are reused by
    the future Workspace Settings Editor.
    """

    def __init__(
        self,
        *,
        icon_provider: IconProvider,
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

        self._view = ConfigurationView(
            icon_provider=icon_provider,
            groups=groups,
            parent=self,
        )
        self.set_content(self._view)

        self._restore_button = self.add_leading_action(
            tr("settings.actions.restore_defaults", "Restore Defaults")
        )
        self._restore_button.setEnabled(False)

        self._apply_button = self.add_secondary_action(tr("settings.actions.apply", "Apply"))
        self._apply_button.setEnabled(False)

        self.add_cancel_action(tr("settings.actions.cancel", "Cancel"))
        self.set_primary_action(tr("settings.actions.ok", "OK"))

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
        return SettingsRequest()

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

    @staticmethod
    def _settings_window_icon(icon_provider: IconProvider) -> QIcon | None:
        icon = icon_provider.icon("settings")
        return None if icon.isNull() else icon
