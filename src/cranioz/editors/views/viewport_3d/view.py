"""Viewport3DView — a 3D view of the Scene.

Two independent rendering paths share the same ``vtkRenderer``:

- ``set_volume``: volume rendering via ``vtkSmartVolumeMapper``, with
  presets (Bone, Soft Tissue, Skin, CT Angio, CBCT).
- ``set_mesh`` / ``set_meshes``: polygonal rendering via
  ``mesh_to_polydata``, used to validate the VTK pipeline independently
  of the DICOM volume path.

The two can coexist: a volume and one or more meshes can be shown in
the same viewport. ``set_volume`` and ``set_mesh`` are additive.
``set_meshes`` reconciles the complete mesh collection with the Scene,
adding, retaining, and removing actors as needed.

The View does not know about the Scene. The Editor resolves the
``Volume`` (via ``set_volume``) and mesh collection (via ``set_meshes``).

Block 5.5 note: the View-level Toolbars (Tools on the LEFT,
Display on the RIGHT) are temporarily disabled to reduce visual
noise in the prototype. ``toolbar_specs()`` and
``control_panel_specs()`` return empty lists, so
``ViewLayoutRenderer`` short-circuits and does not materialize
them.

See ADR-0013 §2.3, scene.md §24, scene.md §27 (presentation state).
"""

from __future__ import annotations

import contextlib
import logging
import zlib
from collections.abc import Iterable
from typing import TYPE_CHECKING, Any

import numpy as np
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QLayout, QVBoxLayout, QWidget
from vtkmodules.vtkCommonDataModel import vtkPiecewiseFunction
from vtkmodules.vtkFiltersModeling import vtkOutlineFilter
from vtkmodules.vtkRenderingCore import (
    vtkActor,
    vtkColorTransferFunction,
    vtkPolyDataMapper,
    vtkRenderer,
    vtkVolume,
    vtkVolumeProperty,
)
from vtkmodules.vtkRenderingVolumeOpenGL2 import vtkSmartVolumeMapper

from cranioz.domain.geometry.mesh import Mesh
from cranioz.domain.imaging.volume import Volume
from cranioz.editors.core.view.view import View
from cranioz.editors.views.viewport_3d.presets import (
    VolumePreset,
    get_preset,
)
from cranioz.infrastructure.geometry.adapters.vtk.polydata import (
    mesh_to_polydata,
)
from cranioz.infrastructure.visualization.vtk_image_adapter import VtkImageAdapter
from cranioz.ui.toolbars.specification import ToolbarSpec

if TYPE_CHECKING:
    from vtkmodules.qt.QVTKRenderWindowInteractor import (
        QVTKRenderWindowInteractor,
    )

_DEFAULT_PRESET = "bone"
_CBCT_PRESET = "cbct"
_MESH_OPACITY = 0.75
_MESH_COLORS = (
    (0.20, 0.55, 0.95),
    (0.95, 0.55, 0.20),
    (0.30, 0.80, 0.45),
    (0.70, 0.45, 0.95),
    (0.95, 0.80, 0.25),
    (0.20, 0.80, 0.85),
)

_logger = logging.getLogger(__name__)


