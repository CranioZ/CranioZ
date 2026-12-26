"""Reusable setting editors and labeled setting fields.

Editors map a ``SettingDataType`` to a standard Qt control. ``SettingField``
wraps one editor with its label, description, scope/policy indicators, dirty
marker, and validation feedback. Neither widget accesses persistence or
validates configuration values; the ``ConfigurationView`` forwards edits to
``ConfigurationManager`` and reflects the resulting errors and pending state.
"""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from cranioz.config.schema import (
    ApplicationPolicy,
    ConfigurationScope,
    SettingDataType,
    SettingDefinition,
)
from cranioz.infrastructure.i18n import tr
from cranioz.ui.settings.descriptors import (
    SettingsItemDescriptor,
    resolve_setting_text,
)

_DEFAULT_INTEGER_MINIMUM = -999_999_999
_DEFAULT_INTEGER_MAXIMUM = 999_999_999
_DEFAULT_FLOAT_MINIMUM = -1.0e12
_DEFAULT_FLOAT_MAXIMUM = 1.0e12


def scope_label(scope: ConfigurationScope, *, machine_local: bool) -> str:
    """Return the localized scope indicator for a setting."""
    if machine_local:
        return tr("settings.badges.machine_local", "Machine-local")
    labels = {
        ConfigurationScope.APPLICATION: ("settings.badges.application", "Application"),
        ConfigurationScope.MACHINE: ("settings.badges.machine", "Machine"),
        ConfigurationScope.PROJECT: ("settings.badges.project", "Project"),
        ConfigurationScope.STUDY: ("settings.badges.study", "Study"),
    }
    key, source = labels[scope]
    return tr(key, source)


def policy_label(policy: ApplicationPolicy) -> str:
    """Return the localized policy cue for a setting."""
    labels = {
        ApplicationPolicy.PREVIEW: ("settings.badges.policy_preview", "Preview"),
        ApplicationPolicy.IMMEDIATE: ("settings.badges.policy_immediate", "Applies immediately"),
        ApplicationPolicy.DEFERRED: ("settings.badges.policy_deferred", "Deferred"),
        ApplicationPolicy.RESTART_REQUIRED: (
            "settings.badges.policy_restart_required",
            "Requires restart",
        ),
    }
    key, source = labels[policy]
    return tr(key, source)


class SettingEditor(QWidget):
    """Base wrapper around one reusable editor widget."""

    value_changed = Signal(object)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._updating = False
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(0)

    def value(self) -> Any:
        raise NotImplementedError

    def set_value(self, value: Any) -> None:
        raise NotImplementedError

    def set_accessible_name(self, name: str) -> None:
        self.setAccessibleName(name)

    def retranslate_ui(self) -> None:
        """Update any translated editor content in place."""

    def set_editing_enabled(self, enabled: bool) -> None:
        self.setEnabled(enabled)

    def _emit_value(self, value: Any) -> None:
        if not self._updating:
            self.value_changed.emit(value)


