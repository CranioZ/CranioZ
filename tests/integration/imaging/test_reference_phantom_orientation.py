"""Expected MPR orientation against the Phase 4A reference phantom.

These tests encode the *expected* axial, coronal, and sagittal content
derived from the phantom's non-identity direction matrix. They do NOT
import production MPR code and do NOT assert against the current NumPy
slice implementation or the future vtkImageReslice path.

They are marked xfail(strict=True) until the MPR contract is approved and
the production implementation is migrated. See:

    docs/development/planning/mpr_contract_decision_input.md

If promoted, they become the Phase 4A.1 orientation acceptance reference
and must be retained for Phase 7.
"""

from __future__ import annotations

import numpy as np
import pytest
from tests.fixtures.imaging.reference_phantom import (
    PHANTOM_DIMENSIONS,
    PHANTOM_DIRECTION,
    PHANTOM_ORIGIN,
    PHANTOM_REGIONS,
    PHANTOM_SPACING,
)

pytestmark = pytest.mark.integration

# The phantom direction matrix is a -90 degree rotation about RAS Z:
#
#     D = [[ 0, -1,  0],
#          [ 1,  0,  0],
#          [ 0,  0,  1]]
#
# Reading D column-wise gives the physical direction of each voxel axis:
#
#     D @ e_i = [ 0,  1,  0]  -> index i grows toward +Y physical
#     D @ e_j = [-1,  0,  0]  -> index j grows toward -X physical
#     D @ e_k = [ 0,  0,  1]  -> index k grows toward +Z physical
#
# Consequence: the volume's index axis i (X of the array) points to +Y in
# RAS, and the index axis j (Y of the array) points to -X in RAS. Index
# axis k remains +Z. This is the trap the orientation tests must capture:
# "axial" in the clinical sense (plane normal +Z) coincides with constant
# k, but the in-plane orientation is rotated -90 degrees. "Coronal" and
# "sagittal" do NOT coincide with constant j or constant i in the array.
#
# Expected physical positions of each marker (computed via
# VolumeGeometry.index_to_world, verified independently in
# test_reference_phantom.py):
#
#   positive_x (i in 10..12): physical Y is positive (not negative)
#   positive_y (j in  8..10): physical X is negative (not positive)
#   positive_z (k in  7..9): physical Z is positive
#   center     (i,j,k ~ center): near physical center


def _index_to_world(index: tuple[int, int, int]) -> tuple[float, float, float]:
    """Local reimplementation of the documented RAS mapping.

    Kept local so this file does not depend on the production MPR code.
    """
    d = np.array(PHANTOM_DIRECTION, dtype=np.float64)
    s = np.array(PHANTOM_SPACING, dtype=np.float64)
    o = np.array(PHANTOM_ORIGIN, dtype=np.float64)
    world = o + d @ (s * np.array(index, dtype=np.float64))
    return (float(world[0]), float(world[1]), float(world[2]))


def test_phantom_direction_is_a_negative_90_z_rotation() -> None:
    d = np.array(PHANTOM_DIRECTION, dtype=np.float64)

    # Orthonormal and determinant +1 (rotation, not reflection).
    assert np.allclose(d.T @ d, np.eye(3), atol=1e-9)
    assert np.isclose(np.linalg.det(d), 1.0, atol=1e-9)

    # Index i -> +Y, index j -> -X, index k -> +Z.
    assert np.allclose(d @ np.array([1.0, 0.0, 0.0]), [0.0, 1.0, 0.0])
    assert np.allclose(d @ np.array([0.0, 1.0, 0.0]), [-1.0, 0.0, 0.0])
    assert np.allclose(d @ np.array([0.0, 0.0, 1.0]), [0.0, 0.0, 1.0])


def test_positive_x_marker_lands_at_positive_physical_y() -> None:
    region = next(r for r in PHANTOM_REGIONS if r.name == "positive_x")
    wx, wy, _ = _index_to_world(region.probe_ijk)

    # The marker is named after its index axis, not its physical position.
    assert wy > PHANTOM_ORIGIN[1]
    # It is NOT on the +X physical side of the origin (it is roughly on
    # the j = 2 plane, which maps to -X).
    assert wx < PHANTOM_ORIGIN[0]


def test_positive_y_marker_lands_at_negative_physical_x() -> None:
    region = next(r for r in PHANTOM_REGIONS if r.name == "positive_y")
    wx, wy, _ = _index_to_world(region.probe_ijk)

    assert wx < PHANTOM_ORIGIN[0]
    assert wy > PHANTOM_ORIGIN[1]


def test_positive_z_marker_lands_at_positive_physical_z() -> None:
    region = next(r for r in PHANTOM_REGIONS if r.name == "positive_z")
    _, _, wz = _index_to_world(region.probe_ijk)

    assert wz > PHANTOM_ORIGIN[2]


def test_physical_bounds_follow_direction_not_array_order() -> None:
    nx, ny, nz = PHANTOM_DIMENSIONS
    corners = [
        _index_to_world((0, 0, 0)),
        _index_to_world((nx - 1, 0, 0)),
        _index_to_world((0, ny - 1, 0)),
        _index_to_world((0, 0, nz - 1)),
    ]
    xs = [c[0] for c in corners]
    ys = [c[1] for c in corners]
    zs = [c[2] for c in corners]

    # Y physical extent is driven by index i (spacing sx, positive sign).
    assert max(ys) - min(ys) == pytest.approx((nx - 1) * PHANTOM_SPACING[0])
    # X physical extent is driven by index j (spacing sy, negative sign).
    assert max(xs) - min(xs) == pytest.approx((ny - 1) * PHANTOM_SPACING[1])
    # Z physical extent is driven by index k (spacing sz).
    assert max(zs) - min(zs) == pytest.approx((nz - 1) * PHANTOM_SPACING[2])


@pytest.mark.xfail(
    strict=True,
    reason=(
        "MPR contract pending approval. See "
        "docs/development/planning/mpr_contract_decision_input.md"
    ),
)
def test_axial_slice_preserves_in_plane_orientation() -> None:
    """Placeholder for the production MPR orientation assertion.

    Once the MPR contract is approved and implemented, this test will
    assert that the axial view of the phantom displays the positive_x
    marker on the expected side of the image (which, given the direction
    matrix, is +Y physical, not +X screen).

    It is intentionally a no-op xfail today. It must not be implemented
    against the current NumPy slice path or the future vtkImageReslice
    path until the decision is approved.
    """
    raise AssertionError(
        "MPR orientation contract not yet approved; do not implement against production MPR code."
    )
