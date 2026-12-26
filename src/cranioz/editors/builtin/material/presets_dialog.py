"""Floating window that hosts the Material presets browser."""

from __future__ import annotations

from PySide6.QtCore import QPoint, Qt, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from cranioz.editors.builtin.material.browser import MaterialLibraryBrowser
from cranioz.infrastructure.i18n.translation_service import TranslationService
from cranioz.ui.dialogs.base import BaseDialog
from cranioz.ui.icons.provider import IconProvider
from cranioz.ui.icons.state import IconState


class MaterialPresetsDialog(BaseDialog[None]):
    """Non-modal Material presets window owned by the Material Editor."""

    selection_changed = Signal(object)
    create_requested = Signal()
    duplicate_requested = Signal(str)
    delete_requested = Signal(str)

    def __init__(
        self,
        *,
        translation_service: TranslationService | None = None,
        icon_provider: IconProvider | None = None,
        parent: QWidget | None = None,
    ) -> None:
        self._translation_service = translation_service
        title = self._tr("browser.window_title", "Material presets")
        close_icon = self._window_control_icon(icon_provider, "dialog.close")
        expand_icon = self._window_control_icon(icon_provider, "dialog.expand")
        super().__init__(
            title,
            parent=parent,
            window_modality=Qt.WindowModality.NonModal,
            in_window_header=True,
            close_icon=close_icon,
            expand_icon=expand_icon,
        )
        self.setObjectName("material_editor.presets_dialog")
        self.setMinimumSize(380, 360)
        self.resize(520, 640)

        container = QWidget(self)
        container.setObjectName("material_editor.presets_dialog.content")
        layout = QVBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        self._browser = MaterialLibraryBrowser(
            translation_service=translation_service,
            icon_provider=icon_provider,
            parent=container,
        )
        self._browser.selection_changed.connect(self.selection_changed.emit)
        self._browser.create_requested.connect(self.create_requested.emit)
        self._browser.duplicate_requested.connect(self.duplicate_requested.emit)
        self._browser.delete_requested.connect(self.delete_requested.emit)
        layout.addWidget(self._browser, 1)

        self._status_label = QLabel(container)
        self._status_label.setObjectName("material_editor.presets_dialog.status")
        self._status_label.setWordWrap(True)
        self._status_label.hide()
        layout.addWidget(self._status_label)

        self.set_content(container)

    @property
    def browser(self) -> MaterialLibraryBrowser:
        """Return the presets browser hosted by this window."""
        return self._browser

    def show_beside(self, anchor: QWidget) -> None:
        """Show, raise, and focus the window near its owning editor."""
        if not self.isVisible():
            self._position_near(anchor)
        self.show()
        self.raise_()
        self.activateWindow()

    def show_status(self, message: str, *, error: bool = False) -> None:
        """Show a status or validation message inside the presets window."""
        self._status_label.setText(message)
        self._status_label.setVisible(bool(message))
        self._status_label.setProperty(
            "class",
            "feedback_error" if error else "feedback_success",
        )
        self._status_label.style().unpolish(self._status_label)
        self._status_label.style().polish(self._status_label)

    def clear_status(self) -> None:
        """Clear the presets-window status message."""
        self._status_label.clear()
        self._status_label.hide()

    def _position_near(self, anchor: QWidget) -> None:
        available = anchor.screen().availableGeometry()
        width = min(self.width(), max(380, available.width() - 16))
        height = min(self.height(), max(360, available.height() - 16))
        self.resize(width, height)

        top_right = anchor.mapToGlobal(QPoint(anchor.width(), 0))
        x = min(top_right.x() + 8, available.right() - width + 1)
        x = max(available.left() + 8, x)
        y = min(top_right.y(), available.bottom() - height + 1)
        y = max(available.top() + 8, y)
        self.move(x, y)

    @staticmethod
    def _window_control_icon(
        icon_provider: IconProvider | None,
        icon_name: str,
    ) -> QIcon | None:
        if icon_provider is None:
            return None
        return icon_provider.icon(
            icon_name,
            size=16,
            state=IconState.DEFAULT,
        )

    def _tr(self, key: str, source: str) -> str:
        if self._translation_service is None:
            return source
        return self._translation_service.tr(f"material_editor.{key}", source)
