"""Expected 3D physical bounds of the Phase 4A reference phantom.

These tests are independent of the MPR mechanism (NumPy slices or
vtkImageReslice). They verify that the VTK representation produced by
VtkImageAdapter exposes the physical bounds implied by the phantom's
geometry, using TransformIndexToPhysicalPoint on the eight voxel corners.

No render window is created. No production MPR code is imported.
"""

from __future__ import annotations

import numpy as np
import pytest
from tests.fixtures.imaging.reference_phantom import (
    PHANTOM_DIMENSIONS,
    PHANTOM_DIRECTION,
    PHANTOM_ORIGIN,
    PHANTOM_SPACING,
    build_reference_phantom,
)

pytest.importorskip("vtk")

from cranioz.infrastructure.visualization.vtk_image_adapter import (  # noqa: E402
    VtkImageAdapter,
)

pytestmark = pytest.mark.integration


def _expected_corner(index: tuple[int, int, int]) -> tuple[float, float, float]:
    d = np.array(PHANTOM_DIRECTION, dtype=np.float64)
    s = np.array(PHANTOM_SPACING, dtype=np.float64)
    o = np.array(PHANTOM_ORIGIN, dtype=np.float64)
    world = o + d @ (s * np.array(index, dtype=np.float64))
    return (float(world[0]), float(world[1]), float(world[2]))


def _eight_corners() -> list[tuple[int, int, int]]:
    nx, ny, nz = PHANTOM_DIMENSIONS
    return [(i, j, k) for i in (0, nx - 1) for j in (0, ny - 1) for k in (0, nz - 1)]


def test_vtk_adapter_corner_physical_points_match_geometry() -> None:
    volume = build_reference_phantom()
    image = VtkImageAdapter().to_vtk(volume)

    for corner in _eight_corners():
        physical = [0.0, 0.0, 0.0]
        image.TransformIndexToPhysicalPoint(corner, physical)
        expected = _expected_corner(corner)
        assert tuple(physical) == pytest.approx(expected, abs=1e-6)


def test_vtk_adapter_physical_bounds_are_not_array_order() -> None:
    volume = build_reference_phantom()
    image = VtkImageAdapter().to_vtk(volume)

    points = []
    for corner in _eight_corners():
        physical = [0.0, 0.0, 0.0]
        image.TransformIndexToPhysicalPoint(corner, physical)
        points.append(tuple(physical))

    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    zs = [p[2] for p in points]

    nx, ny, nz = PHANTOM_DIMENSIONS
    sx, sy, sz = PHANTOM_SPACING

    # X physical extent comes from index j (because D rotates i into -Y and
    # j into +X). Y physical extent comes from index i.
    assert max(xs) - min(xs) == pytest.approx((ny - 1) * sy, abs=1e-6)
    assert max(ys) - min(ys) == pytest.approx((nx - 1) * sx, abs=1e-6)
    assert max(zs) - min(zs) == pytest.approx((nz - 1) * sz, abs=1e-6)