class StringSettingEditor(SettingEditor):
    """Line edit, or a non-editable combo box when choices are declared."""

    def __init__(
        self,
        descriptor: SettingsItemDescriptor,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._descriptor = descriptor
        self._combo: QComboBox | None = None
        self._line_edit: QLineEdit | None = None
        if descriptor.choices:
            combo = QComboBox(self)
            for choice in descriptor.choices:
                combo.addItem(_choice_label(choice), choice)
            combo.currentIndexChanged.connect(self._on_combo_changed)
            self._layout.addWidget(combo)
            self._combo = combo
        else:
            line_edit = QLineEdit(self)
            line_edit.textChanged.connect(self._on_text_changed)
            self._layout.addWidget(line_edit)
            self._line_edit = line_edit

    def value(self) -> str:
        if self._combo is not None:
            data = self._combo.currentData()
            return str(data) if data is not None else ""
        return self._line_edit.text() if self._line_edit is not None else ""

    def set_value(self, value: Any) -> None:
        text = value if isinstance(value, str) else str(value)
        self._updating = True
        try:
            if self._combo is not None:
                index = self._combo.findData(text)
                self._combo.setCurrentIndex(max(index, 0))
            elif self._line_edit is not None:
                self._line_edit.setText(text)
        finally:
            self._updating = False

    def set_accessible_name(self, name: str) -> None:
        if self._combo is not None:
            self._combo.setAccessibleName(name)
        elif self._line_edit is not None:
            self._line_edit.setAccessibleName(name)

    def retranslate_ui(self) -> None:
        if self._combo is not None:
            for index, choice in enumerate(self._descriptor.choices):
                self._combo.setItemText(index, _choice_label(choice))

    def _on_combo_changed(self, _index: int) -> None:
        self._emit_value(self.value())

    def _on_text_changed(self, _text: str) -> None:
        self._emit_value(self.value())


class IntegerSettingEditor(SettingEditor):
    """Spin box editor for integer settings."""

    def __init__(
        self,
        descriptor: SettingsItemDescriptor,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._spin = QSpinBox(self)
        minimum = (
            int(descriptor.minimum) if descriptor.minimum is not None else _DEFAULT_INTEGER_MINIMUM
        )
        maximum = (
            int(descriptor.maximum) if descriptor.maximum is not None else _DEFAULT_INTEGER_MAXIMUM
        )
        self._spin.setRange(minimum, max(minimum, maximum))
        self._spin.valueChanged.connect(self._on_value_changed)
        self._layout.addWidget(self._spin)

    def value(self) -> int:
        return int(self._spin.value())

    def set_value(self, value: Any) -> None:
        self._updating = True
        try:
            if isinstance(value, bool):
                value = int(value)
            self._spin.setValue(int(value))
        finally:
            self._updating = False

    def set_accessible_name(self, name: str) -> None:
        self._spin.setAccessibleName(name)

    def _on_value_changed(self, _value: int) -> None:
        self._emit_value(self.value())


class FloatSettingEditor(SettingEditor):
    """Double spin box editor for floating-point settings."""

    def __init__(
        self,
        descriptor: SettingsItemDescriptor,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._spin = QDoubleSpinBox(self)
        minimum = descriptor.minimum if descriptor.minimum is not None else _DEFAULT_FLOAT_MINIMUM
        maximum = descriptor.maximum if descriptor.maximum is not None else _DEFAULT_FLOAT_MAXIMUM
        self._spin.setDecimals(descriptor.decimals if descriptor.decimals is not None else 3)
        self._spin.setRange(minimum, max(minimum, maximum))
        self._spin.valueChanged.connect(self._on_value_changed)
        self._layout.addWidget(self._spin)

    def value(self) -> float:
        return float(self._spin.value())

    def set_value(self, value: Any) -> None:
        self._updating = True
        try:
            self._spin.setValue(float(value))
        finally:
            self._updating = False

    def set_accessible_name(self, name: str) -> None:
        self._spin.setAccessibleName(name)

    def _on_value_changed(self, _value: float) -> None:
        self._emit_value(self.value())


class BooleanSettingEditor(SettingEditor):
    """Check box editor for boolean settings."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._checkbox = QCheckBox(self)
        self._checkbox.toggled.connect(self._on_toggled)
        self._layout.addWidget(self._checkbox)
        self.retranslate_ui()

    def value(self) -> bool:
        return bool(self._checkbox.isChecked())

    def set_value(self, value: Any) -> None:
        self._updating = True
        try:
            self._checkbox.setChecked(bool(value))
        finally:
            self._updating = False

    def set_accessible_name(self, name: str) -> None:
        self._checkbox.setAccessibleName(name)

    def retranslate_ui(self) -> None:
        self._checkbox.setText(tr("settings.controls.enabled", "Enabled"))

    def _on_toggled(self, _checked: bool) -> None:
        self._emit_value(self.value())


class StringListSettingEditor(SettingEditor):
    """Multi-line editor with one string-list item per line."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._text = QPlainTextEdit(self)
        self._text.setMinimumHeight(64)
        self._text.setMaximumHeight(120)
        self._text.setTabChangesFocus(True)
        self._text.textChanged.connect(self._on_text_changed)
        self._layout.addWidget(self._text)

    def value(self) -> list[str]:
        return list(self._text.toPlainText().splitlines())

    def set_value(self, value: Any) -> None:
        items = value if isinstance(value, (list, tuple)) else []
        self._updating = True
        try:
            self._text.setPlainText("\n".join(str(item) for item in items))
        finally:
            self._updating = False

    def set_accessible_name(self, name: str) -> None:
        self._text.setAccessibleName(name)

    def _on_text_changed(self) -> None:
        self._emit_value(self.value())


def create_setting_editor(
    definition: SettingDefinition,
    descriptor: SettingsItemDescriptor,
    *,
    parent: QWidget | None = None,
) -> SettingEditor:
    """Create the reusable editor matching ``definition.data_type``."""
    if definition.data_type is SettingDataType.STRING:
        return StringSettingEditor(descriptor, parent)
    if definition.data_type is SettingDataType.INTEGER:
        return IntegerSettingEditor(descriptor, parent)
    if definition.data_type is SettingDataType.FLOAT:
        return FloatSettingEditor(descriptor, parent)
    if definition.data_type is SettingDataType.BOOLEAN:
        return BooleanSettingEditor(parent)
    if definition.data_type is SettingDataType.STRING_LIST:
        return StringListSettingEditor(parent)
    raise ValueError(f"unsupported setting data type: {definition.data_type!r}")


class SettingField(QWidget):
    """One labeled setting with editor, indicators, and validation feedback."""

    value_changed = Signal(str, object)

    def __init__(
        self,
        definition: SettingDefinition,
        descriptor: SettingsItemDescriptor,
        value: Any,
        *,
        scope: ConfigurationScope,
        dirty: bool = False,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._definition = definition
        self._descriptor = descriptor
        self._scope = scope
        self._dirty = bool(dirty)
        self.setObjectName(f"cranioz.settings.field.{definition.id}")
        self.setProperty("role", "settings-setting-field")
        self.setProperty("dirty", bool(dirty))
        self.setProperty("invalid", False)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 4, 0, 4)
        layout.setSpacing(3)

        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        header.setSpacing(6)

        self._label = QLabel(self)
        self._label.setObjectName(f"cranioz.settings.field.{definition.id}.label")
        self._label.setProperty("role", "settings-setting-label")
        self._label.setWordWrap(True)
        header.addWidget(self._label, 1)

        self._scope_badge = self._make_badge("scope", "scope")
        header.addWidget(self._scope_badge)

        self._policy_badge = self._make_badge("policy", "policy")
        header.addWidget(self._policy_badge)

        self._dirty_badge = QLabel(self)
        self._dirty_badge.setObjectName(f"cranioz.settings.field.{definition.id}.dirty")
        self._dirty_badge.setProperty("role", "settings-badge")
        self._dirty_badge.setProperty("kind", "dirty")
        self._dirty_badge.hide()
        header.addWidget(self._dirty_badge)

        layout.addLayout(header)

        self._description = QLabel(self)
        self._description.setObjectName(f"cranioz.settings.field.{definition.id}.description")
        self._description.setProperty("role", "settings-setting-description")
        self._description.setWordWrap(True)
        layout.addWidget(self._description)

        self._editor = create_setting_editor(definition, descriptor, parent=self)
        self._editor.setObjectName(f"cranioz.settings.field.{definition.id}.editor")
        self._editor.value_changed.connect(self._on_editor_changed)
        layout.addWidget(self._editor)

        self._error = QLabel(self)
        self._error.setObjectName(f"cranioz.settings.field.{definition.id}.error")
        self._error.setProperty("role", "settings-setting-error")
        self._error.setWordWrap(True)
        self._error.hide()
        layout.addWidget(self._error)

        self._editor.set_value(value)
        self.set_dirty(dirty)
        self.retranslate_ui()

    # ----- Public API -------------------------------------------------

    @property
    def setting_id(self) -> str:
        return self._definition.id

    @property
    def scope(self) -> ConfigurationScope:
        return self._scope

    @property
    def editor(self) -> SettingEditor:
        return self._editor

    @property
    def error_text(self) -> str:
        return self._error.text()

    @property
    def is_dirty(self) -> bool:
        return self._dirty

    def has_error(self) -> bool:
        return not self._error.isHidden()

    def value(self) -> Any:
        return self._editor.value()

    def set_value(self, value: Any) -> None:
        self._editor.set_value(value)

    def set_dirty(self, dirty: bool) -> None:
        self._dirty = bool(dirty)
        self.setProperty("dirty", self._dirty)
        self._dirty_badge.setVisible(self._dirty)
        self._dirty_badge.setText(tr("settings.badges.modified", "Modified"))
        self._repolish(self)

    def set_error(self, message: str | None) -> None:
        text = (message or "").strip()
        self._error.setText(text)
        self._error.setVisible(bool(text))
        self.setProperty("invalid", bool(text))
        self._repolish(self)

    def clear_error(self) -> None:
        self.set_error(None)

    def set_editing_enabled(self, enabled: bool) -> None:
        self._editor.set_editing_enabled(enabled)

    def retranslate_ui(self) -> None:
        title = resolve_setting_text(self._descriptor.title_key, self._descriptor.title)
        self._label.setText(title)
        self._editor.set_accessible_name(title)

        description = resolve_setting_text(
            self._descriptor.description_key,
            self._descriptor.description,
        )
        self._description.setText(description)
        self._description.setVisible(bool(description))

        self._scope_badge.setText(
            scope_label(self._scope, machine_local=self._definition.machine_local)
        )
        policy_visible = self._definition.application_policy is not ApplicationPolicy.IMMEDIATE
        self._policy_badge.setVisible(policy_visible)
        if policy_visible:
            self._policy_badge.setText(policy_label(self._definition.application_policy))
        self._dirty_badge.setText(tr("settings.badges.modified", "Modified"))
        self._editor.retranslate_ui()

    # ----- Internals --------------------------------------------------

    def _make_badge(self, suffix: str, kind: str) -> QLabel:
        badge = QLabel(self)
        badge.setObjectName(f"cranioz.settings.field.{self._definition.id}.{suffix}")
        badge.setProperty("role", "settings-badge")
        badge.setProperty("kind", kind)
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        return badge

    def _on_editor_changed(self, value: object) -> None:
        self.value_changed.emit(self._definition.id, value)

    @staticmethod
    def _repolish(widget: QWidget) -> None:
        style = widget.style()
        style.unpolish(widget)
        style.polish(widget)
        widget.update()


def _choice_label(choice: str) -> str:
    source = choice.replace("_", " ").capitalize()
    return tr(f"settings.choices.{choice}", source)
