"""Workspace-hosted Settings Editor."""

from __future__ import annotations

import contextlib
import logging

from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from cranioz.application.configuration.context import ConfigurationContext
from cranioz.application.configuration.errors import ConfigurationError
from cranioz.application.configuration.manager import ConfigurationManager
from cranioz.config.schema import ConfigurationScope
from cranioz.editors.builtin.settings.constants import (
    CONFIGURATION_CONTEXT_EXTRA,
    CONFIGURATION_MANAGER_EXTRA,
    MODULE_REGISTRY_EXTRA,
    SETTINGS_EDITOR_ID,
)
from cranioz.editors.core.editor.base_editor import Editor
from cranioz.editors.core.editor.editor_context import EditorContext
from cranioz.infrastructure.i18n import tr
from cranioz.modules.core.registry import ModuleRegistry
from cranioz.ui.settings.catalog import editable_scope
from cranioz.ui.settings.configuration_view import ConfigurationView
from cranioz.ui.settings.controls import scope_label

_logger = logging.getLogger(__name__)


class SettingsEditor(Editor):
    """Embedded host for the shared configuration view."""

    def __init__(
        self,
        editor_id: str = SETTINGS_EDITOR_ID,
        title: str = "Settings",
    ) -> None:
        super().__init__(editor_id=editor_id, title=title)
        self._context: EditorContext | None = None
        self._configuration_manager: ConfigurationManager | None = None
        self._configuration_context: ConfigurationContext | None = None
        self._module_registry: ModuleRegistry | None = None
        self._content: QFrame | None = None
        self._view: ConfigurationView | None = None
        self._apply_button: QPushButton | None = None
        self._revert_button: QPushButton | None = None
        self._restore_button: QPushButton | None = None
        self._validation_label: QLabel | None = None

    def initialize(self, context: EditorContext) -> None:
        self._context = context
        manager = context.extras.get(CONFIGURATION_MANAGER_EXTRA)
        base_context = context.extras.get(CONFIGURATION_CONTEXT_EXTRA)
        module_registry = context.extras.get(MODULE_REGISTRY_EXTRA)
        if not isinstance(manager, ConfigurationManager):
            _logger.warning("SettingsEditor ignored invalid configuration_manager extra")
            return
        if not isinstance(base_context, ConfigurationContext):
            _logger.warning("SettingsEditor ignored invalid configuration_context extra")
            return
        if isinstance(module_registry, ModuleRegistry):
            self._module_registry = module_registry

        project_id = context.project_id
        if project_id is None:
            _logger.warning("SettingsEditor requires a Project context")
            return
        project_id_value = (
            project_id.value if hasattr(project_id, "value") else str(project_id)
        )

        self._configuration_manager = manager
        self._configuration_context = ConfigurationContext(
            application_id=base_context.application_id,
            project_id=project_id_value,
        )

    def activate(self) -> None:
        if self._view is not None:
            self._view.refresh_values()
            self._update_action_state()

    def deactivate(self) -> None:
        self._discard_pending()

    def dispose(self) -> None:
        self._discard_pending()
        if self._content is not None:
            self._content.setParent(None)
            self._content.deleteLater()
        self._content = None
        self._view = None
        self._module_registry = None
        self._apply_button = None
        self._revert_button = None
        self._restore_button = None
        self._validation_label = None
        super().dispose()

    def content_widget(self) -> QWidget:
        if self._content is None:
            self._content = self._build_content()
        return self._content

    def retranslate_ui(self) -> None:
        if self._view is not None:
            self._view.retranslate_ui()
        if self._apply_button is not None:
            text = tr("settings.actions.apply", "Apply")
            self._apply_button.setText(text)
            self._apply_button.setAccessibleName(text)
        if self._revert_button is not None:
            text = tr("settings.actions.revert", "Revert")
            self._revert_button.setText(text)
            self._revert_button.setAccessibleName(text)
        if self._restore_button is not None:
            text = tr("settings.actions.restore_defaults", "Restore Defaults")
            self._restore_button.setText(text)
            self._restore_button.setAccessibleName(text)
        self._update_action_state()

    def _build_content(self) -> QFrame:
        content = QFrame()
        content.setObjectName("cranioz.settings.editor")
        content.setProperty("role", "settings-editor")
        layout = QVBoxLayout(content)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        if (
            self._context is None
            or self._configuration_manager is None
            or self._configuration_context is None
            or self._context.icon_provider is None
        ):
            unavailable = QLabel(
                tr(
                    "settings.editor.unavailable",
                    "Settings are unavailable because the configuration context is missing.",
                ),
                content,
            )
            unavailable.setWordWrap(True)
            layout.addWidget(unavailable)
            return content

        self._view = ConfigurationView(
            icon_provider=self._context.icon_provider,
            configuration_manager=self._configuration_manager,
            configuration_context=self._configuration_context,
            module_registry=self._module_registry,
            parent=content,
        )
        self._view.state_changed.connect(self._update_action_state)
        layout.addWidget(self._view, 1)

        action_bar = QFrame(content)
        action_bar.setObjectName("cranioz.settings.editor.actions")
        action_bar.setProperty("role", "settings-editor-actions")
        action_layout = QHBoxLayout(action_bar)
        action_layout.setContentsMargins(12, 8, 12, 8)
        action_layout.setSpacing(8)

        self._restore_button = QPushButton(
            tr("settings.actions.restore_defaults", "Restore Defaults"),
            action_bar,
        )
        self._restore_button.setProperty("class", "secondary")
        self._restore_button.clicked.connect(self._on_restore_defaults)
        action_layout.addWidget(self._restore_button)
        action_layout.addStretch(1)

        self._validation_label = QLabel(action_bar)
        self._validation_label.setObjectName("cranioz.settings.editor.validation")
        self._validation_label.setProperty("role", "settings-editor-validation")
        self._validation_label.setWordWrap(True)
        self._validation_label.hide()
        action_layout.addWidget(self._validation_label)

        self._revert_button = QPushButton(tr("settings.actions.revert", "Revert"), action_bar)
        self._revert_button.clicked.connect(self._on_revert)
        action_layout.addWidget(self._revert_button)

        self._apply_button = QPushButton(tr("settings.actions.apply", "Apply"), action_bar)
        self._apply_button.setProperty("class", "primary")
        self._apply_button.clicked.connect(self._on_apply)
        action_layout.addWidget(self._apply_button)

        layout.addWidget(action_bar)
        self._update_action_state()
        return content

    def _update_action_state(self) -> None:
        if self._view is None:
            return
        has_errors = self._view.has_errors()
        has_pending = self._view.has_pending_changes()
        if self._apply_button is not None:
            self._apply_button.setEnabled(has_pending and not has_errors)
        if self._revert_button is not None:
            self._revert_button.setEnabled(has_pending)
        if self._restore_button is not None:
            self._restore_button.setEnabled(bool(self._view.current_page_setting_ids()))
        if self._validation_label is not None:
            if has_errors:
                self._validation_label.setText(
                    tr(
                        "settings.messages.fix_errors",
                        "Fix the invalid settings before continuing.",
                    )
                )
                self._validation_label.show()
            else:
                self._validation_label.clear()
                self._validation_label.hide()

    def _commit_pending(self) -> bool:
        if (
            self._view is None
            or self._configuration_manager is None
            or self._configuration_context is None
        ):
            return False
        if self._view.has_errors():
            QMessageBox.warning(
                self._content,
                tr("settings.messages.invalid_title", "Invalid settings"),
                tr(
                    "settings.messages.fix_errors",
                    "Fix the invalid settings before continuing.",
                ),
            )
            return False
        try:
            self._configuration_manager.commit(self._configuration_context)
        except ConfigurationError as exc:
            QMessageBox.warning(
                self._content,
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

    def _on_apply(self) -> None:
        self._commit_pending()

    def _on_revert(self) -> None:
        if self._configuration_manager is None or self._configuration_context is None:
            return
        try:
            self._configuration_manager.discard_pending(self._configuration_context)
        except ConfigurationError as exc:
            QMessageBox.warning(
                self._content,
                tr("settings.messages.revert_failed_title", "Could not revert settings"),
                tr(
                    "settings.messages.revert_failed",
                    "The pending settings could not be reverted: {detail}",
                    detail=exc,
                ),
            )
            return
        if self._view is not None:
            self._view.refresh_values()
            self._update_action_state()

    def _on_restore_defaults(self) -> None:
        if (
            self._view is None
            or self._configuration_manager is None
            or self._configuration_context is None
        ):
            return
        setting_ids = self._view.current_page_setting_ids()
        grouped: dict[ConfigurationScope, list[str]] = {}
        for setting_id in setting_ids:
            try:
                definition = self._configuration_manager.get_definition(setting_id)
            except ConfigurationError:
                continue
            scope = editable_scope(definition, self._configuration_context)
            if scope is not None:
                grouped.setdefault(scope, []).append(setting_id)
        if not grouped:
            return

        scopes = ", ".join(
            scope_label(scope, machine_local=False)
            for scope in sorted(grouped, key=lambda candidate: candidate.value)
        )
        answer = QMessageBox.question(
            self._content,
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
                self._configuration_manager.restore_defaults(
                    ids,
                    scope=scope,
                    context=self._configuration_context,
                )
        except ConfigurationError as exc:
            QMessageBox.warning(
                self._content,
                tr("settings.messages.restore_failed_title", "Could not restore defaults"),
                tr(
                    "settings.messages.restore_failed",
                    "The defaults could not be restored: {detail}",
                    detail=exc,
                ),
            )
            return
        self._view.refresh_values()
        self._update_action_state()

    def _discard_pending(self) -> None:
        if self._configuration_manager is None or self._configuration_context is None:
            return
        with contextlib.suppress(ConfigurationError):
            self._configuration_manager.discard_pending(self._configuration_context)
