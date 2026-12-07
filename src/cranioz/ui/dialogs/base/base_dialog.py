"""Shared dialog shell.

``BaseDialog`` provides the common layout, actions, modality, result, and
accessibility behavior for CranioZ dialog windows. Concrete dialogs provide
their content and override ``_build_request()`` to return an immutable request
after the user confirms.
"""

from __future__ import annotations

from typing import Generic, TypeVar

from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtGui import QIcon, QKeyEvent
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QLayout,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from cranioz.ui.icons.svg import default_svg_icons_root

TRequest = TypeVar("TRequest")


class BaseDialog(QDialog, Generic[TRequest]):
    """Common shell for CranioZ dialogs.

    The dialog owns its content widget and standard action buttons. Concrete
    dialogs must return a request from ``_build_request()`` before acceptance.
    A rejected dialog always exposes ``None`` through ``request()``.

    The initial implementation uses native window decoration and WindowModal
    modality. Dialogs use the packaged expand icon by default, and callers may
    provide a different window icon. Styling is supplied by the application-wide
    theme.
    """

    def __init__(
        self,
        title: str,
        *,
        parent: QWidget | None = None,
        window_modality: Qt.WindowModality = Qt.WindowModality.WindowModal,
        window_icon: QIcon | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("cranioz.dialog")
        self.setWindowTitle(title)
        self.setWindowModality(window_modality)
        self.setSizeGripEnabled(True)
        self.setAccessibleName(title)
        if window_icon is None:
            default_icon_path = default_svg_icons_root() / "main_window" / "expand.svg"
            window_icon = QIcon(str(default_icon_path))
        self.set_window_icon(window_icon)

        if window_modality is Qt.WindowModality.NonModal:
            self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)

        self._request: TRequest | None = None
        self._cancellable = True
        self._cancel_uses_default_text = True
        self._content_widget: QWidget | None = None
        self._primary_button: QPushButton | None = None
        self._cancel_button: QPushButton | None = None

        self._root_layout = QVBoxLayout(self)
        self._root_layout.setContentsMargins(16, 16, 16, 16)
        self._root_layout.setSpacing(12)
        self._root_layout.setSizeConstraint(QLayout.SizeConstraint.SetMinimumSize)

        self._content_container = QWidget(self)
        self._content_container.setObjectName("cranioz.dialog.content")
        self._content_container.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding,
        )
        self._content_layout = QVBoxLayout(self._content_container)
        self._content_layout.setContentsMargins(0, 0, 0, 0)
        self._content_layout.setSpacing(0)
        self._root_layout.addWidget(self._content_container, 1)

        self._action_layout = QHBoxLayout()
        self._action_layout.setContentsMargins(0, 0, 0, 0)
        self._action_layout.setSpacing(8)

        self._validation_label = QLabel(self)
        self._validation_label.setObjectName("cranioz.dialog.validation")
        self._validation_label.setProperty("class", "feedback_error")
        self._validation_label.setWordWrap(True)
        self._validation_label.hide()
        self._action_layout.addWidget(self._validation_label, 1)
        self._action_layout.addStretch(1)
        self._root_layout.addLayout(self._action_layout)

    # ----- Content --------------------------------------------------

    def set_window_icon(self, icon: QIcon | None) -> None:
        """Set the native window icon, or clear it when ``icon`` is ``None``."""
        self.setWindowIcon(icon if icon is not None else QIcon())

    def set_content(self, widget: QWidget) -> None:
        """Set the dialog's content widget.

        The dialog takes ownership of the widget. Replacing content removes
        and schedules the previous widget for deletion.
        """
        if widget is self._content_widget:
            return
        if self._content_widget is not None:
            self._content_layout.removeWidget(self._content_widget)
            self._content_widget.setParent(None)
            self._content_widget.deleteLater()

        self._content_widget = widget
        widget.setParent(self._content_container)
        self._content_layout.addWidget(widget)

    def content_widget(self) -> QWidget | None:
        """Return the current content widget, if any."""
        return self._content_widget

    # ----- Actions --------------------------------------------------

    @property
    def primary_button(self) -> QPushButton | None:
        return self._primary_button

    @property
    def cancel_button(self) -> QPushButton | None:
        return self._cancel_button

    def add_cancel_action(self, text: str | None = None) -> QPushButton:
        """Create or update the standard cancel action."""
        if self._cancel_button is None:
            self._cancel_button = QPushButton(self)
            self._cancel_button.setObjectName("cranioz.dialog.cancel")
            self._cancel_button.setAutoDefault(False)
            self._cancel_button.clicked.connect(self.reject)
            if self._primary_button is None:
                self._action_layout.addWidget(self._cancel_button)
            else:
                index = self._action_layout.indexOf(self._primary_button)
                self._action_layout.insertWidget(index, self._cancel_button)

        self._cancel_uses_default_text = text is None
        self._cancel_button.setText(self.tr("Cancel") if text is None else text)
        self._cancel_button.setAccessibleName(self._cancel_button.text())
        return self._cancel_button

    def set_primary_action(self, text: str, *, enabled: bool = True) -> QPushButton:
        """Create or update the primary action."""
        if self._primary_button is None:
            self._primary_button = QPushButton(self)
            self._primary_button.setObjectName("cranioz.dialog.primary")
            self._primary_button.setAutoDefault(False)
            self._primary_button.setDefault(False)
            self._primary_button.installEventFilter(self)
            self._primary_button.clicked.connect(self._on_primary_clicked)
            self._action_layout.addWidget(self._primary_button)

        self._primary_button.setText(text)
        self._primary_button.setAccessibleName(text)
        self.set_primary_action_enabled(enabled)
        return self._primary_button

    def set_primary_action_enabled(
        self,
        enabled: bool,
        reason: str = "",
        *,
        show_reason: bool = True,
    ) -> None:
        """Enable the primary action and optionally explain its disabled state."""
        if self._primary_button is None:
            raise RuntimeError("set_primary_action() must be called before enabling")

        self._primary_button.setEnabled(enabled)
        self._primary_button.setAccessibleDescription(reason)
        self._primary_button.setToolTip(reason)

        if enabled or not reason or not show_reason:
            self._validation_label.clear()
            self._validation_label.hide()
            return

        self._validation_label.setText(reason)
        self._validation_label.show()

    def set_cancellable(self, cancellable: bool) -> None:
        """Allow or reject Escape-based cancellation."""
        self._cancellable = cancellable
        if self._cancel_button is not None:
            self._cancel_button.setEnabled(cancellable)

    # ----- Result and lifecycle ------------------------------------

    def request(self) -> TRequest | None:
        """Return the immutable request captured on acceptance."""
        return self._request

    def accept(self) -> None:
        """Accept only after a concrete dialog has produced a request."""
        if self._request is None:
            return
        super().accept()

    def reject(self) -> None:
        self._request = None
        super().reject()

    def _on_primary_clicked(self) -> None:
        request = self._build_request()
        if request is None:
            return
        self._request = request
        self.accept()

    def _build_request(self) -> TRequest | None:
        """Build the request to capture when the primary action is used."""
        return None

    # ----- Translation and keyboard --------------------------------

    def retranslate_ui(self) -> None:
        """Update shell-owned text after a language change."""
        if self._cancel_button is not None and self._cancel_uses_default_text:
            self._cancel_button.setText(self.tr("Cancel"))
            self._cancel_button.setAccessibleName(self._cancel_button.text())

    def changeEvent(self, event: QEvent) -> None:  # noqa: N802
        super().changeEvent(event)
        if event.type() == QEvent.Type.LanguageChange:
            self.retranslate_ui()

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802
        if event.key() == Qt.Key.Key_Escape:
            if self._cancellable:
                self.reject()
                event.accept()
            else:
                event.ignore()
            return
        super().keyPressEvent(event)

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # noqa: N802
        """Accept Enter from the primary button without a dialog default button."""
        if (
            watched is self._primary_button
            and event.type() == QEvent.Type.KeyPress
            and isinstance(event, QKeyEvent)
            and event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter)
            and self._primary_button is not None
            and self._primary_button.isEnabled()
        ):
            self._on_primary_clicked()
            event.accept()
            return True
        return super().eventFilter(watched, event)
