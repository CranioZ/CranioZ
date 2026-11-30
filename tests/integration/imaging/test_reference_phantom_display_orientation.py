"""Final MPR display orientation against the Phase 4A reference phantom.

The reslice helpers are already covered by strict array-level tests. This
module covers the presentation boundary: ``MPRView._render_slice`` must place
the expected physical markers at the documented rows and columns of the final
``QImage``.
"""

from __future__ import annotations

import pytest

pytest.importorskip("vtk")

from PySide6.QtWidgets import QLabel
from tests.fixtures.imaging.reference_phantom import (
    PHANTOM_REGIONS,
    PhantomRegion,
    build_reference_phantom,
)

from cranioz.editors.views.mpr_viewer.view import MPRView

pytestmark = [pytest.mark.integration, pytest.mark.qt]


def _region(name: str) -> PhantomRegion:
    return next(region for region in PHANTOM_REGIONS if region.name == name)


def _expected_display_position(
    plane: str,
    region: PhantomRegion,
    slice_index: int,
) -> tuple[int, int]:
    """Compute the expected (row, column) of a region's probe on the QImage."""
    i, j, k = region.probe_ijk
    nx, _, nz = build_reference_phantom().geometry.dimensions

    if plane == "axial":
        assert k == slice_index
        return nx - 1 - i, j
    if plane == "coronal":
        assert j == slice_index
        return nz - 1 - k, i

    assert i == slice_index
    return nz - 1 - k, j


@pytest.mark.parametrize(
    ("plane", "slice_index", "region_names"),
    [
        ("axial", 2, ("positive_x", "positive_y")),
        ("coronal", 2, ("positive_x", "positive_z")),
        ("sagittal", 2, ("positive_y", "positive_z")),
    ],
)
def test_display_preserves_anatomical_orientation(
    qtbot,
    plane: str,
    slice_index: int,
    region_names: tuple[str, str],
) -> None:
    volume = build_reference_phantom()
    view = MPRView(view_id=f"view.mpr_{plane}.display", view_type=plane)
    qtbot.addWidget(view.content_widget())

    view.set_volume(volume)
    view.set_slice(slice_index)

    image_label = view._image_label  # noqa: SLF001
    assert isinstance(image_label, QLabel)
    pixmap = image_label.pixmap()
    assert not pixmap.isNull()
    image = pixmap.toImage()

    for region_name in region_names:
        region = _region(region_name)
        row, column = _expected_display_position(plane, region, slice_index)
        mirrored_row = image.height() - 1 - row
        mirrored_column = image.width() - 1 - column

        marker_value = image.pixelColor(column, row).red()
        vertical_mirror_value = image.pixelColor(column, mirrored_row).red()
        horizontal_mirror_value = image.pixelColor(mirrored_column, row).red()

        assert marker_value > vertical_mirror_value, (
            f"{plane} marker {region.name} is vertically misplaced: expected "
            f"bright pixel at row {row}, column {column}, got {marker_value}; "
            f"the vertical mirror at row {mirrored_row} has "
            f"{vertical_mirror_value}."
        )
        assert marker_value > horizontal_mirror_value, (
            f"{plane} marker {region.name} is horizontally misplaced: expected "
            f"bright pixel at row {row}, column {column}, got {marker_value}; "
            f"the horizontal mirror at column {mirrored_column} has "
            f"{horizontal_mirror_value}."
        )
