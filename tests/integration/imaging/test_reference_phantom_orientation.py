"""Expected MPR orientation against the Phase 4A reference phantom.

These tests encode the *expected* MPR orientation derived from the
phantom's non-identity direction matrix, for all three planes.

The axial, coronal, and sagittal tests exercise the production
``vtkImageReslice`` path through ``MPRView._axial_slice_via_reslice``,
``MPRView._coronal_slice_via_reslice``, and
``MPRView._sagittal_slice_via_reslice`` respectively. They run
headless: the helpers are pure VTK data filters, no render window and
no QApplication.

The reslice output is **RAS-aligned** for every plane:

- Axial:    ``arr.shape == (nx, ny)`` and
            ``arr == np.flipud(volume.data[k].T)`` exactly.
- Coronal:  ``arr.shape == (nx, nz)`` and
            ``arr == np.flipud(volume.data[:, j, :].T)`` exactly.
- Sagittal: ``arr.shape == (ny, nz)`` and
            ``arr == np.flipud(volume.data[:, :, i].T)`` exactly.

These were confirmed empirically against the phantom at the
discriminating slice indices documented in
``vtk_image_reslice_investigation.md`` §3.1, §3.1.1, and §3.1.2.

Retained for Phase 7 as the orientation acceptance reference. See:

    docs/development/planning/mpr_contract_decision_input.md
    docs/development/planning/vtk_image_reslice_investigation.md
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
    build_reference_phantom,
)

from cranioz.editors.views.mpr_viewer.view import MPRView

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
# The vtkImageReslice output is RAS-aligned. For the phantom, the
# reslice output for each plane is exactly:
#
#     axial    k: np.flipud(volume.data[k].T)          shape (nx, ny)
#     coronal  j: np.flipud(volume.data[:, j, :].T)    shape (nx, nz)
#     sagittal i: np.flipud(volume.data[:, :, i].T)    shape (ny, nz)
#
# The phantom's markers occupy different k ranges:
#
#   positive_x: k in 1..3
#   positive_y: k in 1..3
#   center:     k in 4..5
#   positive_z: k in 7..9
#
# There is no single axial slice that contains positive_x, positive_y,
# and center simultaneously. The axial test checks the full slice
# content for two representative k values (2 and 5), which together
# cover all three in-plane markers.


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


def _expected_ras_axial(volume, k: int) -> np.ndarray:
    """Return the expected RAS-aligned axial slice for ``volume`` at ``k``.

    The ``vtkImageReslice`` path produces exactly this array for the
    phantom and for any volume whose direction cosines are derived
    from ``volume.geometry.direction``. Deriving it from
    ``volume.data[k]`` keeps the expectation independent of VTK and
    covers transposition, inversion, and stride in a single equality.
    """
    return np.flipud(volume.data[k].T)


def _assert_ras_axial_matches(arr: np.ndarray, volume, k: int) -> None:
    """Assert that ``arr`` is the RAS-aligned axial slice at ``k``.

    Checks shape, full-array equality, and unique-value equality. The
    error message pinpoints the first mismatch so failures are
    diagnosable without re-running the REPL.
    """
    nx, ny, _ = volume.geometry.dimensions
    assert arr.shape == (nx, ny), (
        f"Expected RAS-aligned axial shape ({nx}, {ny}) for k={k}, "
        f"got {arr.shape}. The reslice output must be (nx, ny), not "
        f"(ny, nx)."
    )

    expected = _expected_ras_axial(volume, k)
    if not np.array_equal(arr, expected):
        # Locate the first mismatch for a useful error message.
        mismatches = np.argwhere(arr != expected)
        first = mismatches[0] if len(mismatches) else None
        raise AssertionError(
            f"RAS-aligned axial slice at k={k} does not match "
            f"np.flipud(volume.data[k].T). "
            f"First mismatch at row={first[0]}, col={first[1]}: "
            f"got {arr[first[0], first[1]]}, "
            f"expected {expected[first[0], first[1]]}. "
            f"Total mismatches: {len(mismatches)}."
        )

    assert np.array_equal(np.unique(arr), np.unique(volume.data[k])), (
        f"RAS-aligned axial slice at k={k} has different unique values "
        f"than volume.data[k]. Got {np.unique(arr)}, "
        f"expected {np.unique(volume.data[k])}."
    )


def _expected_ras_coronal(volume, j: int) -> np.ndarray:
    """Return the expected RAS-aligned coronal slice for ``volume`` at ``j``.

    The ``vtkImageReslice`` path produces exactly this array for the
    phantom and for any volume whose direction cosines are derived
    from ``volume.geometry.direction``. Proven at ``j=2`` and ``j=8``
    (``j=5`` is a phantom symmetry and is not discriminating). See
    ``vtk_image_reslice_investigation.md`` §3.1.1.
    """
    return np.flipud(volume.data[:, j, :].T)


def _assert_ras_coronal_matches(arr: np.ndarray, volume, j: int) -> None:
    """Assert that ``arr`` is the RAS-aligned coronal slice at ``j``.

    Checks shape ``(nx, nz)``, full-array equality, and unique-value
    equality. The error message pinpoints the first mismatch so
    failures are diagnosable without re-running the REPL.
    """
    nx, _, nz = volume.geometry.dimensions
    assert arr.shape == (nx, nz), (
        f"Expected RAS-aligned coronal shape ({nx}, {nz}) for j={j}, "
        f"got {arr.shape}. The reslice output must be (nx, nz), not "
        f"(nz, nx)."
    )

    expected = _expected_ras_coronal(volume, j)
    if not np.array_equal(arr, expected):
        mismatches = np.argwhere(arr != expected)
        first = mismatches[0] if len(mismatches) else None
        raise AssertionError(
            f"RAS-aligned coronal slice at j={j} does not match "
            f"np.flipud(volume.data[:, j, :].T). "
            f"First mismatch at row={first[0]}, col={first[1]}: "
            f"got {arr[first[0], first[1]]}, "
            f"expected {expected[first[0], first[1]]}. "
            f"Total mismatches: {len(mismatches)}."
        )

    assert np.array_equal(np.unique(arr), np.unique(volume.data[:, j, :])), (
        f"RAS-aligned coronal slice at j={j} has different unique values "
        f"than volume.data[:, j, :]. Got {np.unique(arr)}, "
        f"expected {np.unique(volume.data[:, j, :])}."
    )


def _expected_ras_sagittal(volume, i: int) -> np.ndarray:
    """Return the expected RAS-aligned sagittal slice for ``volume`` at ``i``.

    The ``vtkImageReslice`` path produces exactly this array for the
    phantom and for any volume whose direction cosines are derived
    from ``volume.geometry.direction``. Proven at ``i=2`` and ``i=11``
    (``i=7`` is a phantom symmetry and is not discriminating). See
    ``vtk_image_reslice_investigation.md`` §3.1.2.
    """
    return np.flipud(volume.data[:, :, i].T)


def _assert_ras_sagittal_matches(arr: np.ndarray, volume, i: int) -> None:
    """Assert that ``arr`` is the RAS-aligned sagittal slice at ``i``.

    Checks shape ``(ny, nz)``, full-array equality, and unique-value
    equality. The error message pinpoints the first mismatch so
    failures are diagnosable without re-running the REPL.
    """
    _, ny, nz = volume.geometry.dimensions
    assert arr.shape == (ny, nz), (
        f"Expected RAS-aligned sagittal shape ({ny}, {nz}) for i={i}, "
        f"got {arr.shape}. The reslice output must be (ny, nz), not "
        f"(nz, ny)."
    )

    expected = _expected_ras_sagittal(volume, i)
    if not np.array_equal(arr, expected):
        mismatches = np.argwhere(arr != expected)
        first = mismatches[0] if len(mismatches) else None
        raise AssertionError(
            f"RAS-aligned sagittal slice at i={i} does not match "
            f"np.flipud(volume.data[:, :, i].T). "
            f"First mismatch at row={first[0]}, col={first[1]}: "
            f"got {arr[first[0], first[1]]}, "
            f"expected {expected[first[0], first[1]]}. "
            f"Total mismatches: {len(mismatches)}."
        )

    assert np.array_equal(np.unique(arr), np.unique(volume.data[:, :, i])), (
        f"RAS-aligned sagittal slice at i={i} has different unique values "
        f"than volume.data[:, :, i]. Got {np.unique(arr)}, "
        f"expected {np.unique(volume.data[:, :, i])}."
    )


def test_axial_slice_preserves_in_plane_orientation() -> None:
    """The axial reslice must produce the RAS-aligned axial image.

    The ``vtkImageReslice`` output for slice ``k`` equals
    ``np.flipud(volume.data[k].T)`` exactly. This test validates the
    full slice content for two representative ``k`` values:

    - ``k=2``: contains ``positive_x`` (index i in 10..12, mapped to
      image rows 1..3) and ``positive_y`` (index j in 8..10, mapped
      to image columns 8..10).
    - ``k=5``: contains ``center`` (index i in 6..7, j in 5..6,
      mapped to image rows 6..7, columns 5..6).

    The test is headless: ``_axial_slice_via_reslice`` is a pure VTK
    data filter (no render window, no QApplication). It exercises the
    production reslice path directly, without widget creation.
    """
    volume = build_reference_phantom()
    view = MPRView(view_id="view.mpr_axial.test", view_type="axial")

    # Bypass widget creation: the helper only reads _volume and
    # _slice_index. We do not call set_volume() to avoid QWidget
    # creation in a headless test.
    view._volume = volume

    # --- Slice k=2: positive_x and positive_y are present. ---
    view._slice_index = 2
    arr_k2 = view._axial_slice_via_reslice(volume)
    _assert_ras_axial_matches(arr_k2, volume, 2)

    # --- Slice k=5: center is present. ---
    view._slice_index = 5
    arr_k5 = view._axial_slice_via_reslice(volume)
    _assert_ras_axial_matches(arr_k5, volume, 5)


def test_coronal_slice_preserves_in_plane_orientation() -> None:
    """The coronal reslice must produce the RAS-aligned coronal image.

    The ``vtkImageReslice`` output for slice ``j`` equals
    ``np.flipud(volume.data[:, j, :].T)`` exactly. This test validates
    the full slice content for two discriminating ``j`` values:

    - ``j=2``: near ``positive_x`` (index i in 10..12) and outside
      ``positive_y`` (index j in 8..11), so the flip and the in-plane
      orientation are both observable.
    - ``j=8``: inside ``positive_y`` (index i in 1..3, index k in 1..3),
      covering a different in-plane arrangement.

    ``j=5`` is intentionally excluded: the phantom is symmetric in the
    vertical direction at that index, so it does not discriminate the
    ``flipud``. See ``vtk_image_reslice_investigation.md`` §3.1.1.

    The test is headless: ``_coronal_slice_via_reslice`` is a pure VTK
    data filter (no render window, no QApplication). It exercises the
    production reslice path directly, without widget creation.
    """
    volume = build_reference_phantom()
    view = MPRView(view_id="view.mpr_coronal.test", view_type="coronal")

    # Bypass widget creation: the helper only reads _volume and
    # _slice_index. We do not call set_volume() to avoid QWidget
    # creation in a headless test.
    view._volume = volume

    # --- Slice j=2: discriminating for the flipud. ---
    view._slice_index = 2
    arr_j2 = view._coronal_slice_via_reslice(volume)
    _assert_ras_coronal_matches(arr_j2, volume, 2)

    # --- Slice j=8: different in-plane arrangement. ---
    view._slice_index = 8
    arr_j8 = view._coronal_slice_via_reslice(volume)
    _assert_ras_coronal_matches(arr_j8, volume, 8)


def test_sagittal_slice_preserves_in_plane_orientation() -> None:
    """The sagittal reslice must produce the RAS-aligned sagittal image.

    The ``vtkImageReslice`` output for slice ``i`` equals
    ``np.flipud(volume.data[:, :, i].T)`` exactly. This test validates
    the full slice content for two discriminating ``i`` values:

    - ``i=2``: outside ``positive_z`` (index k in 7..9) and inside
      ``positive_x`` (index i in 10..12 is the *normal* here, so this
      slice is near the ``positive_y`` marker's i range 1..3), giving
      a distinctive in-plane arrangement.
    - ``i=11``: inside ``positive_x`` (the normal axis for sagittal
      is i, and ``positive_x`` spans i in 10..12), so this slice
      isolates that marker.

    ``i=7`` is intentionally excluded: the phantom is symmetric in the
    horizontal direction at that index, so it does not discriminate the
    ``flipud``. See ``vtk_image_reslice_investigation.md`` §3.1.2.

    The test is headless: ``_sagittal_slice_via_reslice`` is a pure VTK
    data filter (no render window, no QApplication). It exercises the
    production reslice path directly, without widget creation.
    """
    volume = build_reference_phantom()
    view = MPRView(view_id="view.mpr_sagittal.test", view_type="sagittal")

    # Bypass widget creation: the helper only reads _volume and
    # _slice_index. We do not call set_volume() to avoid QWidget
    # creation in a headless test.
    view._volume = volume

    # --- Slice i=2: discriminating for the flipud. ---
    view._slice_index = 2
    arr_i2 = view._sagittal_slice_via_reslice(volume)
    _assert_ras_sagittal_matches(arr_i2, volume, 2)

    # --- Slice i=11: isolates positive_x. ---
    view._slice_index = 11
    arr_i11 = view._sagittal_slice_via_reslice(volume)
    _assert_ras_sagittal_matches(arr_i11, volume, 11)
