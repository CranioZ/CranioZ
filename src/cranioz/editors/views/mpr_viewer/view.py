"""MPRView — a 2D MPR view (axial, coronal, or sagittal).

All three planes are rendered through ``vtkImageReslice`` (a pure data
filter, no render window). The reslicer is configured with an explicit
physical output direction, so its arrays are already in final display
orientation:

- Axial: shape ``(display_height, display_width)``; for a standard DICOM
  series this is ``(ny, nx)``.
- Coronal: shape ``(nz, nx)``.
- Sagittal: shape ``(nz, ny)``.

The final displayed image is oriented so that axial has +Y at the top,
coronal and sagittal have +Z at the top, and the in-plane x-axis grows
to the screen-right.

Contracts proven empirically against the Phase 4A reference phantom:

- Axial:    ``arr == np.flipud(volume.data[k].T)``    (proven k=2, k=5)
- Coronal:  ``arr == np.flipud(volume.data[:, j, :])`` (proven j=2, j=8)
- Sagittal: ``arr == np.flipud(volume.data[:, :, i])`` (proven i=2, i=11)

See ``vtk_image_reslice_investigation.md`` §3.1, §3.1.1, §3.1.2;
``mpr_contract_decision_input.md`` §2.4; and
``tests/integration/imaging/test_reference_phantom_orientation.py``.

Architectural notes:

- **All three planes are VTK-resliced**. The adapter
  (``VtkImageAdapter``) already applied ``SetDirectionMatrix(direction)``
  to the ``vtkImageData``. The reslice axes MUST therefore be derived
  from the same direction matrix, or the result is a double rotation
  (see ``vtk_image_reslice_investigation.md`` §3.1). The slice origin
  is advanced along the volume's physical normal, not along a world
  axis, so oblique volumes are handled correctly.

- **Window/level remains unchanged**. The reslice migration only
  replaces the source of ``slice_data``; the final layout transform is
  limited to the presentation boundary.

- **Display direction is explicit**. ``SetOutputDirection`` controls the
  physical screen right, down, and slice-normal axes before the reslice
  executes. No plane-specific transpose or flip is applied after the
  filter. The Phase 4A phantom and standard-DICOM tests prove the final
  marker rows and columns.

- **3D is VTK**. ``Viewport3DView`` continues to use VTK volume
  rendering. The main_window entry point configures ``QSurfaceFormat``
  with the Compatibility Profile so the 3D view works.

The display plane is locked: the user cannot pan, zoom, or rotate
the image. Navigation between slices is done via the slider at the
bottom of the widget. The slider value is kept in sync with the
current slice index.

Block 5.5 note: the View-level Toolbars (Tools on the LEFT,
Display on the RIGHT) are temporarily disabled to reduce visual
noise in the prototype. ``toolbar_specs()`` and
``control_panel_specs()`` return empty lists, so
``ViewLayoutRenderer`` short-circuits and does not materialize
them. Re-enabling them is a one-line change (return the specs
lists instead of ``[]``).

See ADR-0013 §2.3, scene.md §24, medical-imaging-infrastructure.md
§11.1 and §11.2, vtk_image_reslice_investigation.md §3.1, §3.1.1,
§3.1.2 and §6, mpr_contract_decision_input.md §2.4.
"""

from __future__ import annotations

import logging
from typing import cast

import numpy as np
from PySide6.QtCore import QObject, Qt, Signal, SignalInstance
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QSlider,
    QVBoxLayout,
    QWidget,
)
from vtkmodules.util.numpy_support import vtk_to_numpy
from vtkmodules.vtkImagingCore import vtkImageReslice

from cranioz.domain.imaging.volume import Volume
from cranioz.editors.core.view.view import View
from cranioz.infrastructure.visualization.vtk_image_adapter import VtkImageAdapter
from cranioz.ui.toolbars.specification import ToolbarSpec

_logger = logging.getLogger(__name__)

_AXIAL = 2
_CORONAL = 1
_SAGITTAL = 0

_ORIENTATION_BY_TYPE = {
    "axial": _AXIAL,
    "coronal": _CORONAL,
    "sagittal": _SAGITTAL,
}


class _MPRSignals(QObject):
    """QObject that hosts the MPRView's signals.

    The MPRView itself inherits from View (which uses ABCMeta) and
    cannot also inherit from QObject (metaclass conflict). This tiny
    QObject is composed into MPRView and exposes the signals.
    """

    slice_changed = Signal(int)


