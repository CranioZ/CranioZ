"""Integration coverage for adding a debug STL mesh to the project Scene."""

from __future__ import annotations

from unittest.mock import patch

import numpy as np
import pytest

from cranioz.domain.geometry.coordinate_frame import CoordinateFrame
from cranioz.domain.geometry.mesh import Mesh
from cranioz.domain.project.project_id import ProjectId
from cranioz.editors.builtin.object_list import ObjectListEditor
from cranioz.editors.views.viewport_3d.view import Viewport3DView
from cranioz.ui.workspace.areas.placement import Placement


def _make_mesh() -> Mesh:
    return Mesh(
        vertices=np.array(
            [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
            dtype=np.float32,
        ),
        faces=np.array([[0, 1, 2]], dtype=np.uint32),
        coordinate_frame=CoordinateFrame.identity(),
    )


@pytest.mark.qt
@pytest.mark.integration
def test_debug_stl_import_registers_mesh_and_refreshes_object_list(
    window,
    qtbot,
    monkeypatch,
    tmp_path,
) -> None:
    window.home().refresh()
    window.home().project_open_requested.emit(ProjectId("p-001"), "orthognathic")
    qtbot.waitUntil(lambda: window.current_workspace() is not None)

    workspace = window.current_workspace()
    assert workspace is not None
    viewport = workspace.find_viewport_3d()
    assert isinstance(viewport, Viewport3DView)
    refreshed: list[bool] = []
    refresh_scene_editors = workspace.refresh_scene_editors

    def refresh_and_record() -> None:
        refreshed.append(True)
        refresh_scene_editors()

    monkeypatch.setattr(workspace, "refresh_scene_editors", refresh_and_record)

    mesh = _make_mesh()
    monkeypatch.setattr(
        "cranioz.infrastructure.geometry.io.stl.read_stl",
        lambda *args, **kwargs: mesh,
    )
    stl_path = tmp_path / "mandible.stl"
    with patch(
        "cranioz.ui.main_window.QFileDialog.getOpenFileName",
        return_value=(str(stl_path), ""),
    ):
        window._on_import_stl_debug_clicked()  # noqa: SLF001

    scene = window._scene_provider.get_scene()  # noqa: SLF001
    object_ids = scene.list_objects()
    assert len(object_ids) == 1
    object_id = object_ids[0]
    assert object_id.startswith("mesh-")

    store = window._domain_object_store  # noqa: SLF001
    assert store is not None
    assert store.get(object_id) is mesh
    assert refreshed == [True]
    assert viewport.mesh is mesh

    left_area = next(area for area in workspace.areas() if area.placement is Placement.LEFT)
    object_list = left_area.editors()[0]
    assert isinstance(object_list, ObjectListEditor)
    tree = object_list.content_widget().tree_widget()
    assert tree.topLevelItemCount() == 1
    group = tree.topLevelItem(0)
    assert group.text(0) == "Meshes"
    assert group.child(0).text(0) == object_id
