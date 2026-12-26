"""Shared dialog shell.

``BaseDialog`` provides the common layout, actions, modality, result, and
accessibility behavior for CranioZ dialog windows. Concrete dialogs provide
their content and override ``_build_request()`` to return an immutable request
after the user confirms.
"""

from __future__ import annotations

from typing import Generic, TypeVar

from PySide6.QtCore import QEvent, QObject, QSize, Qt, Signal
from PySide6.QtGui import QIcon, QKeyEvent, QMouseEvent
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


class _DialogWindowHeader(QWidget):
    """Draggable header used by dialogs with in-window controls."""

    expand_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("cranioz.dialog.window_header")
        self.setProperty("class", "dialog-window-header")
        self.setFixedHeight(30)

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            window = self.window().windowHandle()
            if window is not None and window.startSystemMove():
                event.accept()
                return
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self.expand_requested.emit()
            event.accept()
            return
        super().mouseDoubleClickEvent(event)


class BaseDialog(QDialog, Generic[TRequest]):
    """Common shell for CranioZ dialogs.

    The dialog owns its content widget and standard action buttons. Concrete
    dialogs must return a request from ``_build_request()`` before acceptance.
    A rejected dialog always exposes ``None`` through ``request()``.

    Native window decoration remains the default. Dialogs that need a compact
    in-window header may opt into one shared frameless shell with drag, expand,
    and close controls. Styling is supplied by the application-wide theme.
    """

    def __init__(
        self,
        title: str,
        *,
        parent: QWidget | None = None,
        window_modality: Qt.WindowModality = Qt.WindowModality.WindowModal,
        window_icon: QIcon | None = None,
        in_window_header: bool = False,
        close_icon: QIcon | None = None,
        expand_icon: QIcon | None = None,
    ) -> None:
        super().__init__(parent)
        self._configure_window(
            title,
            window_modality,
            window_icon,
            in_window_header,
        )

        self._request: TRequest | None = None
        self._cancellable = True
        self._cancel_uses_default_text = True
        self._content_widget: QWidget | None = None
        self._primary_button: QPushButton | None = None
        self._cancel_button: QPushButton | None = None
        self._secondary_button: QPushButton | None = None
        self._leading_button: QPushButton | None = None

        self._root_layout = QVBoxLayout(self)
        if self._in_window_header:
            self._root_layout.setContentsMargins(8, 6, 8, 8)
            self._root_layout.setSpacing(8)
        else:
            self._root_layout.setContentsMargins(16, 16, 16, 16)
            self._root_layout.setSpacing(12)
        self._root_layout.setSizeConstraint(QLayout.SizeConstraint.SetMinimumSize)

        if self._in_window_header:
            self._build_window_header(
                close_icon=close_icon,
                expand_icon=expand_icon,
            )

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
        self._update_window_control_texts()

    def _configure_window(
        self,
        title: str,
        window_modality: Qt.WindowModality,
        window_icon: QIcon | None,
        in_window_header: bool,
    ) -> None:
        self.setObjectName("cranioz.dialog")
        self.setProperty("cranioz_dialog", True)
        self.setWindowTitle(title)
        self.setWindowModality(window_modality)
        self.setSizeGripEnabled(True)
        self.setAccessibleName(title)
        self._in_window_header = bool(in_window_header)
        self._window_header: _DialogWindowHeader | None = None
        self._close_button: QPushButton | None = None
        self._expand_button: QPushButton | None = None
        if self._in_window_header:
            self.setWindowFlag(Qt.WindowType.FramelessWindowHint, True)
            self.setProperty("in_window_header", True)
        if window_icon is None:
            default_icon_path = default_svg_icons_root() / "main_window" / "expand.svg"
            window_icon = QIcon(str(default_icon_path))
        self.set_window_icon(window_icon)

        if window_modality is Qt.WindowModality.NonModal:
            self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)

    def _build_window_header(
        self,
        *,
        close_icon: QIcon | None,
        expand_icon: QIcon | None,
    ) -> None:
        header = _DialogWindowHeader(self)
        self._window_header = header

        self._expand_button = self._window_control_button(
            header,
            control_id="expand",
            icon=(
                expand_icon
                if expand_icon is not None
                else self._packaged_dialog_icon("expand")
            ),
        )
        self._expand_button.clicked.connect(self._toggle_maximized)
        header.expand_requested.connect(self._toggle_maximized)

        self._close_button = self._window_control_button(
            header,
            control_id="close",
            icon=(
                close_icon
                if close_icon is not None
                else self._packaged_dialog_icon("close")
            ),
        )
        self._close_button.clicked.connect(self.reject)

        layout = QHBoxLayout(header)
        layout.setContentsMargins(2, 2, 2, 0)
        layout.setSpacing(4)
        layout.addStretch(1)
        layout.addWidget(self._expand_button)
        layout.addWidget(self._close_button)
        self._root_layout.addWidget(header)

    @staticmethod
    def _packaged_dialog_icon(name: str) -> QIcon:
        return QIcon(str(default_svg_icons_root() / "dialog" / f"{name}.svg"))

    @staticmethod
    def _window_control_button(
        parent: QWidget,
        *,
        control_id: str,
        icon: QIcon,
    ) -> QPushButton:
        button = QPushButton(parent)
        button.setObjectName(f"cranioz.dialog.{control_id}")
        button.setProperty("class", "dialog-window-control")
        button.setAutoDefault(False)
        button.setFlat(True)
        button.setIcon(icon)
        button.setIconSize(QSize(16, 16))
        return button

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

    @property
    def secondary_button(self) -> QPushButton | None:
        """Return the optional secondary action button."""
        return self._secondary_button

    @property
    def leading_button(self) -> QPushButton | None:
        """Return the optional leading action button."""
        return self._leading_button

    @property
    def window_header(self) -> QWidget | None:
        """Return the optional in-window header."""
        return self._window_header

    @property
    def close_button(self) -> QPushButton | None:
        """Return the optional in-window close button."""
        return self._close_button

    @property
    def expand_button(self) -> QPushButton | None:
        """Return the optional in-window expand button."""
        return self._expand_button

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

    def add_secondary_action(self, text: str) -> QPushButton:
        """Create or update an optional secondary action button.

        The button is placed immediately before Cancel (or before the
        primary action when Cancel has not been added yet). The caller owns
        its click behavior, enabled state, and retranslation.
        """
        if self._secondary_button is None:
            self._secondary_button = QPushButton(self)
            self._secondary_button.setObjectName("cranioz.dialog.secondary")
            self._secondary_button.setProperty("class", "secondary")
            self._secondary_button.setAutoDefault(False)
            self._secondary_button.setDefault(False)
            if self._cancel_button is not None:
                index = self._action_layout.indexOf(self._cancel_button)
                self._action_layout.insertWidget(index, self._secondary_button)
            elif self._primary_button is not None:
                index = self._action_layout.indexOf(self._primary_button)
                self._action_layout.insertWidget(index, self._secondary_button)
            else:
                self._action_layout.addWidget(self._secondary_button)

        self._secondary_button.setText(text)
        self._secondary_button.setAccessibleName(text)
        return self._secondary_button

    def add_leading_action(self, text: str) -> QPushButton:
        """Create or update an optional leading action button.

        The button is placed at the left edge of the action bar, before the
        validation label. The caller owns its click behavior, enabled state,
        and retranslation.
        """
        if self._leading_button is None:
            self._leading_button = QPushButton(self)
            self._leading_button.setObjectName("cranioz.dialog.leading")
            self._leading_button.setProperty("class", "secondary")
            self._leading_button.setAutoDefault(False)
            self._leading_button.setDefault(False)
            self._action_layout.insertWidget(0, self._leading_button)

        self._leading_button.setText(text)
        self._leading_button.setAccessibleName(text)
        return self._leading_button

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
        self._update_window_control_texts()

    def changeEvent(self, event: QEvent) -> None:  # noqa: N802
        super().changeEvent(event)
        if event.type() == QEvent.Type.LanguageChange:
            self.retranslate_ui()
        elif event.type() == QEvent.Type.WindowStateChange:
            self._update_window_control_texts()

    def _update_window_control_texts(self) -> None:
        if self._close_button is not None:
            close_text = self.tr("Close")
            self._close_button.setToolTip(close_text)
            self._close_button.setAccessibleName(close_text)
        if self._expand_button is not None:
            expand_text = (
                self.tr("Restore") if self.isMaximized() else self.tr("Expand")
            )
            self._expand_button.setToolTip(expand_text)
            self._expand_button.setAccessibleName(expand_text)

    def _toggle_maximized(self, _checked: bool = False) -> None:
        if self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()
        self._update_window_control_texts()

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
