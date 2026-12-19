"""TomographyEditor — hosts the Axial, Coronal, Sagittal, and 3D Views.

The Editor coordinates the four Views of a tomography study in a 2x2
grid: Axial (top-left), Coronal (top-right), Sagittal (bottom-left),
and 3D (bottom-right).

The Editor receives an ``EditorContext`` at ``initialize``. It resolves
the active ``Volume`` and every ``Mesh`` from the Scene and passes them
to the Views. The 3D View can display both simultaneously.

The active Volume is driven by the workspace selection service (Slice
4B.4.3). When no selection exists, the Editor falls back to the most
recently added Volume in the Scene. A newly imported Volume becomes
visible on the next ``refresh_scene()`` without requiring
``reload_volume()``.

Block 5.5 note: Editor-level Toolbars are temporarily disabled to
reduce visual noise in the prototype. ``toolbar_specs()`` returns
an empty list, so ``_wrap_with_editor_toolbars()`` short-circuits
and returns the View grid unchanged. The Toolbar wiring is kept
intact in the codebase; re-enabling them is a one-line change
(return the specs list instead of ``[]``).

See ADR-0013, scene.md, Medical Imaging Infrastructure §3.2.
"""

from __future__ import annotations

import contextlib
import logging
from typing import TYPE_CHECKING, Any

from PySide6.QtWidgets import QHBoxLayout, QSizePolicy, QWidget
from shiboken6 import isValid

from cranioz.application.selection.contracts import SelectionServicePort
from cranioz.domain.geometry.mesh import Mesh
from cranioz.domain.imaging.volume import Volume
from cranioz.domain.scene.transform import Transform
from cranioz.editors.core.editor.base_editor import Editor
from cranioz.editors.core.editor.editor_context import EditorContext
from cranioz.editors.core.view.view import View
from cranioz.editors.core.view.view_layout_renderer import ViewLayoutRenderer
from cranioz.editors.core.view.view_layout_spec import (
    SplitDirection,
    ViewLayoutSpec,
    ViewLayoutSpecError,
    ViewLayoutType,
)
from cranioz.editors.views.mpr_viewer.view import MPRView
from cranioz.editors.views.viewport_3d.view import Viewport3DView
from cranioz.ui.toolbars.base import Toolbar
from cranioz.ui.toolbars.specification import (
    ToolbarPosition,
    ToolbarSpec,
)

if TYPE_CHECKING:
    from cranioz.domain.scene.domain_object_store import DomainObjectStore

_logger = logging.getLogger(__name__)


