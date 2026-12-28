"""Expandable section with an optional drag handle."""

from __future__ import annotations

from typing import override

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QKeyEvent, QMouseEvent
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from cranioz.ui.icons.provider import IconProvider
from cranioz.ui.icons.state import IconState
from cranioz.ui.widgets.lists.drag_handle import DragHandle


class _SectionHeader(QWidget):
    """Clickable header shared by the CollapsibleSection implementation."""

    clicked = Signal()

    def __init__(
        self,
        title: str,
        drag_handle: DragHandle,
        icon_provider: IconProvider | None,
        parent: QWidget | None = None,
        *,
        compact: bool = False,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("CraniozCollapsibleSectionHeader")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        self._drag_handle = drag_handle
        self._icon_provider = icon_provider
        self._arrow_size = 18 if compact else 16
        self._arrow = QLabel(self)
        self._arrow.setObjectName("CraniozCollapsibleSectionArrow")
        self._arrow.setFixedSize(self._arrow_size, self._arrow_size)
        self._arrow.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._title = QLabel(self)
        self._title.setObjectName("CraniozCollapsibleSectionTitle")
        self._subtitle = QLabel(self)
        self._subtitle.setObjectName("CraniozCollapsibleSectionSubtitle")
        self._subtitle.setWordWrap(True)
        self._subtitle.hide()
        self._status = QLabel(self)
        self._status.setObjectName("CraniozCollapsibleSectionStatus")
        self._status.setProperty("severity", "neutral")
        self._status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._status.hide()

        title_column = QVBoxLayout()
        title_column.setContentsMargins(0, 0, 0, 0)
        title_column.setSpacing(0)
        title_column.addWidget(self._title)
        title_column.addWidget(self._subtitle)

        self._layout = QHBoxLayout(self)
        if compact:
            self._layout.setContentsMargins(2, 0, 2, 0)
            self._layout.setSpacing(2)
        else:
            self._layout.setContentsMargins(4, 2, 4, 2)
            self._layout.setSpacing(4)
        self._layout.addWidget(self._arrow)
        self._layout.addLayout(title_column, 1)
        self._layout.addWidget(self._status)
        self._layout.addWidget(self._drag_handle)

        self.set_title(title)

    def add_header_widget(self, widget: QWidget) -> None:
        """Insert an action widget immediately before the drag handle."""
        index = self._layout.indexOf(self._drag_handle)
        self._layout.insertWidget(index, widget)

    def set_title(self, title: str) -> None:
        self._title.setText(title)
        self.setAccessibleName(title or self.tr("Section"))

    @property
    def subtitle(self) -> str:
        return self._subtitle.text()

    def set_subtitle(self, subtitle: str) -> None:
        text = subtitle.strip()
        self._subtitle.setText(text)
        self._subtitle.setVisible(bool(text))

    @property
    def status(self) -> str:
        return self._status.text()

    def set_status(self, status: str, severity: str = "neutral") -> None:
        text = status.strip()
        self._status.setText(text)
        self._status.setProperty("severity", severity)
        self._status.setVisible(bool(text))
        style = self._status.style()
        style.unpolish(self._status)
        style.polish(self._status)
        self._status.update()

    def set_expanded(self, expanded: bool) -> None:
        self._set_arrow_icon(expanded)
        self.setAccessibleDescription(self.tr("Expanded") if expanded else self.tr("Collapsed"))

    def _set_arrow_icon(self, expanded: bool) -> None:
        if self._icon_provider is not None:
            icon_name = "arrow_drop_down" if expanded else "arrow_right"
            icon = self._icon_provider.icon(
                icon_name,
                size=self._arrow_size,
                state=IconState.DEFAULT,
            )
            if not icon.isNull():
                self._arrow.clear()
                self._arrow.setPixmap(icon.pixmap(self._arrow_size, self._arrow_size))
                return
        self._arrow.clear()
        self._arrow.setText("▼" if expanded else "▶")

    @override
    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self.rect().contains(
            event.position().toPoint()
        ):
            self.clicked.emit()
        super().mouseReleaseEvent(event)

    @override
    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() in (Qt.Key.Key_Space, Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.clicked.emit()
            event.accept()
            return
        super().keyPressEvent(event)


class CollapsibleSection(QFrame):
    """Reusable section with a clickable header and expandable body.

    ``compact`` reduces intrinsic spacing without changing the widget hierarchy.

    Signals:
        expanded_changed(bool): emitted when the expanded state changes.
        drag_started: forwarded from the optional right-side drag handle.
    """

    expanded_changed = Signal(bool)
    drag_started = Signal()

    def __init__(
        self,
        title: str = "",
        expanded: bool = True,
        draggable: bool = False,
        icon_provider: IconProvider | None = None,
        parent: QWidget | None = None,
        *,
        subtitle: str = "",
        compact: bool = False,
    ) -> None:
        super().__init__(parent)
        self.setProperty("class", "card")
        self.setProperty("variant", "collapsible-section")
        self.setProperty("density", "compact" if compact else "regular")

        self._expanded = bool(expanded)
        self._draggable = bool(draggable)
        self._drag_handle = DragHandle(icon_provider, self)
        if compact:
            self._drag_handle.setFixedSize(18, 18)
            self._drag_handle.setIconSize(QSize(14, 14))
        self._header = _SectionHeader(
            title,
            self._drag_handle,
            icon_provider,
            self,
            compact=compact,
        )
        self._header.set_subtitle(subtitle)

        self._body_container = QWidget(self)
        self._body_container.setObjectName("CraniozCollapsibleSectionBody")
        self._body_layout = QVBoxLayout(self._body_container)
        if compact:
            self._body_layout.setContentsMargins(0, 1, 0, 1)
            self._body_layout.setSpacing(0)
        else:
            self._body_layout.setContentsMargins(4, 4, 4, 4)
            self._body_layout.setSpacing(4)
        self._body_widget: QWidget | None = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self._header)
        layout.addWidget(self._body_container)

        self._drag_handle.setVisible(self._draggable)
        self._drag_handle.drag_started.connect(self.drag_started.emit)
        self._header.clicked.connect(self.toggle)
        self._apply_expanded()
        self.setAccessibleName(title or self.tr("Section"))

    @property
    def title(self) -> str:
        return self._header.accessibleName()

    def set_title(self, title: str) -> None:
        self._header.set_title(title)
        self.setAccessibleName(title or self.tr("Section"))

    @property
    def subtitle(self) -> str:
        return self._header.subtitle

    def set_subtitle(self, subtitle: str) -> None:
        self._header.set_subtitle(subtitle)

    @property
    def status(self) -> str:
        return self._header.status

    def set_status(self, status: str, severity: str = "neutral") -> None:
        self._header.set_status(status, severity)

    @property
    def expanded(self) -> bool:
        return self._expanded

    def set_expanded(self, expanded: bool) -> None:
        if self._expanded == expanded:
            return
        self._expanded = expanded
        self._apply_expanded()
        self.expanded_changed.emit(expanded)

    def toggle(self) -> None:
        self.set_expanded(not self._expanded)

    @property
    def draggable(self) -> bool:
        return self._draggable

    def set_draggable(self, draggable: bool) -> None:
        self._draggable = draggable
        self._drag_handle.setVisible(draggable)

    def add_header_widget(self, widget: QWidget) -> None:
        """Insert an action widget into the header before the drag handle."""
        self._header.add_header_widget(widget)

    @property
    def header_widget(self) -> QWidget:
        return self._header

    @property
    def body_widget(self) -> QWidget | None:
        return self._body_widget

    def set_body_widget(self, widget: QWidget | None) -> None:
        if widget is self._body_widget:
            return
        if self._body_widget is not None:
            self._body_layout.removeWidget(self._body_widget)
            self._body_widget.hide()
            self._body_widget.setParent(None)
        self._body_widget = widget
        if widget is not None:
            self._body_layout.addWidget(widget)
            widget.show()

    def _apply_expanded(self) -> None:
        self._header.set_expanded(self._expanded)
        self._body_container.setVisible(self._expanded)
