"""MPRView — a 2D MPR view (axial, coronal, or sagittal).

All three planes are rendered through ``vtkImageReslice`` (a pure data
filter, no render window). The output is **RAS-aligned**:

- Axial: image top = +Y (anterior), screen-right = -X (patient-left).
  Mapping: ``arr[nx - 1 - i, j]``, shape ``(nx, ny)``.
- Coronal: image top = +Z (superior), screen-right = physical direction
  of ``direction[:, 0]``. Mapping: ``arr[nx - 1 - i, k]``, shape
  ``(nx, nz)``.
- Sagittal: image top = +Z (superior), screen-right = physical direction
  of ``direction[:, 1]``. Mapping: ``arr[ny - 1 - j, k]``, shape
  ``(ny, nz)``.

Contracts proven empirically against the Phase 4A reference phantom:

- Axial:    ``arr == np.flipud(volume.data[k].T)``     (proven k=2, k=5)
- Coronal:  ``arr == np.flipud(volume.data[:, j, :].T)`` (proven j=2, j=8)
- Sagittal: ``arr == np.flipud(volume.data[:, :, i].T)`` (proven i=2, i=11)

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

- **Window/level and QImage conversion are unchanged**. The migration
  only replaces the source of ``slice_data`` for each plane.

- **TODO (Conversa 3)**: the ``QImage.flipped(Vertical)`` step in
  ``_render_slice`` must be revisited for all three RAS planes. A
  RAS-aligned axial image has its top at +Y; RAS-aligned coronal and
  sagittal images have their top at +Z. The shared vertical flip was
  chosen for the previous index-aligned convention and may be correct
  for one plane and wrong for the others (or wrong for all). Validate
  with the phantom or a real volume and a UI test before changing.
  See ``next_steps.md`` §10 item 2. Intentionally NOT changed in this
  delivery because the display layer is outside the reslice-migration
  scope.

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

    def _axial_slice_via_reslice(self, volume: Volume) -> np.ndarray:
        """Extract the current axial slice through ``vtkImageReslice``.

        Returns a NumPy array of shape ``(nx, ny)`` in the **RAS-aligned**
        axial orientation. The mapping from voxel index to output array is
        ``arr[nx - 1 - i, j]``, which corresponds to the standard
        radiological axial view (top = +Y anterior, screen-right = -X
        patient-left).

        This was confirmed empirically against the Phase 4A reference
        phantom: for every slice ``k``, the reslice output equals
        ``np.flipud(volume.data[k].T)`` exactly. See
        ``vtk_image_reslice_investigation.md`` §3.1 and §6, and
        ``mpr_contract_decision_input.md`` §2.4.

        Contract (see ``vtk_image_reslice_investigation.md`` §3.1 and the
        reference script
        ``scripts/debug/dicom/2D/vtk/debug_render_reslice.py``):

        - The reslice axes MUST be derived from the same direction matrix
          that ``VtkImageAdapter`` applied to the ``vtkImageData``.
        - Use ``SetResliceAxesDirectionCosines`` + ``SetResliceAxesOrigin``,
          not a 4x4 ``SetResliceAxes`` matrix combined with
          ``SetOutputOrigin``/``SetOutputSpacing``/``SetOutputExtent``/
          ``SetOutputDirection``. That combination produces a hybrid
          coordinate space on VTK 9.7 when the input has a
          ``DirectionMatrix`` and yields an empty or misaligned slice.
        - ``SetOutputDimensionality(2)`` extracts a single slice.
        - The slice origin is advanced along the volume's physical
          normal (``direction[:, 2]``), not along the world Z axis, so
          oblique volumes are handled correctly.
        - No render window is involved; this is a pure data filter.

        The W/L and QImage conversion remain outside this helper and are
        unchanged.
        """
        adapter = VtkImageAdapter()
        image = adapter.to_vtk(volume)

        geometry = volume.geometry
        direction = geometry.direction_array
        origin = geometry.origin_array
        spacing = geometry.spacing_array
        _, _, nz = geometry.dimensions

        slice_index = self._slice_index
        if not (0 <= slice_index < nz):
            raise ValueError(f"axial slice_index {slice_index} out of bounds for nz={nz}")

        # Direction cosines: columns of D are the physical directions of
        # the volume's X, Y, Z index axes. The reslice plane uses the
        # volume's X and Y columns as in-plane axes and Z as the normal,
        # matching the already-rotated vtkImageData.
        x_axis = direction[:, 0]
        y_axis = direction[:, 1]
        normal = direction[:, 2]

        reslice = vtkImageReslice()
        reslice.SetInputData(image)
        reslice.SetOutputDimensionality(2)
        reslice.SetInterpolationModeToNearestNeighbor()
        reslice.SetBackgroundLevel(0.0)
        reslice.SetResliceAxesDirectionCosines(
            float(x_axis[0]),
            float(x_axis[1]),
            float(x_axis[2]),
            float(y_axis[0]),
            float(y_axis[1]),
            float(y_axis[2]),
            float(normal[0]),
            float(normal[1]),
            float(normal[2]),
        )

        # Physical position of the axial slice: the volume origin is
        # advanced along the physical normal by slice_index * spacing_z.
        # For identity Z-direction this is origin[2] + k * spacing[2];
        # for oblique volumes it is the correct general form.
        slice_origin = origin + slice_index * spacing[2] * normal
        reslice.SetResliceAxesOrigin(
            float(slice_origin[0]),
            float(slice_origin[1]),
            float(slice_origin[2]),
        )
        reslice.Update()

        out = reslice.GetOutput()
        scalars = out.GetPointData().GetScalars()
        if scalars is None:
            raise RuntimeError("vtkImageReslice produced no scalars")

        dims_out = out.GetDimensions()
        # vtkImageReslice with direction cosines + origin returns the
        # slice in (dims_out[0]=nx, dims_out[1]=ny, 1) order. The
        # NumPy buffer is contiguous with dims_out[0] varying fastest,
        # so reshape((dims_out[1], dims_out[0])) produces the
        # RAS-aligned (nx, ny) image, which equals
        # np.flipud(volume.data[k].T).
        rows = int(dims_out[1])
        cols = int(dims_out[0])
        flat = vtk_to_numpy(scalars)  # type: ignore[no-untyped-call]
        arr = cast(np.ndarray, flat).reshape((rows, cols))
        return arr

    def _coronal_slice_via_reslice(self, volume: Volume) -> np.ndarray:
        """Extract the current coronal slice through ``vtkImageReslice``.

        Returns a NumPy array of shape ``(nx, nz)`` in the **RAS-aligned**
        coronal orientation. The mapping from voxel index to output array
        is ``arr == np.flipud(volume.data[:, j, :].T)``, proven
        empirically against the Phase 4A reference phantom at ``j=2`` and
        ``j=8``. See ``vtk_image_reslice_investigation.md`` §3.1.1.

        Contract (same adapter↔reslicer rule as the axial plane, §3.1):

        - The reslice axes MUST be derived from the same direction matrix
          that ``VtkImageAdapter`` applied to the ``vtkImageData``.
        - ``x_axis = direction[:, 0]`` (in-plane horizontal, index i).
        - ``y_axis = direction[:, 2]`` (in-plane vertical, index k).
        - ``normal = direction[:, 1]`` (slice normal, index j).
        - The slice origin is ``origin + j * spacing[1] * normal``, so
          oblique volumes are handled correctly.
        - No render window is involved; this is a pure data filter.

        The W/L and QImage conversion remain outside this helper and are
        unchanged.
        """
        adapter = VtkImageAdapter()
        image = adapter.to_vtk(volume)

        geometry = volume.geometry
        direction = geometry.direction_array
        origin = geometry.origin_array
        spacing = geometry.spacing_array
        _, ny, _ = geometry.dimensions

        slice_index = self._slice_index
        if not (0 <= slice_index < ny):
            raise ValueError(f"coronal slice_index {slice_index} out of bounds for ny={ny}")

        x_axis = direction[:, 0]
        y_axis = direction[:, 2]
        normal = direction[:, 1]

        reslice = vtkImageReslice()
        reslice.SetInputData(image)
        reslice.SetOutputDimensionality(2)
        reslice.SetInterpolationModeToNearestNeighbor()
        reslice.SetBackgroundLevel(0.0)
        reslice.SetResliceAxesDirectionCosines(
            float(x_axis[0]),
            float(x_axis[1]),
            float(x_axis[2]),
            float(y_axis[0]),
            float(y_axis[1]),
            float(y_axis[2]),
            float(normal[0]),
            float(normal[1]),
            float(normal[2]),
        )

        slice_origin = origin + slice_index * spacing[1] * normal
        reslice.SetResliceAxesOrigin(
            float(slice_origin[0]),
            float(slice_origin[1]),
            float(slice_origin[2]),
        )
        reslice.Update()

        out = reslice.GetOutput()
        scalars = out.GetPointData().GetScalars()
        if scalars is None:
            raise RuntimeError("vtkImageReslice produced no scalars")

        dims_out = out.GetDimensions()
        rows = int(dims_out[1])
        cols = int(dims_out[0])
        flat = vtk_to_numpy(scalars)  # type: ignore[no-untyped-call]
        arr = cast(np.ndarray, flat).reshape((rows, cols))
        return arr

    def _sagittal_slice_via_reslice(self, volume: Volume) -> np.ndarray:
        """Extract the current sagittal slice through ``vtkImageReslice``.

        Returns a NumPy array of shape ``(ny, nz)`` in the **RAS-aligned**
        sagittal orientation. The mapping from voxel index to output array
        is ``arr == np.flipud(volume.data[:, :, i].T)``, proven
        empirically against the Phase 4A reference phantom at ``i=2`` and
        ``i=11`` (``i=7`` is a phantom symmetry and is not
        discriminating). See ``vtk_image_reslice_investigation.md``
        §3.1.2.

        Contract (same adapter↔reslicer rule as the axial and coronal
        planes, §3.1 and §3.1.1):

        - The reslice axes MUST be derived from the same direction matrix
          that ``VtkImageAdapter`` applied to the ``vtkImageData``.
        - ``x_axis = direction[:, 1]`` (in-plane horizontal, index j).
        - ``y_axis = direction[:, 2]`` (in-plane vertical, index k).
        - ``normal = direction[:, 0]`` (slice normal, index i).
        - The slice origin is ``origin + i * spacing[0] * normal``, so
          oblique volumes are handled correctly.
        - No render window is involved; this is a pure data filter.

        The W/L and QImage conversion remain outside this helper and are
        unchanged.
        """
        adapter = VtkImageAdapter()
        image = adapter.to_vtk(volume)

        geometry = volume.geometry
        direction = geometry.direction_array
        origin = geometry.origin_array
        spacing = geometry.spacing_array
        nx, _, _ = geometry.dimensions

        slice_index = self._slice_index
        if not (0 <= slice_index < nx):
            raise ValueError(f"sagittal slice_index {slice_index} out of bounds for nx={nx}")

        x_axis = direction[:, 1]
        y_axis = direction[:, 2]
        normal = direction[:, 0]

        reslice = vtkImageReslice()
        reslice.SetInputData(image)
        reslice.SetOutputDimensionality(2)
        reslice.SetInterpolationModeToNearestNeighbor()
        reslice.SetBackgroundLevel(0.0)
        reslice.SetResliceAxesDirectionCosines(
            float(x_axis[0]),
            float(x_axis[1]),
            float(x_axis[2]),
            float(y_axis[0]),
            float(y_axis[1]),
            float(y_axis[2]),
            float(normal[0]),
            float(normal[1]),
            float(normal[2]),
        )

        slice_origin = origin + slice_index * spacing[0] * normal
        reslice.SetResliceAxesOrigin(
            float(slice_origin[0]),
            float(slice_origin[1]),
            float(slice_origin[2]),
        )
        reslice.Update()

        out = reslice.GetOutput()
        scalars = out.GetPointData().GetScalars()
        if scalars is None:
            raise RuntimeError("vtkImageReslice produced no scalars")

        dims_out = out.GetDimensions()
        rows = int(dims_out[1])
        cols = int(dims_out[0])
        flat = vtk_to_numpy(scalars)  # type: ignore[no-untyped-call]
        arr = cast(np.ndarray, flat).reshape((rows, cols))
        return arr

    def _render_slice(self) -> None:
        volume = self._volume
        image_label = self._image_label
        if volume is None or image_label is None:
            return

        orientation = _ORIENTATION_BY_TYPE[self.view_type]
        if orientation == _AXIAL:
            slice_data = self._axial_slice_via_reslice(volume)
        elif orientation == _CORONAL:
            slice_data = self._coronal_slice_via_reslice(volume)
        else:  # SAGITTAL
            slice_data = self._sagittal_slice_via_reslice(volume)

        if slice_data.size == 0:
            return

        # Window/level by percentiles (1% and 99%).
        p1, p99 = np.percentile(slice_data, [1, 99])
        if p99 <= p1:
            p99 = p1 + 1.0
        arr = slice_data.astype(np.float32)
        arr = np.clip((arr - p1) / (p99 - p1), 0.0, 1.0)
        arr = (arr * 255.0).astype(np.uint8)

        height, width = arr.shape
        q_image = QImage(
            arr.tobytes(),
            width,
            height,
            arr.strides[0],
            QImage.Format.Format_Grayscale8,
        )
        # TODO (Conversa 3): all three planes are now RAS-aligned
        # (axial: top = +Y; coronal: top = +Z; sagittal: top = +Z).
        # The vertical flip below was chosen for the previous
        # index-aligned convention. It may be correct for one plane
        # and wrong for the others (or wrong for all). Validate all
        # three planes with the phantom or a real volume and a UI
        # test before changing it. See `next_steps.md` §10 item 2.
        q_image = q_image.flipped(Qt.Orientation.Vertical)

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
