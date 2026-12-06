"""Investigate the coronal vtkImageReslice contract against the phantom.

Read-only. Does not import_objets production MPR code, does not create widgets,
does not touch src/. Prints the exact NumPy expression that reproduces
the vtkImageReslice output for both the axial (reference, already
proven) and the coronal (target) planes.

Run from the project root:

    .venv\\Scripts\\python.exe scripts/debug/dicom/2D/vtk/investigate_coronal_reslice.py

or paste directly into the PyCharm console.
"""

from __future__ import annotations

import numpy as np

from vtkmodules.util.numpy_support import vtk_to_numpy
from vtkmodules.vtkImagingCore import vtkImageReslice

from cranioz.infrastructure.visualization.vtk_image_adapter import VtkImageAdapter
from tests.fixtures.imaging.reference_phantom import build_reference_phantom


# ----------------------------------------------------------------------
# Reslice helper (mirrors the production contract, plane-agnostic)
# ----------------------------------------------------------------------

def _reslice(
    volume,
    x_axis: np.ndarray,
    y_axis: np.ndarray,
    normal: np.ndarray,
    slice_index: int,
    spacing_along_normal: float,
) -> np.ndarray:
    """Run vtkImageReslice for one slice along ``normal``.

    The slice origin is advanced along the physical normal by
    ``slice_index * spacing_along_normal``. Returns the raw
    ``(rows, cols)`` NumPy array, no flipping.
    """
    adapter = VtkImageAdapter()
    image = adapter.to_vtk(volume)

    geometry = volume.geometry
    origin = geometry.origin_array

    slice_origin = origin + slice_index * spacing_along_normal * normal

    reslice = vtkImageReslice()
    reslice.SetInputData(image)
    reslice.SetOutputDimensionality(2)
    reslice.SetInterpolationModeToNearestNeighbor()
    reslice.SetBackgroundLevel(0.0)
    reslice.SetResliceAxesDirectionCosines(
        float(x_axis[0]), float(x_axis[1]), float(x_axis[2]),
        float(y_axis[0]), float(y_axis[1]), float(y_axis[2]),
        float(normal[0]), float(normal[1]), float(normal[2]),
    )
    reslice.SetResliceAxesOrigin(
        float(slice_origin[0]),
        float(slice_origin[1]),
        float(slice_origin[2]),
    )
    reslice.Update()

    out = reslice.GetOutput()
    scalars = out.GetPointData().GetScalars()
    dims = out.GetDimensions()
    flat = vtk_to_numpy(scalars)
    return flat.reshape((int(dims[1]), int(dims[0])))


# ----------------------------------------------------------------------
# Candidate NumPy expressions for a given plane and slice
# ----------------------------------------------------------------------

def _candidates_axial(volume, k: int) -> dict[str, np.ndarray]:
    """All plausible NumPy expressions for the axial plane at k."""
    d = volume.data
    return {
        "data[k]":            d[k],
        "data[k].T":          d[k].T,
        "flipud(data[k])":    np.flipud(d[k]),
        "fliplr(data[k])":    np.fliplr(d[k]),
        "flipud(data[k].T)":  np.flipud(d[k].T),
        "fliplr(data[k].T)":  np.fliplr(d[k].T),
        "flipud(fliplr(data[k].T))": np.flipud(np.fliplr(d[k].T)),
    }


def _candidates_coronal(volume, j: int) -> dict[str, np.ndarray]:
    """All plausible NumPy expressions for the coronal plane at j."""
    d = volume.data
    return {
        "data[:, j, :]":              d[:, j, :],
        "data[:, j, :].T":            d[:, j, :].T,
        "flipud(data[:, j, :])":      np.flipud(d[:, j, :]),
        "fliplr(data[:, j, :])":      np.fliplr(d[:, j, :]),
        "flipud(data[:, j, :].T)":    np.flipud(d[:, j, :].T),
        "fliplr(data[:, j, :].T)":    np.fliplr(d[:, j, :].T),
        "flipud(fliplr(data[:, j, :].T))": np.flipud(np.fliplr(d[:, j, :].T)),
    }


