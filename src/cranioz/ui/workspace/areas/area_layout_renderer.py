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
from cranioz.ui.workspace.areas.placement import Placement

if TYPE_CHECKING:
    from cranioz.ui.icons.provider import IconProvider
    from cranioz.ui.theme.service import ThemeService

_logger = logging.getLogger(__name__)


class AreaLayoutRenderer:
    """Materializes the intra-Area layout (Editors only)."""

    def __init__(
        self,
        icon_provider: IconProvider | None = None,
        close_handler: Callable[[str], None] | None = None,
        add_handler: Callable[[], None] | None = None,
        expand_handler: Callable[[str, str | None], None] | None = None,
        split_handler: Callable[[str, str, SplitDirection], None] | None = None,
        *,
        theme_service: ThemeService | None = None,
        section_expansion_toggle_handler: Callable[[], None] | None = None,
    ) -> None:
        self._icon_provider = icon_provider
        self._close_handler = close_handler
        self._add_handler = add_handler
        self._expand_handler = expand_handler
        self._split_handler = split_handler
        self._theme_service = theme_service
        self._section_expansion_toggle_handler = section_expansion_toggle_handler

    # ----- Public API -----------------------------------------------

    def render(
        self,
        area: Area,
        content_widgets: dict[str, QWidget],
    ) -> QWidget:
        editors = area.editors()
        if not editors:
            raise ValueError("AreaLayoutRenderer.render() requires a non-empty Area.")

        # Phase 4B (Delivery 3): when an Editor is maximized, render
        # only that Editor in an EditorStack. The Tab Bar remains
        # visible (with the minimize/close actions) so the user can
        # restore the full layout without a different discovery path.
        maximized_id = area.maximized_editor_id
        if maximized_id is not None:
            maximized = area.get_editor(maximized_id)
            if maximized is not None:
                return self._build_editor_stack((maximized,), area, content_widgets)
            # Defensive: the model should have cleared the maximized
            # state when the Editor was removed.
            _logger.warning(
                "Area %r has maximized_editor_id=%r but the Editor is not hosted; "
                "clearing the state.",
                area.area_id,
                maximized_id,
            )
            area.set_maximized_editor(None)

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

        if area.placement is Placement.LEFT:
            docked_switcher = True
            switcher_orientation = EditorStackOrientation.TOP
        elif area.placement is Placement.RIGHT:
            docked_switcher = True
            switcher_orientation = EditorStackOrientation.RIGHT
        else:
            docked_switcher = False
            switcher_orientation = orientation
        stack = EditorStack(
            editors=editors,
            orientation=switcher_orientation,
            active_editor_id=active_editor_id,
            area_id=area.area_id,
            add_enabled=self._add_handler is not None,
            show_switcher=area.placement in (Placement.CENTRAL, Placement.LEFT, Placement.RIGHT),
            docked_switcher=docked_switcher,
            show_split_controls=area.placement not in (Placement.LEFT, Placement.RIGHT),
            show_editor_header=area.placement is Placement.RIGHT,
            icon_provider=self._icon_provider,
            theme_service=self._theme_service,
            empty_text=f"{area.title} (empty)",
        )
        stack.close_requested.connect(self._on_close_requested)
        if self._section_expansion_toggle_handler is not None:
            stack.editor_sections_toggle_requested.connect(
                self._section_expansion_toggle_handler
            )
        stack.add_requested.connect(self._on_add_requested)
        stack.split_requested.connect(
            lambda _area_id, eid, direction, a=area: self._on_split_requested(
                a,
                eid,
                direction,
            )
        )
        # Phase 4B (Delivery 3): keep the Area model in sync with the
        # active tab and the expand toggle.
        stack.active_editor_changed.connect(
            lambda eid, a=area: self._on_active_editor_changed(a, eid)
        )
        stack.expand_toggled.connect(lambda eid, a=area: self._on_expand_toggled(a, eid))

        # Sync the switcher's expand icon with the Area model, so a
        # maximized Editor shows "minimize" on first materialization.
        if active_editor_id is not None and area.maximized_editor_id == active_editor_id:
            stack.set_expanded(active_editor_id, True)

        content_widgets["__editor_stack__"] = stack
        if active_editor_id is not None:
            active_editor = editors[editor_ids.index(active_editor_id)]
            content_widgets[active_editor_id] = active_editor.content_widget()
        return stack

    def _on_active_editor_changed(self, area: Area, editor_id: str) -> None:
        if area.active_editor_id == editor_id:
            return
        try:
            area.set_active_editor(editor_id)
        except Exception:
            _logger.exception(
                "Area.set_active_editor(%r) failed for area %r",
                editor_id,
                area.area_id,
            )

    def _on_expand_toggled(self, area: Area, editor_id: str) -> None:
        new_maximized: str | None = None if area.maximized_editor_id == editor_id else editor_id
        try:
            area.set_maximized_editor(new_maximized)
        except Exception:
            _logger.exception(
                "Area.set_maximized_editor(%r) failed for area %r",
                new_maximized,
                area.area_id,
            )
            return
        if self._expand_handler is not None:
            self._expand_handler(area.area_id, new_maximized)

    def _on_add_requested(self, _area_id: str) -> None:
        if self._add_handler is not None:
            self._add_handler()

    def _on_split_requested(self, area: Area, editor_id: str, direction: str) -> None:
        if self._split_handler is None:
            return
        split_direction = (
            SplitDirection.HORIZONTAL
            if direction == SplitDirection.HORIZONTAL.value
            else SplitDirection.VERTICAL
        )
        self._split_handler(area.area_id, editor_id, split_direction)

    def _on_close_requested(self, editor_id: str) -> None:
        if self._close_handler is not None:
            self._close_handler(editor_id)

    def set_add_handler(self, handler: Callable[[], None] | None) -> None:
        self._add_handler = handler

    def set_expand_handler(self, handler: Callable[[str, str | None], None] | None) -> None:
        self._expand_handler = handler

    def set_split_handler(
        self,
        handler: Callable[[str, str, SplitDirection], None] | None,
    ) -> None:
        self._split_handler = handler
