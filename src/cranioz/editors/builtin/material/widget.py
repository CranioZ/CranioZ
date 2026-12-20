"""Composite widget for the Material Editor."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from cranioz.domain.material.definition import MaterialDefinition
from cranioz.editors.builtin.material.inspector import MaterialDefinitionInspector
from cranioz.infrastructure.i18n.translation_service import TranslationService
from cranioz.ui.icons.provider import IconProvider


class MaterialEditorWidget(QWidget):
    """Host the Material Definition Inspector in the Editor content area."""

    apply_requested = Signal()
    revert_requested = Signal()
    open_presets_requested = Signal()

    def __init__(
        self,
        *,
        translation_service: TranslationService | None = None,
        icon_provider: IconProvider | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("material_editor.root")

        root = QVBoxLayout(self)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(6)

        self._inspector = MaterialDefinitionInspector(
            translation_service=translation_service,
            icon_provider=icon_provider,
            parent=self,
        )
        self._inspector.apply_requested.connect(self.apply_requested.emit)
        self._inspector.revert_requested.connect(self.revert_requested.emit)
        self._inspector.open_presets_requested.connect(
            self.open_presets_requested.emit
        )
        root.addWidget(self._inspector, 1)

        self._status_label = QLabel(self)
        self._status_label.setObjectName("material_editor.status")
        self._status_label.setWordWrap(True)
        self._status_label.hide()
        root.addWidget(self._status_label)

    @property
    def inspector(self) -> MaterialDefinitionInspector:
        """Return the Material Definition Inspector."""
        return self._inspector

    @property
    def has_unsaved_changes(self) -> bool:
        """Return whether the inspector contains pending edits."""
        return self._inspector.has_unsaved_changes

    @property
    def current_definition(self) -> MaterialDefinition | None:
        """Return the definition or draft loaded in the inspector."""
        return self._inspector.definition

    def show_definition(
        self,
        definition: MaterialDefinition | None,
        *,
        is_new: bool = False,
        immutable: bool | None = None,
    ) -> None:
        """Display a definition or draft in the inspector."""
        self._inspector.set_definition(
            definition,
            is_new=is_new,
            immutable=immutable,
        )

    def show_status(self, message: str, *, error: bool = False) -> None:
        """Show a status or error message."""
        self._status_label.setText(message)
        self._status_label.setVisible(bool(message))
        self._status_label.setProperty(
            "class",
            "feedback_error" if error else "feedback_success",
        )
        self._status_label.style().unpolish(self._status_label)
        self._status_label.style().polish(self._status_label)

    def clear_status(self) -> None:
        """Clear the status message."""
        self._status_label.clear()
        self._status_label.hide()