def _candidates_sagittal(volume, i: int) -> dict[str, np.ndarray]:
    """All plausible NumPy expressions for the sagittal plane at i."""
    d = volume.data
    return {
        "data[:, :, i]":              d[:, :, i],
        "data[:, :, i].T":            d[:, :, i].T,
        "flipud(data[:, :, i])":      np.flipud(d[:, :, i]),
        "fliplr(data[:, :, i])":      np.fliplr(d[:, :, i]),
        "flipud(data[:, :, i].T)":    np.flipud(d[:, :, i].T),
        "fliplr(data[:, :, i].T)":    np.fliplr(d[:, :, i].T),
        "flipud(fliplr(data[:, :, i].T))": np.flipud(np.fliplr(d[:, :, i].T)),
    }


def _report(name: str, arr: np.ndarray, candidates: dict[str, np.ndarray]) -> str | None:
    """Print shape and find the exact NumPy match, if any."""
    print(f"  shape = {arr.shape}")
    matches = []
    for expr, cand in candidates.items():
        if cand.shape != arr.shape:
            continue
        if np.array_equal(arr, cand):
            matches.append(expr)
    if matches:
        print(f"  EXACT MATCH -> {matches}")
        return matches[0]
    print("  NO EXACT MATCH among candidates.")
    # Diagnose: show unique values to detect pure permutation.
    print(f"  arr unique:      {np.unique(arr)}")
    for expr, cand in candidates.items():
        if cand.shape == arr.shape:
            print(f"  {expr!r:40s} equal={np.array_equal(arr, cand)}")
    return None


# ----------------------------------------------------------------------
# Main investigation
# ----------------------------------------------------------------------

def main() -> None:
    volume = build_reference_phantom()
    geom = volume.geometry
    d = geom.direction_array
    sx, sy, sz = geom.spacing
    _, _, nz = geom.dimensions

    print("=" * 72)
    print("PHANTOM")
    print("=" * 72)
    print(f"  dimensions = {geom.dimensions}")
    print(f"  spacing    = {geom.spacing}")
    print(f"  origin     = {geom.origin}")
    print(f"  direction  =\n{d}")
    print(f"  D @ e_i = {d @ np.array([1.0, 0.0, 0.0])}")
    print(f"  D @ e_j = {d @ np.array([0.0, 1.0, 0.0])}")
    print(f"  D @ e_k = {d @ np.array([0.0, 0.0, 1.0])}")
    print()

    # ------------------------------------------------------------------
    # AXIAL — reference, already proven. Confirms the production contract.
    # ------------------------------------------------------------------
    print("=" * 72)
    print("AXIAL — production contract (x_axis=D[:,0], y_axis=D[:,1], n=D[:,2])")
    print("=" * 72)

    axial_x = d[:, 0]
    axial_y = d[:, 1]
    axial_n = d[:, 2]

    for k in (2, 5):
        print(f"\n--- axial k={k} ---")
        arr = _reslice(volume, axial_x, axial_y, axial_n, k, sz)
        _report("axial", arr, _candidates_axial(volume, k))

    # ------------------------------------------------------------------
    # CORONAL — target. Derive the in-plane axes and normal from D.
    # ------------------------------------------------------------------
    print()
    print("=" * 72)
    print("CORONAL — candidate contract (x_axis=D[:,0], y_axis=D[:,2], n=D[:,1])")
    print("=" * 72)

    cor_x = d[:, 0]  # i -> +Y (in-plane horizontal)
    cor_y = d[:, 2]  # k -> +Z (in-plane vertical)
    cor_n = d[:, 1]  # j -> -X (normal)

    for j in (2, 5, 8):
        print(f"\n--- coronal j={j} ---")
        arr = _reslice(volume, cor_x, cor_y, cor_n, j, sy)
        _report("coronal", arr, _candidates_coronal(volume, j))

    # ------------------------------------------------------------------
    # SAGITTAL — informational only (next conversation). Same axes logic.
    # ------------------------------------------------------------------
    print()
    print("=" * 72)
    print("SAGITTAL — informational (x_axis=D[:,1], y_axis=D[:,2], n=D[:,0])")
    print("=" * 72)

    sag_x = d[:, 1]  # j -> -X (in-plane horizontal)
    sag_y = d[:, 2]  # k -> +Z (in-plane vertical)
    sag_n = d[:, 0]  # i -> +Y (normal)

    for i in (2, 7, 11):
        print(f"\n--- sagittal i={i} ---")
        arr = _reslice(volume, sag_x, sag_y, sag_n, i, sx)
        _report("sagittal", arr, _candidates_sagittal(volume, i))

    print()
    print("=" * 72)
    print("DONE")
    print("=" * 72)


if __name__ == "__main__":
    main()