class TomographyEditor(Editor):
    """Tomography Editor with a 2x2 grid."""

    def __init__(
        self,
        editor_id: str = "editor.tomography",
        title: str = "Tomography",
    ) -> None:
        super().__init__(editor_id=editor_id, title=title)

        self._axial = MPRView(view_id="view.axial", view_type="axial")
        self._coronal = MPRView(view_id="view.coronal", view_type="coronal")
        self._sagittal = MPRView(view_id="view.sagittal", view_type="sagittal")
        self._viewport = Viewport3DView(view_id="view.3d")

        self._view_layout: ViewLayoutSpec = _default_view_layout()
        self._view_layout_renderer: ViewLayoutRenderer | None = None
        self._content: QWidget | None = None
        self._context: EditorContext | None = None
        self._last_applied_volume_id: str | None = None
        self._last_applied_volume_transform: Transform | None = None
        self._mesh_object_ids: tuple[str, ...] = ()
        self._meshes: tuple[Mesh, ...] = ()
        self._mesh_property_colors: dict[str, str] = {}
        self._mesh_property_opacities: dict[str, float] = {}
        self._mesh_property_transforms: dict[str, Transform] = {}
        self._editor_toolbars: list[Toolbar] = []
        self._selected_mesh_id: str | None = None
        self._selection_connected = False

    # ----- Lifecycle -------------------------------------------------

    def initialize(self, context: EditorContext) -> None:
        self._context = context
        self._connect_selection()
        _logger.info("Tomography editor initialized: editor_id=%s", self.editor_id)

    def activate(self) -> None:
        _logger.info("Tomography editor activated: editor_id=%s", self.editor_id)
        self.refresh_scene()

    def _ensure_renderer(self) -> ViewLayoutRenderer:
        if self._view_layout_renderer is not None:
            return self._view_layout_renderer
        ctx = self._context
        if ctx is None:
            raise RuntimeError(
                "TomographyEditor.initialize() must be called before content_widget()"
            )
        if ctx.tool_registry is None or ctx.theme_service is None or ctx.icon_provider is None:
            raise RuntimeError(
                "TomographyEditor requires tool_registry, theme_service and "
                "icon_provider in its EditorContext (ADR-0013 §2.6)."
            )
        self._view_layout_renderer = ViewLayoutRenderer(
            tool_registry=ctx.tool_registry,
            theme_service=ctx.theme_service,
            icon_provider=ctx.icon_provider,
            editor=self,
        )
        return self._view_layout_renderer

    def _tr(self, key: str, source: str) -> str:
        ctx = self._context
        if ctx is None or ctx.translation_service is None:
            return source
        return ctx.translation_service.tr(key, source)

    # ----- Views (ADR-0013) -----------------------------------------

    def views(self) -> tuple[View, ...]:
        return (self._axial, self._coronal, self._sagittal, self._viewport)

    def view_layout(self) -> ViewLayoutSpec:
        """Return the current View Layout Tree spec.

        The default is the 2x2 grid (axial, coronal, sagittal, 3D).
        Use ``set_view_layout()`` to change it at runtime.
        """
        return self._view_layout

    # ----- View Layout Tree switching (Slice 4B.5) -------------------

    def set_view_layout(self, spec: ViewLayoutSpec) -> None:
        """Change the Editor's View Layout Tree at runtime.

        Validates that every ``view_id`` referenced by ``spec`` exists
        among this Editor's Views. When valid, replaces the current
        layout and clears the cached content widget so the next
        ``content_widget()`` call re-renders the new grid. The Views
        are then re-synchronized with the Scene on the next
        ``refresh_scene()``.

        Args:
            spec: The new ``ViewLayoutSpec`` (nested split tree).

        Raises:
            ValueError: When ``spec`` references a ``view_id`` that is
                not hosted by this Editor.
        """
        known_view_ids = {v.view_id for v in self.views()}
        _validate_view_layout_spec(spec, known_view_ids)
        renderer = self._view_layout_renderer
        if renderer is not None:
            renderer.prepare_layout_change()
        self._view_layout = spec
        self._content = None  # force re-render on next content_widget()
        self.refresh_scene()

    def set_single_view(self, view_id: str) -> None:
        """Show only one View (1x1 layout).

        Args:
            view_id: The id of the View to show alone.
        """
        self.set_view_layout(ViewLayoutSpec.leaf(view_id))

    def set_layout_two_vertical(self) -> None:
        """Two Views stacked vertically (axial top, coronal bottom)."""
        self.set_view_layout(
            ViewLayoutSpec.split(
                SplitDirection.VERTICAL,
                (
                    ViewLayoutSpec.leaf("view.axial"),
                    ViewLayoutSpec.leaf("view.coronal"),
                ),
            )
        )

    def set_layout_two_horizontal(self) -> None:
        """Two Views side by side horizontally (axial left, coronal right)."""
        self.set_view_layout(
            ViewLayoutSpec.split(
                SplitDirection.HORIZONTAL,
                (
                    ViewLayoutSpec.leaf("view.axial"),
                    ViewLayoutSpec.leaf("view.coronal"),
                ),
            )
        )

    def set_layout_2x2(self) -> None:
        """Four Views in a 2x2 grid (the default layout)."""
        self.set_view_layout(_default_view_layout())

    def set_layout_1x3(self) -> None:
        """Three Views side by side horizontally (1x3)."""
        self.set_view_layout(
            ViewLayoutSpec.split(
                SplitDirection.HORIZONTAL,
                (
                    ViewLayoutSpec.leaf("view.axial"),
                    ViewLayoutSpec.leaf("view.coronal"),
                    ViewLayoutSpec.leaf("view.sagittal"),
                ),
            )
        )

    def set_layout_3x1(self) -> None:
        """Three Views stacked vertically (3x1)."""
        self.set_view_layout(
            ViewLayoutSpec.split(
                SplitDirection.VERTICAL,
                (
                    ViewLayoutSpec.leaf("view.axial"),
                    ViewLayoutSpec.leaf("view.coronal"),
                    ViewLayoutSpec.leaf("view.sagittal"),
                ),
            )
        )

    def set_layout_3x3(self) -> None:
        """Nine Views in a 3x3 grid (repeats the four Views as needed)."""
        row = ViewLayoutSpec.split(
            SplitDirection.HORIZONTAL,
            (
                ViewLayoutSpec.leaf("view.axial"),
                ViewLayoutSpec.leaf("view.coronal"),
                ViewLayoutSpec.leaf("view.sagittal"),
            ),
        )
        self.set_view_layout(
            ViewLayoutSpec.split(
                SplitDirection.VERTICAL,
                (row, row, row),
            )
        )

    def set_layout_panoramic(self) -> None:
        """Panoramic reconstruction layout: one wide View on top,
        two Views stacked below."""
        self.set_view_layout(
            ViewLayoutSpec.split(
                SplitDirection.VERTICAL,
                (
                    ViewLayoutSpec.split(
                        SplitDirection.HORIZONTAL,
                        (
                            ViewLayoutSpec.leaf("view.axial"),
                            ViewLayoutSpec.leaf("view.coronal"),
                        ),
                    ),
                    ViewLayoutSpec.split(
                        SplitDirection.HORIZONTAL,
                        (
                            ViewLayoutSpec.leaf("view.sagittal"),
                            ViewLayoutSpec.leaf("view.3d"),
                        ),
                    ),
                ),
            )
        )

    def set_layout_atm(self) -> None:
        """ATM (temporomandibular joint) layout: 3D View prominent,
        with two MPR views beside it."""
        self.set_view_layout(
            ViewLayoutSpec.split(
                SplitDirection.HORIZONTAL,
                (
                    ViewLayoutSpec.split(
                        SplitDirection.VERTICAL,
                        (
                            ViewLayoutSpec.leaf("view.axial"),
                            ViewLayoutSpec.leaf("view.coronal"),
                        ),
                    ),
                    ViewLayoutSpec.leaf("view.3d"),
                    ViewLayoutSpec.leaf("view.sagittal"),
                ),
            )
        )

    # ----- Content --------------------------------------------------

    def content_widget(self) -> QWidget:
        if self._content is None:
            self.refresh_scene()
            views_by_id: dict[str, View] = {v.view_id: v for v in self.views()}
            renderer = self._ensure_renderer()
            views_widget = renderer.render(
                self.view_layout(),
                views_by_id,
            )
            self._content = self._wrap_with_editor_toolbars(views_widget)
        return self._content

    def _wrap_with_editor_toolbars(self, views_widget: QWidget) -> QWidget:
        """Wrap the View grid with the Editor's own Toolbars.

        Block 5.5: short-circuits when ``toolbar_specs()`` returns
        an empty list. This is the current behavior: the Editor's
        Toolbars are disabled to reduce visual noise in the
        prototype.
        """
        specs = self.toolbar_specs()
        if not specs:
            return views_widget

        # Original implementation (kept for future re-enabling):
        ctx = self._context
        if (
            ctx is None
            or ctx.tool_registry is None
            or ctx.theme_service is None
            or ctx.icon_provider is None
        ):
            _logger.warning(
                "TomographyEditor cannot materialize Editor-level Toolbars: "
                "EditorContext is missing tool_registry, theme_service, or "
                "icon_provider (ADR-0013 §2.6)."
            )
            return views_widget

        container = QWidget()
        container.setObjectName(f"editor_container.{self.editor_id}")
        container.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding,
        )
        outer = QHBoxLayout(container)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        by_position: dict[ToolbarPosition, list[Toolbar]] = {
            ToolbarPosition.LEFT: [],
            ToolbarPosition.RIGHT: [],
            ToolbarPosition.TOP: [],
            ToolbarPosition.BOTTOM: [],
        }
        for spec in specs:
            toolbar = Toolbar(
                spec=spec,
                registry=ctx.tool_registry,
                theme=ctx.theme_service,
                icon_provider=ctx.icon_provider,
                parent=container,
            )
            by_position[spec.position].append(toolbar)
            self._editor_toolbars.append(toolbar)

        for toolbar in by_position[ToolbarPosition.LEFT]:
            toolbar.setSizePolicy(
                QSizePolicy.Policy.Preferred,
                QSizePolicy.Policy.Expanding,
            )
            toolbar.setMinimumWidth(0)
            toolbar.setMaximumWidth(96)
            outer.addWidget(toolbar, stretch=0)

        outer.addWidget(views_widget, stretch=1)

        for toolbar in by_position[ToolbarPosition.RIGHT]:
            toolbar.setSizePolicy(
                QSizePolicy.Policy.Preferred,
                QSizePolicy.Policy.Expanding,
            )
            toolbar.setMinimumWidth(0)
            toolbar.setMaximumWidth(96)
            outer.addWidget(toolbar, stretch=0)

        return container

    # ----- Toolbars --------------------------------------------------

    def toolbar_specs(self) -> list[ToolbarSpec]:
        """Return the Editor-level Toolbar specs.

        Block 5.5: temporarily returns an empty list to remove the
        visual noise of the Log and Toggle buttons in the prototype.
        The original specs (image tools_properties + visibility) are kept as a
        comment below so re-enabling them later is a copy-paste
        change.
        """
        return []

        # Original specs (uncomment to re-enable):
        # return [
        #     ToolbarSpec(
        #         toolbar_id="toolbar.tomography.left",
        #         title=self._tr("tomography.toolbar.image_tools", "Image Tools"),
        #         orientation=ToolbarOrientation.VERTICAL,
        #         position=ToolbarPosition.LEFT,
        #         tool_ids=("tool.log",),
        #         visibility_mode=ToolbarVisibilityMode.ALWAYS,
        #     ),
        #     ToolbarSpec(
        #         toolbar_id="toolbar.tomography.right",
        #         title=self._tr("tomography.toolbar.visibility", "Visibility"),
        #         orientation=ToolbarOrientation.VERTICAL,
        #         position=ToolbarPosition.RIGHT,
        #         tool_ids=("tool.toggle",),
        #         visibility_mode=ToolbarVisibilityMode.COLLAPSIBLE,
        #     ),
        # ]

    # ----- Volume resolution ----------------------------------------

    def refresh_scene(self) -> None:
        """Reconcile the tomography and 3D Views with the current Scene."""
        context = self._context
        selected_id = (
            context.selection_service.selected_object_id
            if context is not None and context.selection_service is not None
            else None
        )
        self._try_apply_volume()
        self._try_apply_mesh(selected_id=selected_id)
        _logger.debug(
            "Tomography scene synchronized: applied_volume_id=%s mesh_count=%d selected_id=%s",
            self._last_applied_volume_id,
            len(self._meshes),
            selected_id,
        )

    def _try_apply_volume(self) -> None:
        context = self._context
        if context is None:
            return
        store = context.domain_object_store
        scene_query = context.scene_query
        selection_service = context.selection_service
        if store is None or scene_query is None:
            return

        resolved = self._resolve_active_volume(store, scene_query, selection_service)
        if resolved is None:
            self._clear_volume_views()
            return
        object_id, volume = resolved

        # Slice 4B.4.4: honor per-object visibility from StoredObject.
        record = store.get_record(object_id)
        if not record.visible:
            self._clear_volume_views()
            return

        # Slice 4B.4.4: honor Scene world transform for the Volume.
        world_transform = scene_query.get_world_transform(object_id)

        if (
            object_id == self._last_applied_volume_id
            and world_transform == self._last_applied_volume_transform
        ):
            return  # this Volume and transform are already applied

        try:
            self._axial.set_volume(volume)
            self._coronal.set_volume(volume)
            self._sagittal.set_volume(volume)
            self._viewport.set_volume(volume, transform=world_transform)
        except RuntimeError:
            _logger.warning(
                "VTK is not available; MPRView and Viewport3DView will remain empty (view_id=%s)",
                self.editor_id,
            )
            return
        self._last_applied_volume_id = object_id
        self._last_applied_volume_transform = world_transform

    def _clear_volume_views(self) -> None:
        if self._last_applied_volume_id is None:
            return
        self._axial.clear_volume()
        self._coronal.clear_volume()
        self._sagittal.clear_volume()
        self._viewport.clear_volume()
        self._last_applied_volume_id = None
        self._last_applied_volume_transform = None

    def _connect_selection(self) -> None:
        if self._selection_connected or self._context is None:
            return
        selection = self._context.selection_service
        signal = getattr(selection, "selection_changed", None)
        if signal is not None and hasattr(signal, "connect"):
            signal.connect(self._on_selection_changed)
            self._selection_connected = True

    def _disconnect_selection(self) -> None:
        if not self._selection_connected or self._context is None:
            return
        selection = self._context.selection_service
        signal = getattr(selection, "selection_changed", None)
        if signal is not None and hasattr(signal, "disconnect"):
            with contextlib.suppress(TypeError, RuntimeError):
                signal.disconnect(self._on_selection_changed)
        self._selection_connected = False

    def _on_selection_changed(self, _object_id: object) -> None:
        self.refresh_scene()

    def _try_apply_mesh(self, selected_id: str | None = None) -> None:
        context = self._context
        if context is None:
            return
        store = context.domain_object_store
        scene_query = context.scene_query
        if store is None or scene_query is None:
            return

        resolved = self._resolve_meshes(store, scene_query)

        # Slice 4B.4.4: honor per-object visibility from StoredObject.
        # Invisible objects are not passed to the View at all.
        visible_resolved: list[tuple[str, Mesh]] = []
        colors: dict[str, str] = {}
        opacities: dict[str, float] = {}
        transforms: dict[str, Transform] = {}
        for object_id, mesh in resolved:
            record = store.get_record(object_id)
            if not record.visible:
                continue
            visible_resolved.append((object_id, mesh))
            if record.color is not None:
                colors[object_id] = record.color
            if record.opacity != 1.0:
                opacities[object_id] = record.opacity
            transform = scene_query.get_world_transform(object_id)
            if transform is not None and not transform.is_identity():
                transforms[object_id] = transform

        object_ids = tuple(object_id for object_id, _ in visible_resolved)
        meshes = tuple(mesh for _, mesh in visible_resolved)
        scene_ids = scene_query.list_objects()
        ignored_ids = tuple(object_id for object_id in scene_ids if object_id not in object_ids)
        _logger.debug(
            "Tomography mesh resolve: scene_count=%d scene_ids=%s resolved_count=%d "
            "resolved_ids=%s ignored_ids=%s mesh_ids=%s",
            len(scene_ids),
            scene_ids,
            len(object_ids),
            object_ids,
            ignored_ids,
            tuple(id(mesh) for mesh in meshes),
        )
        for object_id, mesh in visible_resolved:
            record = store.get_record(object_id)
            _logger.debug(
                "Tomography mesh object: object_id=%s display_name=%s mesh_id=%s "
                "vertices=%d faces=%d visible=%s color=%s opacity=%s",
                object_id,
                record.display_name,
                id(mesh),
                mesh.vertex_count,
                mesh.face_count,
                record.visible,
                record.color,
                record.opacity,
            )
        # Slice 4B.4.4: re-apply when selection changes even if meshes are unchanged,
        # so the selection highlight is updated.
        if (
            object_ids == self._mesh_object_ids
            and len(meshes) == len(self._meshes)
            and all(mesh is cached for mesh, cached in zip(meshes, self._meshes, strict=True))
            and self._mesh_property_colors == colors
            and self._mesh_property_opacities == opacities
            and self._mesh_property_transforms == transforms
            and selected_id == self._selected_mesh_id
        ):
            return
        try:
            self._viewport.set_meshes(
                meshes,
                object_ids=object_ids,
                colors=colors or None,
                opacities=opacities or None,
                transforms=transforms or None,
                selected_id=selected_id,
            )
            # Slice 4B.4.4: also send meshes to MPR views for contour rendering.
            self._axial.set_meshes(
                meshes,
                object_ids=object_ids,
                colors=colors or None,
                opacities=opacities or None,
                transforms=transforms or None,
            )
            self._coronal.set_meshes(
                meshes,
                object_ids=object_ids,
                colors=colors or None,
                opacities=opacities or None,
                transforms=transforms or None,
            )
            self._sagittal.set_meshes(
                meshes,
                object_ids=object_ids,
                colors=colors or None,
                opacities=opacities or None,
                transforms=transforms or None,
            )
        except RuntimeError:
            _logger.warning(
                "VTK is not available; Views cannot render %d meshes",
                len(meshes),
            )
            return
        self._mesh_object_ids = object_ids
        self._meshes = meshes
        self._mesh_property_colors = colors
        self._mesh_property_opacities = opacities
        self._mesh_property_transforms = transforms
        self._selected_mesh_id = selected_id
        self._mesh_object_ids = object_ids
        self._meshes = meshes
        self._mesh_property_colors = colors
        self._mesh_property_opacities = opacities
        self._mesh_property_transforms = transforms

    def _resolve_active_volume(
        self,
        store: DomainObjectStore,
        scene_query: Any,
        selection_service: SelectionServicePort | None,
    ) -> tuple[str, Volume] | None:
        """Return the (object_id, Volume) selected, or the most recent one.

        Selection (Application/UI concern) lives in the
        ``SelectionServicePort`` (Slice 4B.4.3). When a selection exists
        and it resolves to a Volume in the store, that Volume is active.
        Otherwise the Editor falls back to the most recently added
        Volume in ``scene_query.list_objects()`` (pre-4B.4.3 behavior).
        """
        if selection_service is not None:
            selected_id = selection_service.selected_object_id
            if selected_id is not None and store.contains(selected_id):
                candidate = store.get(selected_id)
                if isinstance(candidate, Volume):
                    return selected_id, candidate

        last_id: str | None = None
        last: Volume | None = None
        for object_id in scene_query.list_objects():
            if not store.contains(object_id):
                continue
            candidate = store.get(object_id)
            if isinstance(candidate, Volume):
                last_id = object_id
                last = candidate
        if last is None:
            return None
        if last_id is None:
            raise RuntimeError("unreachable: last is set but last_id is None")
        return last_id, last

    @staticmethod
    def _resolve_meshes(
        store: DomainObjectStore,
        scene_query: Any,
    ) -> tuple[tuple[str, Mesh], ...]:
        resolved: list[tuple[str, Mesh]] = []
        for object_id in scene_query.list_objects():
            if not store.contains(object_id):
                continue
            candidate = store.get(object_id)
            if isinstance(candidate, Mesh):
                resolved.append((object_id, candidate))
        return tuple(resolved)

    # ----- Volume preset ---------------------------------------------

    def set_volume_preset(self, name: str) -> None:
        _logger.info("Tomography volume preset changed: preset=%s", name)
        self._viewport.set_preset(name)

    def reload_volume(self) -> None:
        _logger.info("Tomography volume reload requested: editor_id=%s", self.editor_id)
        self._last_applied_volume_id = None
        self.refresh_scene()

    # ----- Lifecycle (dispose) --------------------------------------

    def dispose(self) -> None:
        _logger.info("Tomography editor disposed: editor_id=%s", self.editor_id)
        self._disconnect_selection()
        content = self._content
        renderer = self._view_layout_renderer

        self._content = None
        self._view_layout_renderer = None
        self._editor_toolbars.clear()
        self._context = None
        self._last_applied_volume_id = None
        self._last_applied_volume_transform = None
        self._mesh_object_ids = ()
        self._meshes = ()
        self._mesh_property_colors = {}
        self._mesh_property_opacities = {}
        self._mesh_property_transforms = {}
        self._selected_mesh_id = None

        if renderer is not None:
            renderer.clear_cache()

        if content is not None and isValid(content):
            content.hide()
            content.setParent(None)
            content.deleteLater()

        super().dispose()


