"""Viewport3DEditor — hosts the standalone 3D viewport of the Scene."""

from __future__ import annotations

import contextlib
import logging
from typing import TYPE_CHECKING

from PySide6.QtWidgets import QWidget

from cranioz.application.selection.contracts import SelectionServicePort
from cranioz.domain.geometry.mesh import Mesh
from cranioz.domain.imaging.volume import Volume
from cranioz.domain.scene.transform import Transform
from cranioz.editors.core.editor.base_editor import Editor
from cranioz.editors.core.editor.editor_context import EditorContext
from cranioz.editors.core.editor.editor_metadata import VIEWPORT_3D_EDITOR_ID
from cranioz.editors.core.view.view import View
from cranioz.editors.views.viewport_3d.view import Viewport3DView

if TYPE_CHECKING:
    from cranioz.application.scene.scene_query import SceneQuery
    from cranioz.domain.scene.domain_object_store import DomainObjectStore

_logger = logging.getLogger(__name__)

VIEWPORT_3D_VIEW_ID = "view.viewport_3d"


class Viewport3DEditor(Editor):
    """Editor hosting a single ``Viewport3DView`` synchronized with the Scene."""

    def __init__(
        self,
        editor_id: str = VIEWPORT_3D_EDITOR_ID,
        title: str = "3D Viewport",
    ) -> None:
        super().__init__(editor_id=editor_id, title=title)
        self._viewport = Viewport3DView(view_id=VIEWPORT_3D_VIEW_ID)
        self._context: EditorContext | None = None
        self._volume_object_id: str | None = None
        self._volume_transform: Transform | None = None
        self._mesh_object_ids: tuple[str, ...] = ()
        self._volume: Volume | None = None
        self._meshes: tuple[Mesh, ...] = ()
        self._mesh_property_colors: dict[str, str] = {}
        self._mesh_property_opacities: dict[str, float] = {}
        self._mesh_property_transforms: dict[str, Transform] = {}
        self._selected_mesh_id: str | None = None
        self._selection_connected = False

    # ----- Lifecycle -------------------------------------------------

    def initialize(self, context: EditorContext) -> None:
        self._context = context
        self._connect_selection()

    def activate(self) -> None:
        self.refresh_scene()

    # ----- Views (ADR-0013) -----------------------------------------

    def views(self) -> tuple[View, ...]:
        return (self._viewport,)

    # ----- Content ---------------------------------------------------

    def content_widget(self) -> QWidget:
        self.refresh_scene()
        return self._viewport.content_widget()

    def refresh_scene(self) -> None:
        """Reconcile the viewport with the Volume and Meshes present in the Scene."""
        context = self._context
        if context is None:
            return
        selected_id = (
            context.selection_service.selected_object_id
            if context.selection_service is not None
            else None
        )
        store = context.domain_object_store
        scene_query = context.scene_query
        if store is None or scene_query is None:
            return

        self._sync_volume(store, scene_query)
        self._sync_mesh(store, scene_query, selected_id=selected_id)

    def reload_volume(self) -> None:
        """Compatibility hook used by Workspace after volume imports."""
        self.refresh_scene()

    def _sync_volume(
        self,
        store: DomainObjectStore,
        scene_query: SceneQuery,
    ) -> None:
        selection_service = self._context.selection_service if self._context else None
        resolved = self._resolve_first_volume(store, scene_query, selection_service)
        if resolved is None:
            if self._volume is not None:
                self._viewport.clear_volume()
                self._volume = None
                self._volume_object_id = None
                self._volume_transform = None
            return

        object_id, volume = resolved

        # Slice 4B.4.4: honor per-object visibility from StoredObject.
        record = store.get_record(object_id)
        if not record.visible:
            if self._volume is not None:
                self._viewport.clear_volume()
                self._volume = None
                self._volume_object_id = None
                self._volume_transform = None
            return

        # Slice 4B.4.4: honor Scene world transform for the Volume.
        world_transform = scene_query.get_world_transform(object_id)

        if (
            object_id == self._volume_object_id
            and volume is self._volume
            and world_transform == self._volume_transform
        ):
            return
        try:
            self._viewport.set_volume(volume, transform=world_transform)
        except RuntimeError:
            _logger.warning(
                "VTK is not available; Viewport3DEditor cannot render volume %s",
                object_id,
            )
            return
        self._volume_object_id = object_id
        self._volume = volume
        self._volume_transform = world_transform

    def _sync_mesh(
        self,
        store: DomainObjectStore,
        scene_query: SceneQuery,
        selected_id: str | None = None,
    ) -> None:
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
        except RuntimeError:
            _logger.warning(
                "VTK is not available; Viewport3DEditor cannot render %d meshes",
                len(meshes),
            )
            return
        self._mesh_object_ids = object_ids
        self._meshes = meshes
        self._mesh_property_colors = colors
        self._mesh_property_opacities = opacities
        self._mesh_property_transforms = transforms
        self._selected_mesh_id = selected_id

    @staticmethod
    def _resolve_first_volume(
        store: DomainObjectStore,
        scene_query: SceneQuery,
        selection_service: SelectionServicePort | None = None,
    ) -> tuple[str, Volume] | None:
        """Return the selected Volume, or fall back to the first one.

        Selection (Application/UI concern) lives in the
        ``SelectionServicePort`` (Slice 4B.4.3). When a selection exists
        and it resolves to a Volume in the store, that Volume is used.
        Otherwise the Editor falls back to the first Volume in
        ``scene_query.list_objects()`` (pre-4B.4.3 behavior).
        """
        if selection_service is not None:
            selected_id = selection_service.selected_object_id
            if selected_id is not None and store.contains(selected_id):
                candidate = store.get(selected_id)
                if isinstance(candidate, Volume):
                    return selected_id, candidate

        for object_id in scene_query.list_objects():
            if not store.contains(object_id):
                continue
            candidate = store.get(object_id)
            if isinstance(candidate, Volume):
                return object_id, candidate
        return None

    @staticmethod
    def _resolve_meshes(
        store: DomainObjectStore,
        scene_query: SceneQuery,
    ) -> tuple[tuple[str, Mesh], ...]:
        resolved: list[tuple[str, Mesh]] = []
        for object_id in scene_query.list_objects():
            if not store.contains(object_id):
                continue
            candidate = store.get(object_id)
            if isinstance(candidate, Mesh):
                resolved.append((object_id, candidate))
        return tuple(resolved)

    # ----- Selection sync -------------------------------------------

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

    # ----- Lifecycle (dispose) --------------------------------------

    def dispose(self) -> None:
        self._disconnect_selection()
        super().dispose()
        self._context = None
        self._volume_object_id = None
        self._volume_transform = None
        self._mesh_object_ids = ()
        self._volume = None
        self._meshes = ()
        self._mesh_property_colors = {}
        self._mesh_property_opacities = {}
        self._mesh_property_transforms = {}
        self._selected_mesh_id = None
