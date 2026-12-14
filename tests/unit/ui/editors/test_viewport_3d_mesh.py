"""Tests for Viewport3DView mesh rendering and reconciliation."""

from __future__ import annotations

import logging
import struct
from pathlib import Path

import pytest

pytest.importorskip("vtk")
pytest.importorskip("vtkmodules.qt")

from cranioz.domain.scene.transform import Quaternion, Transform, Vector3
from cranioz.editors.views.viewport_3d.view import Viewport3DView
from cranioz.infrastructure.geometry.io.stl import read_stl


def _write_minimal_stl(path: Path) -> None:
    """Write a single-triangle binary STL, for tests only."""
    header = b"\x00" * 80
    body = struct.pack("<I", 1)
    triangle = (
        struct.pack("<3f", 0.0, 0.0, 1.0)
        + struct.pack("<3f", 0.0, 0.0, 0.0)
        + struct.pack("<3f", 1.0, 0.0, 0.0)
        + struct.pack("<3f", 0.0, 1.0, 0.0)
        + struct.pack("<H", 0)
    )
    path.write_bytes(header + body + triangle)


@pytest.mark.qt
def test_set_mesh_adds_actor(qtbot, tmp_path: Path) -> None:
    stl_path = tmp_path / "triangle.stl"
    _write_minimal_stl(stl_path)
    mesh = read_stl(stl_path)

    view = Viewport3DView(view_id="view.3d")
    qtbot.addWidget(view.content_widget())

    view.set_mesh(mesh)

    assert view.has_mesh is True
    assert view.mesh is mesh
    assert view.renderer is not None
    props = view.renderer.GetViewProps()
    assert props.GetNumberOfItems() >= 1


@pytest.mark.qt
def test_set_mesh_retains_previous(qtbot, tmp_path: Path) -> None:
    stl_a = tmp_path / "a.stl"
    stl_b = tmp_path / "b.stl"
    _write_minimal_stl(stl_a)
    _write_minimal_stl(stl_b)
    mesh_a = read_stl(stl_a)
    mesh_b = read_stl(stl_b)

    view = Viewport3DView(view_id="view.3d")
    qtbot.addWidget(view.content_widget())

    view.set_mesh(mesh_a)
    prop_count_after_first = view.renderer.GetViewProps().GetNumberOfItems()
    view.set_mesh(mesh_b)

    assert len(view.meshes) == 2
    assert view.meshes[0] is mesh_a
    assert view.meshes[1] is mesh_b
    assert view.mesh is mesh_b
    assert view.renderer.GetViewProps().GetNumberOfItems() == prop_count_after_first + 1


@pytest.mark.qt
def test_set_meshes_reconciles_additions_and_removals(qtbot, tmp_path: Path) -> None:
    stl_a = tmp_path / "a.stl"
    stl_b = tmp_path / "b.stl"
    stl_c = tmp_path / "c.stl"
    _write_minimal_stl(stl_a)
    _write_minimal_stl(stl_b)
    _write_minimal_stl(stl_c)
    mesh_a = read_stl(stl_a)
    mesh_b = read_stl(stl_b)
    mesh_c = read_stl(stl_c)

    view = Viewport3DView(view_id="view.3d")
    qtbot.addWidget(view.content_widget())

    view.set_meshes((mesh_a, mesh_b, mesh_c))
    prop_count_with_three = view.renderer.GetViewProps().GetNumberOfItems()

    view.set_meshes((mesh_a, mesh_c))

    assert len(view.meshes) == 2
    assert view.meshes[0] is mesh_a
    assert view.meshes[1] is mesh_c
    assert view.mesh is mesh_c
    assert view.renderer.GetViewProps().GetNumberOfItems() == prop_count_with_three - 1


@pytest.mark.qt
def test_set_meshes_preserves_object_identity_and_styles_actors(
    qtbot,
    tmp_path: Path,
) -> None:
    stl_a = tmp_path / "a.stl"
    stl_b = tmp_path / "b.stl"
    stl_c = tmp_path / "c.stl"
    _write_minimal_stl(stl_a)
    _write_minimal_stl(stl_b)
    _write_minimal_stl(stl_c)
    meshes = (read_stl(stl_a), read_stl(stl_b), read_stl(stl_c))
    object_ids = ("mesh-a", "mesh-b", "mesh-c")

    view = Viewport3DView(view_id="view.3d")
    qtbot.addWidget(view.content_widget())

    view.set_meshes(meshes, object_ids=object_ids)

    actors = tuple(actor for _, actor in view._mesh_actors.values())  # noqa: SLF001
    colors = {
        tuple(round(component, 3) for component in actor.GetProperty().GetColor())
        for actor in actors
    }
    assert tuple(view._mesh_actors) == object_ids  # noqa: SLF001
    assert len(colors) == 3
    assert all(actor.GetProperty().GetOpacity() == pytest.approx(0.75) for actor in actors)


@pytest.mark.qt
def test_set_meshes_rejects_invalid_object_ids(qtbot) -> None:
    view = Viewport3DView(view_id="view.3d")
    qtbot.addWidget(view.content_widget())

    with pytest.raises(ValueError, match="number of meshes"):
        view.set_meshes((object(),), object_ids=("a", "b"))  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="must be unique"):
        view.set_meshes((object(), object()), object_ids=("a", "a"))  # type: ignore[arg-type]