def _default_view_layout() -> ViewLayoutSpec:
    """Default 2x2 View Layout Tree: axial, coronal, sagittal, 3D."""
    return ViewLayoutSpec.split(
        SplitDirection.VERTICAL,
        (
            ViewLayoutSpec.split(
                SplitDirection.HORIZONTAL,
                (
                    ViewLayoutSpec.leaf("view.axial"),
                    ViewLayoutSpec.leaf("view.coronal"),
                ),
            ),
            ViewLayoutSpec.split(
                SplitDirection.HORIZONTAL,
                (
                    ViewLayoutSpec.leaf("view.sagittal"),
                    ViewLayoutSpec.leaf("view.3d"),
                ),
            ),
        ),
    )


def _validate_view_layout_spec(
    spec: ViewLayoutSpec,
    known_view_ids: set[str],
) -> None:
    """Validate that every leaf in ``spec`` references a known view_id."""
    if spec.type is ViewLayoutType.LEAF:
        if spec.view_id is None or spec.view_id not in known_view_ids:
            raise ValueError(
                f"Unknown view_id {spec.view_id!r}; known views: {sorted(known_view_ids)}"
            )
        return
    if spec.type is ViewLayoutType.SPLIT:
        for child in spec.children:
            _validate_view_layout_spec(child, known_view_ids)
        return
    raise ViewLayoutSpecError(f"unknown layout type: {spec.type!r}")
