"""Viewport3DEditor — hosts the standalone 3D viewport of the Scene."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from PySide6.QtWidgets import QWidget

from cranioz.domain.geometry.mesh import Mesh
from cranioz.domain.imaging.volume import Volume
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
        self._mesh_object_id: str | None = None
        self._volume: Volume | None = None
        self._mesh: Mesh | None = None

    # ----- Lifecycle -------------------------------------------------

    def initialize(self, context: EditorContext) -> None:
        self._context = context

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
        """Reconcile the viewport with the Volume and Mesh present in the Scene."""
        context = self._context
        if context is None:
            return
        store = context.domain_object_store
        scene_query = context.scene_query
        if store is None or scene_query is None:
            return

        self._sync_volume(store, scene_query)
        self._sync_mesh(store, scene_query)

    def reload_volume(self) -> None:
        """Compatibility hook used by Workspace after volume imports."""
        self.refresh_scene()

    def _sync_volume(
        self,
        store: DomainObjectStore,
        scene_query: SceneQuery,
    ) -> None:
        resolved = self._resolve_first_volume(store, scene_query)
        if resolved is None:
            if self._volume is not None:
                self._viewport.clear_volume()
                self._volume = None
                self._volume_object_id = None
            return

        object_id, volume = resolved
        if object_id == self._volume_object_id and volume is self._volume:
            return
        try:
            self._viewport.set_volume(volume)
        except RuntimeError:
            _logger.warning(
                "VTK is not available; Viewport3DEditor cannot render volume %s",
                object_id,
            )
            return
        self._volume_object_id = object_id
        self._volume = volume

    def _sync_mesh(
        self,
        store: DomainObjectStore,
        scene_query: SceneQuery,
    ) -> None:
        resolved = self._resolve_last_mesh(store, scene_query)
        if resolved is None:
            if self._mesh is not None:
                self._viewport.clear_mesh()
                self._mesh = None
                self._mesh_object_id = None
            return

        object_id, mesh = resolved
        if object_id == self._mesh_object_id and mesh is self._mesh:
            return
        try:
            self._viewport.set_mesh(mesh)
        except RuntimeError:
            _logger.warning(
                "VTK is not available; Viewport3DEditor cannot render mesh %s",
                object_id,
            )
            return
        self._mesh_object_id = object_id
        self._mesh = mesh

    @staticmethod
    def _resolve_first_volume(
        store: DomainObjectStore,
        scene_query: SceneQuery,
    ) -> tuple[str, Volume] | None:
        for object_id in scene_query.list_objects():
            if not store.contains(object_id):
                continue
            candidate = store.get(object_id)
            if isinstance(candidate, Volume):
                return object_id, candidate
        return None

    @staticmethod
    def _resolve_last_mesh(
        store: DomainObjectStore,
        scene_query: SceneQuery,
    ) -> tuple[str, Mesh] | None:
        for object_id in reversed(scene_query.list_objects()):
            if not store.contains(object_id):
                continue
            candidate = store.get(object_id)
            if isinstance(candidate, Mesh):
                return object_id, candidate
        return None

    # ----- Lifecycle (dispose) --------------------------------------

    def dispose(self) -> None:
        super().dispose()
        self._context = None
        self._volume_object_id = None
        self._mesh_object_id = None
        self._volume = None
        self._mesh = None
