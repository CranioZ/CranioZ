"""Reusable filter for double-clicks on empty widget space."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import QEvent, QObject, QPoint, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QWidget

EmptyAreaPredicate = Callable[[QWidget, QPoint], bool]


class EmptyAreaDoubleClickFilter(QObject):
    """Invoke a callback for left double-clicks on designated empty space."""

    def __init__(
        self,
        *,
        callback: Callable[[], None],
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self._callback = callback
        self._empty_predicates: dict[QWidget, EmptyAreaPredicate] = {}

    def watch(
        self,
        widget: QWidget,
        *,
        is_empty: EmptyAreaPredicate | None = None,
    ) -> None:
        """Watch a widget, optionally defining which local positions are empty."""
        self._empty_predicates[widget] = is_empty or (lambda _widget, _position: True)
        widget.installEventFilter(self)

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # noqa: N802
        if getattr(self, "_debug", False):
            print(
                "FILTER-DEBUG",
                watched.objectName() if hasattr(watched, "objectName") else type(watched),
                event.type(),
                isinstance(event, QMouseEvent),
                getattr(event, "button", lambda: None)(),
            )
        if (
            event.type() != QEvent.Type.MouseButtonDblClick
            or not isinstance(event, QMouseEvent)
            or event.button() != Qt.MouseButton.LeftButton
            or not isinstance(watched, QWidget)
        ):
            return super().eventFilter(watched, event)

        watched_widget: QWidget = watched
        predicate = self._empty_predicates.get(watched_widget)
        if predicate is None or not predicate(watched_widget, event.position().toPoint()):
            return super().eventFilter(watched, event)

        self._callback()
        event.accept()
        return True
