"""AreaWidget."""

from __future__ import annotations

import logging
from collections.abc import Callable

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QColor, QPalette, QResizeEvent
from PySide6.QtWidgets import (
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from cranioz.ui.icons.provider import IconProvider
from cranioz.ui.theme.service import ThemeService
from cranioz.ui.tools.registry.tool_registry import ToolRegistry
from cranioz.ui.workspace.areas.area import Area
from cranioz.ui.workspace.areas.area_layout_renderer import AreaLayoutRenderer
from cranioz.ui.workspace.areas.editor_stack import EditorStack
from cranioz.ui.workspace.areas.placement import Placement

_logger = logging.getLogger(__name__)


class AreaWidget(QWidget):
    """Qt widget that materializes a single Area."""

    active_editor_changed = Signal(str, str)
    editor_close_requested = Signal(str, str)
    editor_add_requested = Signal(str)

    def __init__(
        self,
        area: Area,
        tool_registry: ToolRegistry,
        theme_service: ThemeService,
        *,
        icon_provider: IconProvider,
        debug_colors: bool = False,
        attach_handler: Callable[[str], None] | None = None,
        detach_handler: Callable[[str, str], None] | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._icon_provider = icon_provider
        self._area = area
        self._debug_colors = debug_colors
        self._content_widgets: dict[str, QWidget] = {}
        self._attach_handler = attach_handler
        self._detach_handler = detach_handler
        self._plus_button: QPushButton | None = None

        self._area_layout_renderer = AreaLayoutRenderer(
            icon_provider=icon_provider,
            close_handler=self._make_close_handler(detach_handler, area.area_id),
        )

        self.setObjectName(f"area_widget.{area.area_id}")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setProperty("area_placement", self._area.placement.value)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.style().unpolish(self)
        self.style().polish(self)

        self._root_layout = QVBoxLayout(self)
        self._root_layout.setContentsMargins(0, 0, 0, 0)
        self._root_layout.setSpacing(0)

        if debug_colors:
            self._apply_debug_background()

        self._build_plus_overlay()
        self.refresh()

    # ----- Public API -----------------------------------------------
    @property
    def area_id(self) -> str:
        return self._area.area_id

    def area_placement(self) -> Placement:
        return self._area.placement

    def area(self) -> Area:
        return self._area

    def set_attach_handler(self, handler: Callable[[str], None] | None) -> None:
        """Set or update the attach handler after construction."""
        self._attach_handler = handler
        if handler is not None and self._plus_button is None:
            self._build_plus_overlay()
        elif handler is None and self._plus_button is not None:
            self._plus_button.deleteLater()
            self._plus_button = None

    def set_detach_handler(self, handler: Callable[[str, str], None] | None) -> None:
        """Set or update the detach handler after construction."""
        self._detach_handler = handler
        self._area_layout_renderer._close_handler = self._make_close_handler(
            handler, self._area.area_id
        )
        self.refresh()

    def refresh(self) -> None:
        if not self._area.visible:
            return
        self._clear_layout()
        if self._area.is_empty():
            self._root_layout.addWidget(self._build_empty_placeholder())
            self.style().unpolish(self)
            self.style().polish(self)
            self._position_plus_overlay()
            return

        if self._debug_colors:
            debug_label = QLabel(f"[{self._area.area_id}]")
            debug_label.setStyleSheet(
                "QLabel { background: rgba(255,255,255,200); font-weight: bold; padding: 2px; }"
            )
            self._root_layout.addWidget(debug_label)

        content = self._area_layout_renderer.render(self._area, self._content_widgets)
        self._root_layout.addWidget(content)
        QTimer.singleShot(0, self._force_vtk_render)
        QTimer.singleShot(100, self._force_vtk_render)
        self.style().unpolish(self)
        self.style().polish(self)
        self._position_plus_overlay()

    def set_attach_enabled(self, enabled: bool) -> None:
        if self._plus_button is not None:
            self._plus_button.setVisible(enabled and self._area.visible)
            self._position_plus_overlay()

    # ----- Qt events ------------------------------------------------
    def resizeEvent(self, event: QResizeEvent) -> None:  # noqa: N802
        super().resizeEvent(event)
        self._position_plus_overlay()

    # ----- Plus overlay ---------------------------------------------
    def _build_plus_overlay(self) -> None:
        if self._attach_handler is None:
            return
        button = QPushButton(self)
        button.setObjectName(f"area_widget.{self._area.area_id}.plus")
        button.setAccessibleName("Add editor")
        button.setToolTip("Add editor")
        button.setFixedSize(24, 24)
        try:
            button.setIcon(self._icon_provider.icon("plus"))
        except Exception:
            button.setText("+")
        button.clicked.connect(self._on_plus_clicked)
        button.hide()
        self._plus_button = button
        self._position_plus_overlay()

    def _on_plus_clicked(self) -> None:
        self.editor_add_requested.emit(self._area.area_id)
        if self._attach_handler is not None:
            self._attach_handler(self._area.area_id)

    def _position_plus_overlay(self) -> None:
        if self._plus_button is None:
            return
        margin = 6
        size = self._plus_button.size()
        self._plus_button.move(self.width() - size.width() - margin, margin)
        self._plus_button.raise_()

    # ----- Content build / teardown ---------------------------------
    def _build_empty_placeholder(self) -> QWidget:
        label = QLabel(f"{self._area.title} (empty)")
        label.setObjectName(f"area_widget.{self._area.area_id}.placeholder")
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        return label

    def _clear_layout(self) -> None:
        stack = self._content_widgets.pop("__editor_stack__", None)
        if isinstance(stack, EditorStack):
            try:
                stack.dispose()
            except Exception:
                _logger.exception("EditorStack.dispose() failed in AreaWidget")
        for editor in self._area.editors():
            content = self._content_widgets.pop(editor.editor_id, None)
            if content is None:
                continue
            try:
                content.setParent(None)
            except RuntimeError:
                _logger.exception(
                    "content_widget for %r was already deleted; skipping detach",
                    editor.editor_id,
                )
        while self._root_layout.count():
            item = self._root_layout.takeAt(0)
            widget = item.widget() if item is not None else None
            if widget is not None:
                widget.setParent(None)
                widget.deleteLater()

    # ----- Rendering helpers ----------------------------------------
    def _force_vtk_render(self) -> None:
        for child in self.findChildren(QWidget):
            render_window = getattr(child, "GetRenderWindow", None)
            if render_window is None:
                continue
            try:
                rw = render_window()
                if rw is not None:
                    rw.Render()
            except Exception:
                _logger.exception("VTK first-frame render failed for %r", child)

    def _apply_debug_background(self) -> None:
        palette = {
            Placement.LEFT: "#dbe9f4",
            Placement.CENTRAL: "#dff0d8",
            Placement.RIGHT: "#fcf3cf",
            Placement.BOTTOM: "#e8daef",
        }
        color = palette.get(self._area.placement)
        if color is None:
            return
        qcolor = QColor(color)
        pal = self.palette()
        pal.setColor(QPalette.ColorRole.Window, qcolor)
        self.setPalette(pal)
        self.setAutoFillBackground(True)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(f"QWidget#{self.objectName()} {{ background-color: {color}; }}")

    @staticmethod
    def _make_close_handler(
        detach_handler: Callable[[str, str], None] | None,
        area_id: str,
    ) -> Callable[[str], None] | None:
        """Adapt detach_handler(area_id, editor_id) to close_handler(editor_id)."""
        if detach_handler is None:
            return None

        def _handler(editor_id: str) -> None:
            detach_handler(area_id, editor_id)

        return _handler