class Viewport3DView(View):
    """A 3D view backed by ``QVTKRenderWindowInteractor``."""

    def __init__(
        self,
        view_id: str = "view.viewport_3d",
        preset: str = _DEFAULT_PRESET,
    ) -> None:
        super().__init__(view_id=view_id, view_type="3d")
        self._preset = get_preset(preset)
        self._interactor: QVTKRenderWindowInteractor | None = None
        self._renderer: vtkRenderer | None = None
        self._volume_actor: vtkVolume | None = None
        self._volume_property: vtkVolumeProperty | None = None
        self._volume_attached = False
        self._outline_actor: vtkActor | None = None
        self._mesh_actors: dict[str, tuple[Mesh, vtkActor]] = {}
        self._meshes: tuple[Mesh, ...] = ()
        self._window: float = self._preset.default_window
        self._level: float = self._preset.default_level
        self._container: QWidget | None = None
        self._vtk_image_data: Any = None
        self._volume_set = False
        self._adapter = VtkImageAdapter()
        self._volume: Volume | None = None
        self._mesh: Mesh | None = None
        self._render_pending = False
        self._initial_render_timer: QTimer | None = None

    # ----- Public API ---------------------------------------------------

    def set_volume(self, volume: Volume) -> None:
        """Attach a ``Volume`` and render it as a volume."""
        if volume is None:
            raise ValueError("Viewport3DView.set_volume requires a non-None Volume")

        if volume.is_hu_calibrated:
            preset_name = _DEFAULT_PRESET
        else:
            preset_name = _CBCT_PRESET
        self._preset = get_preset(preset_name)
        self._window = self._preset.default_window
        self._level = self._preset.default_level

        self._ensure_pipeline()
        self._ensure_interactor_in_layout()

        vtk_image_data = self._adapter.to_vtk(volume)
        self._volume = volume
        self._vtk_image_data = vtk_image_data

        volume_actor = self._volume_actor
        volume_property = self._volume_property
        renderer = self._renderer
        if volume_actor is None or volume_property is None or renderer is None:
            raise RuntimeError("Viewport3DView pipeline was not initialized correctly")

        mapper = vtkSmartVolumeMapper()
        mapper.SetInputData(vtk_image_data)
        mapper.SetBlendModeToComposite()

        volume_actor.SetMapper(mapper)
        self._apply_transfer_functions()
        volume_actor.SetProperty(volume_property)
        if not self._volume_attached:
            renderer.AddVolume(volume_actor)
            self._volume_attached = True

        if self._outline_actor is not None:
            renderer.RemoveActor(self._outline_actor)
        self._outline_actor = self._build_outline_actor()

        interactor = self._interactor
        if interactor is not None:
            with contextlib.suppress(RuntimeError):
                interactor.Initialize()

        self._volume_set = True
        self._schedule_initial_render()

    def clear_volume(self) -> None:
        """Remove the current volume and outline without destroying the pipeline."""
        renderer = self._renderer
        if renderer is not None:
            if self._outline_actor is not None:
                renderer.RemoveActor(self._outline_actor)
            if self._volume_actor is not None and self._volume_attached:
                renderer.RemoveVolume(self._volume_actor)
                self._volume_attached = False
        self._outline_actor = None
        self._vtk_image_data = None
        self._volume = None
        self._volume_set = False
        self._schedule_initial_render()

    def _schedule_initial_render(self) -> None:
        """Schedule the first render, avoiding a double dispatch."""
        if self._render_pending:
            return
        self._render_pending = True

        timer = self._initial_render_timer
        if timer is None:
            return
        timer.start(0)

    def _initial_render(self) -> None:
        """Configure the camera and render the first frame."""
        interactor = self._interactor
        renderer = self._renderer
        if interactor is None or renderer is None:
            self._render_pending = False
            return

        try:
            width_ok = interactor.width() > 0 and interactor.height() > 0
        except RuntimeError:
            self._render_pending = False
            return

        if not width_ok:
            timer = self._initial_render_timer
            if timer is not None:
                timer.start(50)
            return

        self._render_pending = False

        try:
            self._configure_camera()
            render_window = interactor.GetRenderWindow()  # type: ignore[no-untyped-call]
            if render_window is not None:
                render_window.Render()
            _logger.debug(
                "Viewport3D frame rendered: view_id=%s mesh_actor_count=%d "
                "renderer_actor_count=%d bounds=%s",
                self.view_id,
                len(self._mesh_actors),
                renderer.GetActors().GetNumberOfItems(),
                self._current_bounds(),
            )
        except RuntimeError:
            return

    def _configure_camera(self) -> None:
        """Configure the camera to frame the current volume and meshes."""
        renderer = self._renderer
        if renderer is None:
            return

        bounds = self._current_bounds()
        if bounds is None:
            return

        cx = (bounds[0] + bounds[1]) / 2.0
        cy = (bounds[2] + bounds[3]) / 2.0
        cz = (bounds[4] + bounds[5]) / 2.0
        width = bounds[1] - bounds[0]
        height = bounds[3] - bounds[2]
        depth = bounds[5] - bounds[4]

        diagonal = (width**2 + height**2 + depth**2) ** 0.5
        if diagonal <= 0:
            return

        camera = renderer.GetActiveCamera()
        camera.SetPosition(cx, cy - diagonal * 1.5, cz + diagonal * 1.5)
        camera.SetFocalPoint(cx, cy, cz)
        camera.SetViewUp(0, 0, 1)
        camera.SetClippingRange(diagonal * 0.1, diagonal * 5.0)
        camera.SetParallelProjection(True)
        renderer.ResetCamera()
        renderer.ResetCameraClippingRange()

    def _current_bounds(self) -> tuple[float, ...] | None:
        """Return the combined bounds of the current volume and mesh actors."""
        bounds: list[tuple[float, ...]] = []
        try:
            if self._volume_actor is not None and self._volume_set:
                bounds.append(self._volume_actor.GetBounds())
            bounds.extend(actor.GetBounds() for _, actor in self._mesh_actors.values())
        except RuntimeError:
            return None

        valid_bounds = [
            item
            for item in bounds
            if item[0] <= item[1] and item[2] <= item[3] and item[4] <= item[5]
        ]
        if not valid_bounds:
            return None
        return (
            min(item[0] for item in valid_bounds),
            max(item[1] for item in valid_bounds),
            min(item[2] for item in valid_bounds),
            max(item[3] for item in valid_bounds),
            min(item[4] for item in valid_bounds),
            max(item[5] for item in valid_bounds),
        )

    def set_mesh(self, mesh: Mesh) -> None:
        """Add a canonical ``Mesh`` without removing meshes already shown."""
        if mesh is None:
            raise ValueError("Viewport3DView.set_mesh requires a non-None Mesh")
        self.set_meshes((*self._meshes, mesh))

    def set_meshes(
        self,
        meshes: Iterable[Mesh],
        *,
        object_ids: Iterable[str] | None = None,
    ) -> None:
        """Reconcile the viewport with exactly the supplied mesh collection.

        ``object_ids`` preserves Scene identity when available. Without
        it, the View falls back to the payload identity for compatibility.
        """
        mesh_sequence = tuple(meshes)
        if any(mesh is None for mesh in mesh_sequence):
            raise ValueError("Viewport3DView.set_meshes requires non-None Mesh values")

        if object_ids is None:
            mesh_keys = tuple(f"mesh-{id(mesh)}" for mesh in mesh_sequence)
        else:
            mesh_keys = tuple(object_ids)
            if len(mesh_keys) != len(mesh_sequence):
                raise ValueError("object_ids must match the number of meshes")
            if len(set(mesh_keys)) != len(mesh_keys):
                raise ValueError("object_ids must be unique")

        _logger.debug(
            "Viewport3D mesh input: view_id=%s count=%d object_ids=%s mesh_ids=%s",
            self.view_id,
            len(mesh_sequence),
            mesh_keys,
            tuple(id(mesh) for mesh in mesh_sequence),
        )

        self._ensure_pipeline()
        self._ensure_interactor_in_layout()

        renderer = self._renderer
        if renderer is None:
            raise RuntimeError("Viewport3DView pipeline was not initialized correctly")

        desired = dict(zip(mesh_keys, mesh_sequence, strict=True))
        mesh_colors = _mesh_colors(tuple(desired))

        current = self._mesh_actors
        added_actors = {
            mesh_key: self._build_mesh_actor(
                mesh,
                color=mesh_colors[mesh_key],
            )
            for mesh_key, mesh in desired.items()
            if mesh_key not in current
        }
        removed_keys = tuple(mesh_key for mesh_key in current if mesh_key not in desired)
        changed = bool(added_actors or removed_keys)

        for mesh_key in removed_keys:
            renderer.RemoveActor(current[mesh_key][1])
        for actor in added_actors.values():
            renderer.AddActor(actor)

        self._mesh_actors = {
            mesh_key: (current[mesh_key] if mesh_key in current else (mesh, added_actors[mesh_key]))
            for mesh_key, mesh in desired.items()
        }
        self._meshes = tuple(desired.values())
        self._mesh = self._meshes[-1] if self._meshes else None

        for mesh_key, (mesh, actor) in self._mesh_actors.items():
            actor.GetProperty().SetColor(*mesh_colors[mesh_key])
            actor.GetProperty().SetOpacity(_MESH_OPACITY)
            if mesh_key not in added_actors:
                continue
            _logger.debug(
                "Viewport3D mesh actor added: view_id=%s object_id=%s mesh_id=%s "
                "actor_id=%s bounds=%s",
                self.view_id,
                mesh_key,
                id(mesh),
                id(actor),
                actor.GetBounds(),
            )
        _logger.debug(
            "Viewport3D mesh reconciled: view_id=%s current=%d desired=%d "
            "added=%d retained=%d removed=%d actor_count=%d renderer_actor_count=%d",
            self.view_id,
            len(current),
            len(desired),
            len(added_actors),
            len(desired) - len(added_actors),
            len(removed_keys),
            len(self._mesh_actors),
            renderer.GetActors().GetNumberOfItems(),
        )

        if changed:
            interactor = self._interactor
            if interactor is not None:
                with contextlib.suppress(RuntimeError):
                    interactor.Initialize()
            self._schedule_initial_render()

    def clear_mesh(self) -> None:
        """Remove every mesh actor from the viewport."""
        renderer = self._renderer
        if renderer is not None:
            for _, actor in self._mesh_actors.values():
                renderer.RemoveActor(actor)
        self._mesh_actors.clear()
        self._meshes = ()
        self._mesh = None
        self._schedule_initial_render()

    def set_preset(self, name: str) -> None:
        """Change the volume rendering preset."""
        self._preset = get_preset(name)
        self._window = self._preset.default_window
        self._level = self._preset.default_level
        if self._volume_property is None or not self._volume_set:
            return
        self._apply_transfer_functions()
        self._schedule_initial_render()

    def set_window_level(self, window: float, level: float) -> None:
        """Adjust the volume window/level (Hounsfield Units)."""
        if window <= 0:
            raise ValueError(f"window must be positive, got {window}")
        self._window = window
        self._level = level
        if self._volume_property is None or not self._volume_set:
            return
        self._apply_transfer_functions()
        self._schedule_initial_render()

    @property
    def preset(self) -> VolumePreset:
        return self._preset

    @property
    def window(self) -> float:
        return self._window

    @property
    def level(self) -> float:
        return self._level

    @property
    def has_volume(self) -> bool:
        return self._volume_set

    @property
    def has_mesh(self) -> bool:
        return bool(self._mesh_actors)

    @property
    def meshes(self) -> tuple[Mesh, ...]:
        """Return the meshes currently rendered by the viewport."""
        return self._meshes

    @property
    def mesh(self) -> Mesh | None:
        """Return the most recently added mesh for backwards compatibility."""
        return self._mesh

    @property
    def renderer(self) -> vtkRenderer | None:
        return self._renderer

    @property
    def volume_actor(self) -> vtkVolume | None:
        return self._volume_actor

    # ----- View API ----------------------------------------------------

    def content_widget(self) -> QWidget:
        """Return the container widget for this view."""
        self._ensure_pipeline()
        self._ensure_container()
        container = self._container
        if container is None:  # pragma: no cover - defensive
            raise RuntimeError("Viewport3DView container was not initialized correctly")
        return container

    def activation_widget(self) -> QWidget:
        """Return the VTK interactor as the activation surface."""
        self._ensure_pipeline()
        interactor = self._interactor
        if interactor is not None:
            return interactor
        return self.content_widget()

    def dispose(self) -> None:
        """Release the VTK pipeline and the Qt widgets. Idempotent."""
        if self._initial_render_timer is not None:
            self._initial_render_timer.stop()
            with contextlib.suppress(RuntimeError, TypeError):
                self._initial_render_timer.timeout.disconnect()
            self._initial_render_timer.deleteLater()
            self._initial_render_timer = None
        self._render_pending = False

        if self._renderer is not None:
            self._renderer.RemoveAllViewProps()
            self._renderer = None

        self._outline_actor = None
        self._volume_actor = None
        self._volume_property = None
        self._volume_attached = False
        self._mesh_actors.clear()
        self._meshes = ()

        if self._interactor is not None:
            with contextlib.suppress(RuntimeError):
                self._interactor.Finalize()  # type: ignore[no-untyped-call]
            self._interactor.setParent(None)
            self._interactor.deleteLater()
            self._interactor = None

        if self._container is not None:
            self._container.setParent(None)
            self._container.deleteLater()
            self._container = None

        self._vtk_image_data = None
        self._volume = None
        self._mesh = None
        self._volume_set = False

    # ----- Internal helpers -------------------------------------------

    def _ensure_pipeline(self) -> None:
        """Create the renderer, interactor, volume, and render timer on first use."""
        if self._interactor is not None:
            return

        from cranioz.infrastructure.rendering.qt_opengl_config import (  # noqa: PLC0415
            configure_vtk_qt_backend,
        )

        configure_vtk_qt_backend()

        from vtkmodules.qt.QVTKRenderWindowInteractor import (  # noqa: PLC0415
            QVTKRenderWindowInteractor,
        )

        interactor = QVTKRenderWindowInteractor()  # type: ignore[no-untyped-call]
        renderer = vtkRenderer()
        renderer.SetBackground(0.1, 0.1, 0.2)
        interactor.GetRenderWindow().AddRenderer(renderer)  # type: ignore[no-untyped-call]

        volume_property = vtkVolumeProperty()
        volume_property.SetInterpolationTypeToLinear()
        volume_property.ShadeOn()
        volume_property.SetAmbient(0.2)
        volume_property.SetDiffuse(0.8)
        volume_property.SetSpecular(0.2)
        volume_property.SetSpecularPower(10.0)

        volume_actor = vtkVolume()
        volume_actor.SetProperty(volume_property)
        renderer.AddVolume(volume_actor)
        self._volume_attached = True

        timer = QTimer()
        timer.setSingleShot(True)
        timer.timeout.connect(self._initial_render)

        self._interactor = interactor
        self._renderer = renderer
        self._volume_property = volume_property
        self._volume_actor = volume_actor
        self._initial_render_timer = timer

        self._ensure_container()

    def _ensure_container(self) -> None:
        """Create the Qt container widget once. Idempotent."""
        if self._container is not None:
            return

        container = QWidget()
        container.setObjectName(f"viewport_3d.view.{self.view_id}")
        container.setMinimumSize(200, 150)

        container_layout = QVBoxLayout(container)
        container_layout.setContentsMargins(0, 0, 0, 0)
        container_layout.setSpacing(0)

        self._container = container

    def _ensure_interactor_in_layout(self) -> None:
        """Add the interactor to the container's layout, once."""
        container = self._container
        interactor = self._interactor
        if container is None or interactor is None:  # pragma: no cover - defensive
            return

        container_layout: QLayout | None = container.layout()
        if container_layout is None:  # pragma: no cover - defensive
            return

        if container_layout.indexOf(interactor) == -1:
            container_layout.addWidget(interactor)

    def _build_outline_actor(self) -> vtkActor:
        """Build a bounding-box outline for the current volume."""
        outline = vtkOutlineFilter()
        outline.SetInputData(self._vtk_image_data)

        mapper = vtkPolyDataMapper()
        mapper.SetInputConnection(outline.GetOutputPort())

        actor = vtkActor()
        actor.SetMapper(mapper)
        actor.GetProperty().SetColor(0.9, 0.9, 0.9)
        actor.GetProperty().SetLineWidth(2.0)
        if self._renderer is not None:
            self._renderer.AddActor(actor)
        return actor

    @staticmethod
    def _build_mesh_actor(
        mesh: Mesh,
        *,
        color: tuple[float, float, float],
    ) -> vtkActor:
        """Build a VTK actor for one canonical mesh."""
        mapper = vtkPolyDataMapper()
        mapper.SetInputData(mesh_to_polydata(mesh))

        actor = vtkActor()
        actor.SetMapper(mapper)
        actor.GetProperty().SetColor(*color)
        actor.GetProperty().SetOpacity(_MESH_OPACITY)
        actor.GetProperty().SetEdgeVisibility(False)
        return actor

    def _apply_transfer_functions(self) -> None:
        """Apply the current preset and window/level to the volume property."""
        volume_property = self._volume_property
        if volume_property is None:  # pragma: no cover - defensive
            return

        color = vtkColorTransferFunction()
        opacity = vtkPiecewiseFunction()

        if self._volume is not None and not self._volume.is_hu_calibrated:
            p1, p99 = np.percentile(self._volume.data, [1, 99])

            color.AddRGBPoint(p1, 0.0, 0.0, 0.0)
            color.AddRGBPoint(p1 + (p99 - p1) * 0.3, 0.2, 0.2, 0.2)
            color.AddRGBPoint(p1 + (p99 - p1) * 0.7, 0.8, 0.7, 0.6)
            color.AddRGBPoint(p99, 1.0, 1.0, 1.0)

            opacity.AddPoint(p1, 0.0)
            opacity.AddPoint(p1 + (p99 - p1) * 0.2, 0.0)
            opacity.AddPoint(p1 + (p99 - p1) * 0.5, 0.15)
            opacity.AddPoint(p99, 0.9)
        else:
            for color_point in self._preset.color_points:
                color.AddRGBPoint(
                    color_point.scalar,
                    color_point.r,
                    color_point.g,
                    color_point.b,
                )

            for opacity_point in self._preset.opacity_points:
                opacity.AddPoint(opacity_point.scalar, opacity_point.opacity)

        volume_property.SetColor(color)
        volume_property.SetScalarOpacity(opacity)
        volume_property.SetScalarOpacityUnitDistance(1.0)

    def toolbar_specs(self) -> list[ToolbarSpec]:
        """Return the View-level Toolbar specs.

        Block 5.5: temporarily returns an empty list to remove the
        visual noise of the Log/Toggle buttons in the prototype.
        """
        return []

        # Original specs (uncomment to re-enable):
        # return [
        #     ToolbarSpec(
        #         toolbar_id=f"toolbar.{self.view_id}.tools",
        #         title="3D Tools",
        #         orientation=ToolbarOrientation.VERTICAL,
        #         position=ToolbarPosition.LEFT,
        #         tool_ids=("tool.log",),
        #         visibility_mode=ToolbarVisibilityMode.ACTIVE_ONLY,
        #     )
        # ]

    def control_panel_specs(self) -> list[ToolbarSpec]:
        """Return the View-level control panel specs.

        Block 5.5: temporarily returns an empty list (see above).
        """
        return []

        # Original specs (uncomment to re-enable):
        # return [
        #     ToolbarSpec(
        #         toolbar_id=f"toolbar.{self.view_id}.display",
        #         title="3D Display",
        #         orientation=ToolbarOrientation.VERTICAL,
        #         position=ToolbarPosition.RIGHT,
        #         tool_ids=("tool.toggle",),
        #         visibility_mode=ToolbarVisibilityMode.ACTIVE_ONLY,
        #     )
        # ]


def _mesh_colors(mesh_keys: Iterable[str]) -> dict[str, tuple[float, float, float]]:
    """Assign distinct palette colors to the active set of Scene objects."""
    used_indexes: set[int] = set()
    colors: dict[str, tuple[float, float, float]] = {}
    for mesh_key in mesh_keys:
        index = zlib.crc32(mesh_key.encode("utf-8")) % len(_MESH_COLORS)
        while index in used_indexes and len(used_indexes) < len(_MESH_COLORS):
            index = (index + 1) % len(_MESH_COLORS)
        used_indexes.add(index)
        colors[mesh_key] = _MESH_COLORS[index]
    return colors