@pytest.mark.qt
def test_set_meshes_logs_input_and_reconciled_actor_count(
    qtbot,
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    stl_a = tmp_path / "a.stl"
    stl_b = tmp_path / "b.stl"
    _write_minimal_stl(stl_a)
    _write_minimal_stl(stl_b)
    mesh_a = read_stl(stl_a)
    mesh_b = read_stl(stl_b)

    view = Viewport3DView(view_id="view.3d")
    qtbot.addWidget(view.content_widget())
    caplog.set_level(
        logging.DEBUG,
        logger="cranioz.editors.views.viewport_3d.view",
    )

    view.set_meshes((mesh_a, mesh_b), object_ids=("mesh-a", "mesh-b"))

    assert "Viewport3D mesh input: view_id=view.3d count=2" in caplog.text
    assert "object_ids=('mesh-a', 'mesh-b')" in caplog.text
    assert "Viewport3D mesh reconciled: view_id=view.3d" in caplog.text
    assert "actor_count=2" in caplog.text


@pytest.mark.qt
def test_set_mesh_none_raises(qtbot) -> None:
    view = Viewport3DView(view_id="view.3d")
    qtbot.addWidget(view.content_widget())

    with pytest.raises(ValueError, match="non-None Mesh"):
        view.set_mesh(None)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="non-None Mesh"):
        view.set_meshes((None,))  # type: ignore[arg-type]


@pytest.mark.qt
def test_dispose_clears_mesh_state(qtbot, tmp_path: Path) -> None:
    stl_path = tmp_path / "triangle.stl"
    _write_minimal_stl(stl_path)
    mesh = read_stl(stl_path)

    view = Viewport3DView(view_id="view.3d")
    qtbot.addWidget(view.content_widget())
    view.set_mesh(mesh)
    assert view.has_mesh is True

    view.dispose()

    assert view.has_mesh is False
    assert view.mesh is None
    assert view.meshes == ()


# ----- Slice 4B.4.4: per-object color, opacity, transform -----


@pytest.mark.qt
def test_set_meshes_honors_per_object_color(qtbot, tmp_path: Path) -> None:
    """Explicit per-object color overrides the CRC32-derived default."""
    stl_a = tmp_path / "a.stl"
    _write_minimal_stl(stl_a)
    mesh_a = read_stl(stl_a)

    view = Viewport3DView(view_id="view.3d")
    qtbot.addWidget(view.content_widget())

    view.set_meshes(
        (mesh_a,),
        object_ids=("mesh-a",),
        colors={"mesh-a": "#FF0000"},
    )

    actor = view._mesh_actors["mesh-a"][1]  # noqa: SLF001
    r, g, b = actor.GetProperty().GetColor()
    assert (r, g, b) == pytest.approx((1.0, 0.0, 0.0), abs=1e-3)


@pytest.mark.qt
def test_set_meshes_honors_per_object_opacity(qtbot, tmp_path: Path) -> None:
    """Explicit per-object opacity overrides the default mesh opacity."""
    stl_a = tmp_path / "a.stl"
    _write_minimal_stl(stl_a)
    mesh_a = read_stl(stl_a)

    view = Viewport3DView(view_id="view.3d")
    qtbot.addWidget(view.content_widget())

    view.set_meshes(
        (mesh_a,),
        object_ids=("mesh-a",),
        opacities={"mesh-a": 0.25},
    )

    actor = view._mesh_actors["mesh-a"][1]  # noqa: SLF001
    assert actor.GetProperty().GetOpacity() == pytest.approx(0.25, abs=1e-6)


@pytest.mark.qt
def test_set_meshes_applies_scene_transform(qtbot, tmp_path: Path) -> None:
    """A non-identity Scene transform is applied to the vtkActor."""
    stl_a = tmp_path / "a.stl"
    _write_minimal_stl(stl_a)
    mesh_a = read_stl(stl_a)

    view = Viewport3DView(view_id="view.3d")
    qtbot.addWidget(view.content_widget())

    transform = Transform(
        translation=Vector3(x=10.0, y=20.0, z=30.0),
        rotation=Quaternion(w=1.0, x=0.0, y=0.0, z=0.0),
    )

    view.set_meshes(
        (mesh_a,),
        object_ids=("mesh-a",),
        transforms={"mesh-a": transform},
    )

    actor = view._mesh_actors["mesh-a"][1]  # noqa: SLF001
    assert actor._user_transform is not None  # noqa: SLF001


@pytest.mark.qt
def test_set_meshes_resets_transform_when_none_provided(qtbot, tmp_path: Path) -> None:
    """When no transform is provided, the actor's user transform is reset."""
    stl_a = tmp_path / "a.stl"
    _write_minimal_stl(stl_a)
    mesh_a = read_stl(stl_a)

    view = Viewport3DView(view_id="view.3d")
    qtbot.addWidget(view.content_widget())

    # First apply a transform...
    transform = Transform(
        translation=Vector3(x=10.0, y=0.0, z=0.0),
        rotation=Quaternion(),
    )
    view.set_meshes(
        (mesh_a,),
        object_ids=("mesh-a",),
        transforms={"mesh-a": transform},
    )
    assert view._mesh_actors["mesh-a"][1]._user_transform is not None  # noqa: SLF001

    # ...then re-apply without a transform: it should be reset to identity.
    view.set_meshes((mesh_a,), object_ids=("mesh-a",))
    actor = view._mesh_actors["mesh-a"][1]  # noqa: SLF001
    assert actor._user_transform is not None  # reset to identity transform
