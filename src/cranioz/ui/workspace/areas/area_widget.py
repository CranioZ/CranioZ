"""AreaWidget."""

from __future__ import annotations

import logging
from collections.abc import Callable

from PySide6.QtCore import QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import (
    QLabel,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from cranioz.ui.icons.provider import IconProvider
from cranioz.ui.theme.service import ThemeService
from cranioz.ui.tools.registry.tool_registry import ToolRegistry
from cranioz.ui.workspace.areas.area import Area
from cranioz.ui.workspace.areas.area_layout_renderer import AreaLayoutRenderer
from cranioz.ui.workspace.areas.editor_layout_spec import SplitDirection
from cranioz.ui.workspace.areas.editor_stack import EditorStack
from cranioz.ui.workspace.areas.placement import Placement

_logger = logging.getLogger(__name__)


class AreaWidget(QWidget):
    """Qt widget that materializes a single Area."""

    active_editor_changed = Signal(str, str)
    editor_close_requested = Signal(str, str)
    editor_add_requested = Signal(str)
    editor_split_requested = Signal(str, str, str)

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
        expand_handler: Callable[[str, str | None], None] | None = None,
        split_handler: Callable[[str, str, SplitDirection], None] | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._icon_provider = icon_provider
        self._area = area
        self._debug_colors = debug_colors
        self._content_widgets: dict[str, QWidget] = {}
        self._attach_handler = attach_handler
        self._detach_handler = detach_handler
        self._expand_handler = expand_handler
        self._split_handler = split_handler
        self._attach_enabled = True
        self._section_expansion_state: bool | None = (
            False if area.placement is Placement.RIGHT else None
        )

        self._area_layout_renderer = AreaLayoutRenderer(
            icon_provider=icon_provider,
            close_handler=self._on_editor_close_requested,
            add_handler=(self._on_editor_add_requested if attach_handler is not None else None),
            expand_handler=self._on_editor_expand_toggled,
            split_handler=self._on_editor_split_requested,
            theme_service=theme_service,
            section_expansion_toggle_handler=self._toggle_editor_sections_expanded,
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

        self.refresh()

    # ----- Public API -----------------------------------------------
    @property
    def area_id(self) -> str:
        return self._area.area_id

    def area_placement(self) -> Placement:
        return self._area.placement

    def area(self) -> Area:
        return self._area

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        """Allow the Area to follow the Workspace splitter ratios."""
        return QSize(0, 0)

    def set_attach_handler(self, handler: Callable[[str], None] | None) -> None:
        """Set or update the attach handler after construction."""
        self._attach_handler = handler
        self._area_layout_renderer.set_add_handler(
            self._on_editor_add_requested if handler is not None else None
        )
        self.refresh()

    def set_detach_handler(self, handler: Callable[[str, str], None] | None) -> None:
        """Set or update the detach handler after construction."""
        self._detach_handler = handler

    def refresh(self) -> None:
        if not self._area.visible:
            return
        self._clear_layout()

        if self._debug_colors:
            debug_label = QLabel(f"[{self._area.area_id}]")
            debug_label.setStyleSheet(
                "QLabel { background: rgba(255,255,255,200); font-weight: bold; padding: 2px; }"
            )
            self._root_layout.addWidget(debug_label)

        content = (
            self._area_layout_renderer.render_empty(self._area, self._content_widgets)
            if self._area.is_empty()
            else self._area_layout_renderer.render(self._area, self._content_widgets)
        )
        self._root_layout.addWidget(content)

        for stack in self.findChildren(EditorStack):
            stack.set_add_enabled(self._attach_enabled and self._attach_handler is not None)
        self._apply_editor_section_expansion()
        QTimer.singleShot(0, self._force_vtk_render)
        QTimer.singleShot(100, self._force_vtk_render)
        self.style().unpolish(self)
        self.style().polish(self)

    def set_attach_enabled(self, enabled: bool) -> None:
        self._attach_enabled = enabled
        for stack in self.findChildren(EditorStack):
            stack.set_add_enabled(enabled and self._attach_handler is not None)

    def _on_editor_add_requested(self) -> None:
        self.editor_add_requested.emit(self._area.area_id)
        if self._attach_handler is not None:
            self._attach_handler(self._area.area_id)

    def _on_editor_close_requested(self, editor_id: str) -> None:
        self.editor_close_requested.emit(self._area.area_id, editor_id)
        if self._detach_handler is not None:
            self._detach_handler(self._area.area_id, editor_id)

    def set_expand_handler(
        self,
        handler: Callable[[str, str | None], None] | None,
    ) -> None:
        """Set or update the expand handler after construction."""
        self._expand_handler = handler
        self._area_layout_renderer.set_expand_handler(self._on_editor_expand_toggled)

    def set_split_handler(
        self,
        handler: Callable[[str, str, SplitDirection], None] | None,
    ) -> None:
        self._split_handler = handler
        self._area_layout_renderer.set_split_handler(self._on_editor_split_requested)

    def _on_editor_expand_toggled(self, area_id: str, editor_id: str | None) -> None:
        if self._expand_handler is not None:
            self._expand_handler(area_id, editor_id)

    def _on_editor_split_requested(
        self,
        area_id: str,
        editor_id: str,
        direction: SplitDirection,
    ) -> None:
        self.editor_split_requested.emit(area_id, editor_id, direction.value)
        if self._split_handler is not None:
            self._split_handler(area_id, editor_id, direction)

    def _toggle_editor_sections_expanded(self) -> None:
        if self._section_expansion_state is None:
            return
        self._section_expansion_state = not self._section_expansion_state
        self._apply_editor_section_expansion()

    def _apply_editor_section_expansion(self) -> None:
        if self._section_expansion_state is None:
            return
        for stack in self.findChildren(EditorStack):
            stack.set_sections_expanded(self._section_expansion_state)

    # ----- Content build / teardown ---------------------------------
    def _clear_layout(self) -> None:
        for stack in self.findChildren(EditorStack):
            try:
                stack.detach_contents()
            except Exception:
                _logger.exception("EditorStack.detach_contents() failed in AreaWidget")
        self._content_widgets.clear()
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
