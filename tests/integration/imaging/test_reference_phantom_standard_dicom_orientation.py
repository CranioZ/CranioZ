"""Display orientation for a standard axial DICOM series.

The reference phantom currently uses a -90 degree rotation about the RAS Z
axis. That case does not exercise the axis order produced for the common axial
DICOM orientation:

    ImageOrientationPatient = [1, 0, 0, 0, 1, 0]  # LPS

After the LPS-to-RAS conversion, the direction matrix is
``diag(-1, -1, 1)``. This module keeps the expected anatomical layout
independent from the production reslicer implementation.
"""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import pytest

pytest.importorskip("vtk")

from PySide6.QtWidgets import QLabel
from tests.fixtures.imaging.reference_phantom import build_reference_phantom

from cranioz.editors.views.mpr_viewer.view import MPRView

pytestmark = [pytest.mark.integration, pytest.mark.qt]

_DICOM_AXIAL_DIRECTION_RAS = (
    (-1.0, 0.0, 0.0),
    (0.0, -1.0, 0.0),
    (0.0, 0.0, 1.0),
)


def _standard_dicom_volume(
    *,
    marker_ijk: tuple[int, int, int],
):
    volume = build_reference_phantom()
    data = np.full_like(volume.data, -1000)
    i, j, k = marker_ijk
    data[k, j, i] = 1000

    return replace(
        volume,
        data=data,
        geometry=replace(
            volume.geometry,
            direction=_DICOM_AXIAL_DIRECTION_RAS,
        ),
    )


def _expected_display_position(
    plane: str,
    marker_ijk: tuple[int, int, int],
    *,
    nz: int,
) -> tuple[int, int]:
    """Return the expected (row, column) using physical screen directions."""
    i, j, k = marker_ijk

    if plane == "axial":
        # Index i points toward -X (screen-right); index j points toward
        # -Y, so row 0 is anterior and column 0 is patient-right.
        return j, i
    if plane == "coronal":
        # +Z must be at the top; index i points toward screen-right (-X).
        return nz - 1 - k, i

    # Sagittal: +Z at the top; index j points toward -Y (screen-right).
    return nz - 1 - k, j


def _expected_image_size(
    plane: str,
    *,
    nx: int,
    ny: int,
    nz: int,
) -> tuple[int, int]:
    """Return the expected QImage (width, height)."""
    if plane == "axial":
        return nx, ny
    if plane == "coronal":
        return nx, nz
    return ny, nz


@pytest.mark.parametrize(
    ("plane", "slice_index", "marker_ijk"),
    [
        ("axial", 5, (10, 2, 5)),
        ("coronal", 5, (10, 5, 8)),
        ("sagittal", 5, (5, 10, 8)),
    ],
)
def test_standard_dicom_direction_preserves_anatomical_orientation(
    qtbot,
    plane: str,
    slice_index: int,
    marker_ijk: tuple[int, int, int],
) -> None:
    volume = _standard_dicom_volume(marker_ijk=marker_ijk)
    nx, ny, nz = volume.dimensions
    view = MPRView(view_id=f"view.mpr_{plane}.standard_dicom", view_type=plane)
    qtbot.addWidget(view.content_widget())

    view.set_volume(volume)
    view.set_slice(slice_index)

    image_label = view._image_label  # noqa: SLF001
    assert isinstance(image_label, QLabel)
    pixmap = image_label.pixmap()
    assert not pixmap.isNull()
    image = pixmap.toImage()

    expected_width, expected_height = _expected_image_size(
        plane,
        nx=nx,
        ny=ny,
        nz=nz,
    )
    assert (image.width(), image.height()) == (expected_width, expected_height), (
        f"{plane} image axes are transposed for the standard DICOM direction: "
        f"expected {expected_width}x{expected_height}, got "
        f"{image.width()}x{image.height()}."
    )

    row, column = _expected_display_position(
        plane,
        marker_ijk,
        nz=nz,
    )
    bright_pixels = [
        (x, y)
        for y in range(image.height())
        for x in range(image.width())
        if image.pixelColor(x, y).red() > 0
    ]
    assert bright_pixels == [(column, row)], (
        f"{plane} marker is misplaced for the standard DICOM direction: "
        f"expected a bright pixel at (row={row}, column={column}), got "
        f"{[(y, x) for x, y in bright_pixels]}."
    )
