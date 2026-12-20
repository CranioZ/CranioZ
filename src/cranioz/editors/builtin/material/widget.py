"""Composite widget for the Material Editor."""

from __future__ import annotations

from collections.abc import Sequence

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QResizeEvent
from PySide6.QtWidgets import QLabel, QSplitter, QVBoxLayout, QWidget

from cranioz.domain.material.definition import MaterialDefinition
from cranioz.editors.builtin.material.browser import (
    MaterialBrowserEntry,
    MaterialLibraryBrowser,
)
from cranioz.editors.builtin.material.inspector import MaterialDefinitionInspector
from cranioz.infrastructure.i18n.translation_service import TranslationService


class MaterialEditorWidget(QWidget):
    """Compose the Material Library Browser and Definition Inspector."""

    _NARROW_WIDTH = 560
    _MIN_VERTICAL_HEIGHT = 420

    selection_changed = Signal(object)
    create_requested = Signal()
    duplicate_requested = Signal(str)
    delete_requested = Signal(str)
    apply_requested = Signal()
    revert_requested = Signal()

    def __init__(
        self,
        *,
        translation_service: TranslationService | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("material_editor.root")

        root = QVBoxLayout(self)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(6)

        self._splitter = QSplitter(Qt.Orientation.Horizontal, self)
        self._splitter.setObjectName("material_editor.splitter")
        self._splitter.setChildrenCollapsible(False)
        self._splitter.setStretchFactor(0, 1)
        self._splitter.setStretchFactor(1, 2)

        self._browser = MaterialLibraryBrowser(
            translation_service=translation_service,
            parent=self._splitter,
        )
        self._browser.setMinimumWidth(160)
        self._browser.selection_changed.connect(self.selection_changed.emit)
        self._browser.create_requested.connect(self.create_requested.emit)
        self._browser.duplicate_requested.connect(self.duplicate_requested.emit)
        self._browser.delete_requested.connect(self.delete_requested.emit)
        self._splitter.addWidget(self._browser)

        self._inspector = MaterialDefinitionInspector(
            translation_service=translation_service,
            parent=self._splitter,
        )
        self._inspector.setMinimumWidth(200)
        self._inspector.apply_requested.connect(self.apply_requested.emit)
        self._inspector.revert_requested.connect(self.revert_requested.emit)
        self._splitter.addWidget(self._inspector)
        self._splitter.setSizes([320, 640])
        root.addWidget(self._splitter, 1)

        self._status_label = QLabel(self)
        self._status_label.setObjectName("material_editor.status")
        self._status_label.setWordWrap(True)
        self._status_label.hide()
        root.addWidget(self._status_label)

    # ----- Accessors ------------------------------------------------

    @property
    def browser(self) -> MaterialLibraryBrowser:
        """Return the Material Library Browser."""
        return self._browser

    @property
    def inspector(self) -> MaterialDefinitionInspector:
        """Return the Material Definition Inspector."""
        return self._inspector

    @property
    def has_unsaved_changes(self) -> bool:
        """Return whether the inspector contains a draft or unsaved edits."""
        return self._inspector.has_unsaved_changes

    @property
    def current_definition(self) -> MaterialDefinition | None:
        """Return the definition or draft currently loaded in the inspector."""
        return self._inspector.definition

    def selected_material_id(self) -> str | None:
        """Return the material selected in the browser."""
        return self._browser.selected_material_id()

    # ----- State updates --------------------------------------------

    def set_library_available(self, available: bool, message: str = "") -> None:
        """Show or disable the library according to service availability."""
        self._browser.set_available(available)
        if not available:
            self._browser.set_entries((), selected_id=None)
            self.show_status(message, error=True)
        else:
            self.clear_status()

    def set_entries(
        self,
        entries: Sequence[MaterialBrowserEntry],
        *,
        selected_id: str | None = None,
    ) -> None:
        """Replace the entries displayed in the library browser."""
        self._browser.set_entries(entries, selected_id=selected_id)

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

    def select_material(self, material_id: str | None) -> None:
        """Select a material in the browser without emitting a signal."""
        self._browser.select_material(material_id)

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

    # ----- Qt events ------------------------------------------------

    def resizeEvent(self, event: QResizeEvent) -> None:  # noqa: N802
        super().resizeEvent(event)
        size = event.size()
        use_vertical = (
            size.width() < self._NARROW_WIDTH
            and size.height() >= self._MIN_VERTICAL_HEIGHT
        )
        orientation = (
            Qt.Orientation.Vertical if use_vertical else Qt.Orientation.Horizontal
        )
        if self._splitter.orientation() == orientation:
            return
        self._splitter.setOrientation(orientation)
        if use_vertical:
            top = max(160, size.height() // 3)
            self._splitter.setSizes([top, max(200, size.height() - top)])
        else:
            left = max(220, size.width() // 3)
            self._splitter.setSizes([left, max(280, size.width() - left)])
