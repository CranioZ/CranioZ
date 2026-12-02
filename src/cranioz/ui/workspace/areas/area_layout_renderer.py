"""AreaLayoutRenderer."""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import TYPE_CHECKING

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QSplitter, QWidget

from cranioz.editors.core.editor.base_editor import Editor
from cranioz.ui.workspace.areas.area import Area
from cranioz.ui.workspace.areas.area_layout_spec import (
    AreaLayoutSpec,
    AreaLayoutType,
)
from cranioz.ui.workspace.areas.editor_layout_spec import (
    EditorLayoutSpec,
    EditorStackOrientation,
    LayoutType,
    SplitDirection,
)
from cranioz.ui.workspace.areas.editor_stack import EditorStack

if TYPE_CHECKING:
    from cranioz.ui.icons.provider import IconProvider

_logger = logging.getLogger(__name__)


class AreaLayoutRenderer:
    """Materializes the intra-Area layout (Editors only)."""

    def __init__(
        self,
        icon_provider: IconProvider | None = None,
        close_handler: Callable[[str], None] | None = None,
        add_handler: Callable[[], None] | None = None,
    ) -> None:
        self._icon_provider = icon_provider
        self._close_handler = close_handler
        self._add_handler = add_handler

    # ----- Public API -----------------------------------------------

    def render(
        self,
        area: Area,
        content_widgets: dict[str, QWidget],
    ) -> QWidget:
        editors = area.editors()
        if not editors:
            raise ValueError("AreaLayoutRenderer.render() requires a non-empty Area.")

        layout_spec: EditorLayoutSpec | None = getattr(area, "editor_layout_spec", None)
        if layout_spec is not None:
            return self._materialize_tree(layout_spec, editors, area, content_widgets)

        spec = self._resolve_spec(area)
        return self._materialize_flat(spec, editors, area, content_widgets)

    def render_empty(
        self,
        area: Area,
        content_widgets: dict[str, QWidget],
    ) -> EditorStack:
        """Materialize the empty-Editor shell with the Tab Bar controls."""
        return self._build_editor_stack((), area, content_widgets)

    # ----- Tree materialization -------------------------------------

    def _materialize_tree(
        self,
        node: EditorLayoutSpec,
        editors: tuple[Editor, ...],
        area: Area,
        content_widgets: dict[str, QWidget],
    ) -> QWidget:
        by_id = {e.editor_id: e for e in editors}

        if node.type is LayoutType.LEAF:
            editor_id = node.editor_id
            if editor_id is None:
                raise ValueError("LEAF node has no editor_id.")
            editor = by_id.get(editor_id)
            if editor is None:
                raise ValueError(f"Editor {editor_id!r} not found in Area.")
            return self._build_editor_stack((editor,), area, content_widgets)

        if node.type is LayoutType.SPLIT:
            if node.stacked:
                return self._materialize_stack(node, by_id, area, content_widgets)
            return self._materialize_split(node, by_id, area, content_widgets)

        raise ValueError(f"Unknown EditorLayoutSpec type: {node.type!r}")

    def _materialize_split(
        self,
        node: EditorLayoutSpec,
        by_id: dict[str, Editor],
        area: Area,
        content_widgets: dict[str, QWidget],
    ) -> QSplitter:
        orientation = (
            Qt.Orientation.Horizontal
            if node.direction is SplitDirection.HORIZONTAL
            else Qt.Orientation.Vertical
        )
        splitter = QSplitter(orientation)
        splitter.setObjectName(f"area_widget.{area.area_id}.split")
        splitter.setChildrenCollapsible(False)

        for child in node.children:
            widget = self._materialize_tree(child, tuple(by_id.values()), area, content_widgets)
            splitter.addWidget(widget)

        return splitter

    def _materialize_stack(
        self,
        node: EditorLayoutSpec,
        by_id: dict[str, Editor],
        area: Area,
        content_widgets: dict[str, QWidget],
    ) -> EditorStack:
        editor_ids: list[str] = []
        for child in node.children:
            if child.type is not LayoutType.LEAF or child.editor_id is None:
                raise ValueError("Stack children must be LEAF nodes.")
            editor_ids.append(child.editor_id)

        editors = tuple(by_id[eid] for eid in editor_ids)
        orientation = node.orientation or EditorStackOrientation.BOTTOM
        return self._build_editor_stack(
            editors,
            area,
            content_widgets,
            orientation=orientation,
        )

    # ----- Flat fallback --------------------------------------------

    def _resolve_spec(self, area: Area) -> AreaLayoutSpec:
        editors = area.editors()
        if len(editors) == 1:
            return AreaLayoutSpec(
                type=AreaLayoutType.SINGLE,
                editor_ids=(editors[0].editor_id,),
            )
        return AreaLayoutSpec(
            type=AreaLayoutType.SPLIT,
            editor_ids=tuple(e.editor_id for e in editors),
        )

    def _materialize_flat(
        self,
        spec: AreaLayoutSpec,
        editors: tuple[Editor, ...],
        area: Area,
        content_widgets: dict[str, QWidget],
    ) -> QWidget:
        by_id = {e.editor_id: e for e in editors}

        if set(spec.editor_ids) != set(by_id):
            raise ValueError("AreaLayoutSpec.editor_ids does not match the Area's Editors.")

        if spec.type is AreaLayoutType.SINGLE:
            return self._build_editor_stack(
                (by_id[spec.editor_ids[0]],),
                area,
                content_widgets,
            )

        if spec.type is AreaLayoutType.SPLIT:
            return self._render_split(spec, by_id, area, content_widgets)

        raise ValueError("Flat AreaLayoutSpec of type STACK is not supported.")

    def _render_split(
        self,
        spec: AreaLayoutSpec,
        by_id: dict[str, Editor],
        area: Area,
        content_widgets: dict[str, QWidget],
    ) -> QSplitter:
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setObjectName(f"area_widget.{area.area_id}.splitter")
        splitter.setChildrenCollapsible(False)
        for editor_id in spec.editor_ids:
            splitter.addWidget(
                self._build_editor_stack(
                    (by_id[editor_id],),
                    area,
                    content_widgets,
                )
            )
        return splitter

    # ----- Editor stack ---------------------------------------------

    def _build_editor_stack(
        self,
        editors: tuple[Editor, ...],
        area: Area,
        content_widgets: dict[str, QWidget],
        *,
        orientation: EditorStackOrientation = EditorStackOrientation.BOTTOM,
    ) -> EditorStack:
        editor_ids = tuple(editor.editor_id for editor in editors)
        active_editor_id: str | None = None
        if editor_ids:
            active_editor_id = (
                area.active_editor_id if area.active_editor_id in editor_ids else editor_ids[0]
            )

        stack = EditorStack(
            editors=editors,
            orientation=orientation,
            active_editor_id=active_editor_id,
            area_id=area.area_id,
            add_enabled=self._add_handler is not None,
            icon_provider=self._icon_provider,
            empty_text=f"{area.title} (empty)",
        )
        stack.close_requested.connect(self._on_close_requested)
        stack.add_requested.connect(self._on_add_requested)

        content_widgets["__editor_stack__"] = stack
        if active_editor_id is not None:
            active_editor = editors[editor_ids.index(active_editor_id)]
            content_widgets[active_editor_id] = active_editor.content_widget()
        return stack

    def _on_add_requested(self, _area_id: str) -> None:
        if self._add_handler is not None:
            self._add_handler()

    def _on_close_requested(self, editor_id: str) -> None:
        if self._close_handler is not None:
            self._close_handler(editor_id)

    def set_add_handler(self, handler: Callable[[], None] | None) -> None:
        self._add_handler = handler
