"""Tests for the Scene-connected standalone 3D viewport Editor."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import numpy as np
import pytest

from cranioz.domain.geometry.coordinate_frame import CoordinateFrame
from cranioz.domain.geometry.mesh import Mesh
from cranioz.domain.imaging.image_metadata import ImageMetadata
from cranioz.domain.imaging.volume import IntensityScale, Volume
from cranioz.domain.imaging.volume_geometry import VolumeGeometry
from cranioz.domain.imaging.volume_provenance import VolumeProvenance
from cranioz.domain.scene.domain_object_store import DomainObjectStore
from cranioz.editors.builtin.viewport_3d.editor import (
    VIEWPORT_3D_VIEW_ID,
    Viewport3DEditor,
)
from cranioz.editors.core.editor.editor_context import EditorContext
from cranioz.editors.core.editor.editor_metadata import VIEWPORT_3D_EDITOR_ID
from cranioz.editors.views.viewport_3d.view import Viewport3DView


class _SceneQuery:
    """Minimal mutable SceneQuery used to exercise reconciliation."""

    def __init__(self, object_ids: tuple[str, ...] = ()) -> None:
        self._object_ids = list(object_ids)
        self._parents: dict[str, str | None] = {}

    def get_object(self, object_id: str) -> Any | None:
        return object_id if object_id in self._object_ids else None

    def list_objects(self) -> tuple[str, ...]:
        return tuple(self._object_ids)

    def contains(self, object_id: str) -> bool:
        return object_id in self._object_ids

    def get_transform(self, object_id: str) -> Any | None:
        return None

    def get_parent(self, object_id: str) -> str | None:
        return self._parents.get(object_id)

    def get_world_transform(self, object_id: str) -> Any | None:
        if not self.contains(object_id):
            return None
        return None  # stub: all local transforms are None

    def add(self, object_id: str) -> None:
        self._object_ids.append(object_id)

    def remove(self, object_id: str) -> None:
        self._object_ids.remove(object_id)


def _mesh(offset: float) -> Mesh:
    return Mesh(
        vertices=np.array(
            [
                [offset, 0.0, 0.0],
                [offset + 1.0, 0.0, 0.0],
                [offset, 1.0, 0.0],
            ],
            dtype=np.float32,
        ),
        faces=np.array([[0, 1, 2]], dtype=np.uint32),
        coordinate_frame=CoordinateFrame.identity(),
    )


def _volume() -> Volume:
    return Volume(
        data=np.zeros((4, 4, 4), dtype=np.int16),
        geometry=VolumeGeometry.identity(
            dimensions=(4, 4, 4),
            spacing=(1.0, 1.0, 1.0),
            origin=(0.0, 0.0, 0.0),
        ),
        metadata=ImageMetadata(),
        intensity_scale=IntensityScale.UNKNOWN,
        provenance=VolumeProvenance(
            import_timestamp=datetime(2026, 1, 1, 12, 0, tzinfo=UTC),
        ),
        volume_id="volume-test",
    )


def _context(store: DomainObjectStore, scene_query: _SceneQuery) -> EditorContext:
    return EditorContext(
        editor_id=VIEWPORT_3D_EDITOR_ID,
        scene_query=scene_query,
        domain_object_store=store,
    )


def test_editor_uses_canonical_ids_and_hosts_one_view() -> None:
    editor = Viewport3DEditor()

    assert editor.editor_id == VIEWPORT_3D_EDITOR_ID
    assert editor.title == "3D Viewport"
    views = editor.views()
    assert len(views) == 1
    assert isinstance(views[0], Viewport3DView)
    assert views[0].view_id == VIEWPORT_3D_VIEW_ID


@pytest.mark.qt
def test_content_and_refresh_reconcile_all_meshes_with_scene(qtbot) -> None:
    store = DomainObjectStore()
    scene_query = _SceneQuery(("mesh-a", "mesh-b", "mesh-c"))
    mesh_a = _mesh(0.0)
    mesh_b = _mesh(2.0)
    mesh_c = _mesh(4.0)
    store.add("mesh-a", mesh_a)
    store.add("mesh-b", mesh_b)
    store.add("mesh-c", mesh_c)

    editor = Viewport3DEditor()
    editor.initialize(_context(store, scene_query))
    qtbot.addWidget(editor.content_widget())

    view = editor.views()[0]
    assert isinstance(view, Viewport3DView)
    assert view.has_mesh is True
    assert len(view.meshes) == 3
    assert view.meshes[0] is mesh_a
    assert view.meshes[1] is mesh_b
    assert view.meshes[2] is mesh_c
    assert view.mesh is mesh_c

    scene_query.remove("mesh-b")
    store.remove("mesh-b")
    editor.refresh_scene()

    assert len(view.meshes) == 2
    assert view.meshes[0] is mesh_a
    assert view.meshes[1] is mesh_c
    assert view.mesh is mesh_c

    scene_query.remove("mesh-c")
    store.remove("mesh-c")
    scene_query.remove("mesh-a")
    store.remove("mesh-a")
    editor.refresh_scene()

    assert view.has_mesh is False
    assert view.meshes == ()


@pytest.mark.qt
def test_refresh_skips_invisible_meshes(qtbot) -> None:
    """Objects with visible=False are not passed to the View (Slice 4B.4.4)."""
    store = DomainObjectStore()
    scene_query = _SceneQuery(("mesh-a", "mesh-b", "mesh-c"))
    mesh_a = _mesh(0.0)
    mesh_b = _mesh(2.0)
    mesh_c = _mesh(4.0)
    store.add("mesh-a", mesh_a, visible=True)
    store.add("mesh-b", mesh_b, visible=False)  # invisible
    store.add("mesh-c", mesh_c, visible=True)

    editor = Viewport3DEditor()
    editor.initialize(_context(store, scene_query))
    qtbot.addWidget(editor.content_widget())

    view = editor.views()[0]
    assert isinstance(view, Viewport3DView)
    assert len(view.meshes) == 2
    assert view.meshes[0] is mesh_a
    assert view.meshes[1] is mesh_c


@pytest.mark.qt
def test_refresh_clears_volume_when_scene_no_longer_contains_it(qtbot) -> None:
    store = DomainObjectStore()
    scene_query = _SceneQuery(("volume-a",))
    volume = _volume()
    store.add("volume-a", volume)

    editor = Viewport3DEditor()
    editor.initialize(_context(store, scene_query))
    qtbot.addWidget(editor.content_widget())

    view = editor.views()[0]
    assert isinstance(view, Viewport3DView)
    assert view.has_volume is True

    scene_query.remove("volume-a")
    store.remove("volume-a")
    editor.refresh_scene()

    assert view.has_volume is False