class MPRView(View):
    """A 2D MPR view backed by VTK ``vtkImageReslice`` for all planes."""

    def __init__(
        self,
        view_id: str = "view.mpr_axial",
        view_type: str = "axial",
    ) -> None:
        super().__init__(view_id=view_id, view_type=view_type)
        if view_type not in _ORIENTATION_BY_TYPE:
            raise ValueError(
                f"MPRView.view_type must be one of "
                f"{sorted(_ORIENTATION_BY_TYPE)!r}, got {view_type!r}"
            )

        self._signals = _MPRSignals()

        self._volume: Volume | None = None
        self._volume_set = False
        self._slice_index = 0
        self._max_slice = 0

        self._container: QWidget | None = None
        self._image_label: QLabel | None = None
        self._slider: QSlider | None = None
        self._slice_label: QLabel | None = None

    @property
    def slice_changed(self) -> SignalInstance:
        return self._signals.slice_changed

    def set_volume(self, volume: Volume) -> None:
        if volume is None:
            raise ValueError("MPRView.set_volume requires a non-None Volume")

        self._ensure_container()

        self._volume = volume
        orientation = _ORIENTATION_BY_TYPE[self.view_type]
        dims = volume.dimensions  # (nx, ny, nz)
        if orientation == _AXIAL:
            self._max_slice = dims[2] - 1
        elif orientation == _CORONAL:
            self._max_slice = dims[1] - 1
        else:  # SAGITTAL
            self._max_slice = dims[0] - 1

        self._slice_index = self._max_slice // 2
        self._update_slider_range()
        self._volume_set = True

        self._render_slice()

    @property
    def has_volume(self) -> bool:
        return self._volume_set

    @property
    def slice_index(self) -> int:
        return self._slice_index

    @property
    def max_slice(self) -> int:
        return self._max_slice

    def set_slice(self, index: int) -> None:
        if not self._volume_set:
            return
        new_index = max(0, min(index, self._max_slice))
        if new_index == self._slice_index:
            return
        self._slice_index = new_index
        self._render_slice()
        self._sync_slider()
        self._sync_label()
        self._signals.slice_changed.emit(new_index)

    def get_slice(self) -> int:
        return self._slice_index

    def get_max_slice(self) -> int:
        return self._max_slice

    def content_widget(self) -> QWidget:
        self._ensure_container()
        container = self._container
        if container is None:
            raise RuntimeError("MPRView container was not initialized correctly")
        return container

    def dispose(self) -> None:
        if self._container is not None:
            self._container.setParent(None)
            self._container.deleteLater()
            self._container = None
        self._volume = None
        self._volume_set = False
        self._slider = None
        self._slice_label = None
        self._image_label = None

    # ----- Slice extraction ----------------------------------------

    def _reslice_slice(self, volume: Volume, plane: str) -> np.ndarray:
        """Extract one plane directly in its final QImage orientation.

        VTK expects ``SetOutputDirection`` for reslicing images that have a
        ``DirectionMatrix``. The output extent selects one slice while
        preserving the physical output origin, unlike
        ``SetOutputDimensionality(2)`` which forces the output Z coordinate
        to zero.
        """
        geometry = volume.geometry
        direction = geometry.direction_array
        spacing = geometry.spacing_array
        dimensions = geometry.dimensions

        right, down, normal, slice_axis = self._display_basis(volume, plane)

        slice_index = self._slice_index
        axis_size = dimensions[slice_axis]
        if not (0 <= slice_index < axis_size):
            raise ValueError(
                f"{plane} slice_index {slice_index} out of bounds for axis size {axis_size}"
            )

        slice_corners = self._slice_corner_points(volume, slice_axis, slice_index)
        right_coordinates = slice_corners @ right
        down_coordinates = slice_corners @ down
        right_min = float(np.min(right_coordinates))
        down_min = float(np.min(down_coordinates))
        right_spacing = self._projected_spacing(direction, spacing, right)
        down_spacing = self._projected_spacing(direction, spacing, down)
        width = int(np.rint((np.max(right_coordinates) - right_min) / right_spacing)) + 1
        height = int(np.rint((np.max(down_coordinates) - down_min) / down_spacing)) + 1

        output_direction = np.column_stack((right, down, normal))
        normal_coordinate = float(np.mean(slice_corners @ normal))
        output_origin = right * right_min + down * down_min + normal * normal_coordinate

        reslice = vtkImageReslice()
        reslice.SetInputData(VtkImageAdapter().to_vtk(volume))
        reslice.SetInterpolationModeToNearestNeighbor()
        reslice.SetBackgroundLevel(0.0)
        reslice.SetOutputExtent(
            0,
            width - 1,
            0,
            height - 1,
            0,
            0,
        )
        reslice.SetOutputSpacing(
            right_spacing,
            down_spacing,
            self._projected_spacing(direction, spacing, normal),
        )
        reslice.SetOutputOrigin(*output_origin)
        reslice.SetOutputDirection(
            float(output_direction[0, 0]),
            float(output_direction[0, 1]),
            float(output_direction[0, 2]),
            float(output_direction[1, 0]),
            float(output_direction[1, 1]),
            float(output_direction[1, 2]),
            float(output_direction[2, 0]),
            float(output_direction[2, 1]),
            float(output_direction[2, 2]),
        )
        reslice.Update()

        out = reslice.GetOutput()
        scalars = out.GetPointData().GetScalars()
        if scalars is None:
            raise RuntimeError("vtkImageReslice produced no scalars")

        flat = vtk_to_numpy(scalars)  # type: ignore[no-untyped-call]
        data = cast(np.ndarray, flat).reshape((height, width))
        _logger.debug(
            "MPR reslice plane=%s index=%d shape=%s right=%s down=%s normal=%s",
            plane,
            slice_index,
            data.shape,
            right,
            down,
            normal,
        )
        return data

    @staticmethod
    def _display_basis(
        volume: Volume,
        plane: str,
    ) -> tuple[np.ndarray, np.ndarray, np.ndarray, int]:
        """Return physical right, down, normal, and slice axis for a plane."""
        direction = volume.geometry.direction_array
        if plane == "axial":
            right_want = np.array([-1.0, 0.0, 0.0])
            up_want = np.array([0.0, 1.0, 0.0])
            normal = direction[:, 2]
            slice_axis = 2
        elif plane == "coronal":
            right_want = direction[:, 0]
            up_want = np.array([0.0, 0.0, 1.0])
            normal = direction[:, 1]
            slice_axis = 1
        elif plane == "sagittal":
            right_want = direction[:, 1]
            up_want = np.array([0.0, 0.0, 1.0])
            normal = direction[:, 0]
            slice_axis = 0
        else:
            raise ValueError(f"unsupported MPR plane: {plane!r}")

        normal = normal / np.linalg.norm(normal)
        up = up_want - np.dot(up_want, normal) * normal
        up = up / np.linalg.norm(up)
        right = right_want - np.dot(right_want, normal) * normal
        right -= np.dot(right, up) * up
        right = right / np.linalg.norm(right)
        return right, -up, normal, slice_axis

    @staticmethod
    def _projected_spacing(
        direction: np.ndarray,
        spacing: np.ndarray,
        target: np.ndarray,
    ) -> float:
        """Return voxel spacing projected onto a physical screen axis."""
        alignments = np.abs(direction.T @ target)
        axis = int(np.argmax(alignments))
        projected = float(spacing[axis] * alignments[axis])
        if projected <= 1e-12:
            raise RuntimeError(f"cannot project voxel spacing onto {target}")
        return projected

    @staticmethod
    def _slice_corner_points(
        volume: Volume,
        slice_axis: int,
        slice_index: int,
    ) -> np.ndarray:
        """Return the four physical corners of one voxel-axis slice."""
        geometry = volume.geometry
        dimensions = geometry.dimensions
        index_ranges = [
            (0, dimensions[0] - 1),
            (0, dimensions[1] - 1),
            (0, dimensions[2] - 1),
        ]
        index_ranges[slice_axis] = (slice_index, slice_index)
        corner_indices = np.array(
            [(i, j, k) for i in index_ranges[0] for j in index_ranges[1] for k in index_ranges[2]],
            dtype=np.float64,
        )
        points = (
            geometry.origin_array
            + (corner_indices * geometry.spacing_array) @ geometry.direction_array.T
        )
        return cast(np.ndarray, points)

    def _axial_slice_via_reslice(self, volume: Volume) -> np.ndarray:
        """Extract the current axial slice through ``vtkImageReslice``.

        Returns a NumPy array of shape ``(display_height, display_width)``
        in the final axial display orientation (top = +Y anterior,
        screen-right = -X patient-left).

        For the Phase 4A reference phantom, ``arr`` equals
        ``np.flipud(volume.data[k].T)`` exactly. No render window is
        involved; this is a pure data filter.
        """
        return self._reslice_slice(volume, "axial")

    def _coronal_slice_via_reslice(self, volume: Volume) -> np.ndarray:
        """Extract the current coronal slice through ``vtkImageReslice``.

        Returns a NumPy array of shape ``(nz, nx)`` in the final coronal
        display orientation. The mapping from voxel index to output array
        is ``arr == np.flipud(volume.data[:, j, :])``, proven
        empirically against the Phase 4A reference phantom at ``j=2`` and
        ``j=8``. See ``vtk_image_reslice_investigation.md`` §3.1.1.

        The output direction and single-slice extent are configured by
        :meth:`_reslice_slice`. No render window is involved.
        """
        return self._reslice_slice(volume, "coronal")

    def _sagittal_slice_via_reslice(self, volume: Volume) -> np.ndarray:
        """Extract the current sagittal slice through ``vtkImageReslice``.

        Returns a NumPy array of shape ``(nz, ny)`` in the final sagittal
        display orientation. The mapping from voxel index to output array
        is ``arr == np.flipud(volume.data[:, :, i])``, proven
        empirically against the Phase 4A reference phantom at ``i=2`` and
        ``i=11`` (``i=7`` is a phantom symmetry and is not
        discriminating). See ``vtk_image_reslice_investigation.md``
        §3.1.2.

        The output direction and single-slice extent are configured by
        :meth:`_reslice_slice`. No render window is involved.
        """
        return self._reslice_slice(volume, "sagittal")

    def _render_slice(self) -> None:
        volume = self._volume
        image_label = self._image_label
        if volume is None or image_label is None:
            return

        plane = self.view_type
        display_data = self._reslice_slice(volume, plane)

        if display_data.size == 0:
            return

        # Window/level by percentiles (1% and 99%).
        p1, p99 = np.percentile(display_data, [1, 99])
        if p99 <= p1:
            p99 = p1 + 1.0
        arr = display_data.astype(np.float32)
        arr = np.clip((arr - p1) / (p99 - p1), 0.0, 1.0)
        arr = np.ascontiguousarray(arr * 255.0, dtype=np.uint8)

        height, width = arr.shape
        q_image = QImage(
            arr.tobytes(),
            width,
            height,
            arr.strides[0],
            QImage.Format.Format_Grayscale8,
        )
        pixmap = QPixmap.fromImage(q_image)
        image_label.setPixmap(pixmap)

    def _update_slider_range(self) -> None:
        slider = self._slider
        if slider is None:
            return
        slider.blockSignals(True)
        slider.setMinimum(0)
        slider.setMaximum(self._max_slice)
        slider.setValue(self._slice_index)
        slider.blockSignals(False)
        self._sync_label()

    def _sync_slider(self) -> None:
        slider = self._slider
        if slider is None:
            return
        slider.blockSignals(True)
        slider.setValue(self._slice_index)
        slider.blockSignals(False)

    def _sync_label(self) -> None:
        label = self._slice_label
        if label is None:
            return
        label.setText(f"{self._slice_index + 1} / {self._max_slice + 1}")

    def _on_slider_value_changed(self, value: int) -> None:
        if not self._volume_set:
            return
        self.set_slice(value)

    def _ensure_container(self) -> None:
        if self._container is not None:
            return

        container = QWidget()
        container.setObjectName(f"mpr.view.{self.view_id}")
        container.setMinimumSize(1, 1)

        outer_layout = QVBoxLayout(container)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.setSpacing(0)

        image_label = QLabel()
        image_label.setObjectName(f"mpr.view.{self.view_id}.image")
        image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        image_label.setStyleSheet("background-color: black;")
        image_label.setMinimumSize(1, 1)

        slider_row = QWidget()
        slider_row.setObjectName(f"mpr.view.{self.view_id}.slider_row")
        slider_row.setFixedHeight(28)
        slider_layout = QHBoxLayout(slider_row)
        slider_layout.setContentsMargins(8, 2, 8, 2)
        slider_layout.setSpacing(8)

        slice_label = QLabel("0 / 0")
        slice_label.setObjectName(f"mpr.view.{self.view_id}.slice_label")
        slice_label.setMinimumWidth(60)
        slice_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        slider = QSlider(Qt.Orientation.Horizontal)
        slider.setObjectName(f"mpr.view.{self.view_id}.slider")
        slider.setMinimum(0)
        slider.setMaximum(0)
        slider.setValue(0)
        slider.setSingleStep(1)
        slider.setPageStep(10)
        slider.valueChanged.connect(self._on_slider_value_changed)

        slider_layout.addWidget(slice_label)
        slider_layout.addWidget(slider, stretch=1)

        outer_layout.addWidget(image_label, stretch=1)
        outer_layout.addWidget(slider_row, stretch=0)

        self._container = container
        self._image_label = image_label
        self._slice_label = slice_label
        self._slider = slider

    def toolbar_specs(self) -> list[ToolbarSpec]:
        """Return the View-level Toolbar specs.

        Block 5.5: temporarily returns an empty list to remove the
        visual noise of the Log/Toggle buttons in the prototype.
        Re-enabling them is a one-line change (return the original
        specs list).
        """
        return []

        # Original specs (uncomment to re-enable):
        # return [
        #     ToolbarSpec(
        #         toolbar_id=f"toolbar.{self.view_id}.tools",
        #         title=f"{self.view_type.capitalize()} Tools",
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
        #         title=f"{self.view_type.capitalize()} Display",
        #         orientation=ToolbarOrientation.VERTICAL,
        #         position=ToolbarPosition.RIGHT,
        #         tool_ids=("tool.toggle",),
        #         visibility_mode=ToolbarVisibilityMode.ACTIVE_ONLY,
        #     )
        # ]

    # ----- Activation ----------------------------------------------

    def activation_widget(self) -> QWidget:
        """Return the widget that receives activation events."""
        return self.content_widget()
