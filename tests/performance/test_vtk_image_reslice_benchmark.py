"""Benchmark of ``vtkImageReslice`` on a clinical-scale volume.

Scope: Phase 4A acceptance, per ``implementation_plan.md`` §7.2 and
``mpr_contract_decision_input.md`` §3.1 item 3.

Dataset: a synthetic volume equivalent to the reference clinical
dataset described in ``vtk_image_reslice_investigation.md`` §4:

- dimensions ``(400, 400, 248)`` (nx, ny, nz),
- spacing ``(0.2, 0.2, 0.2)`` mm,
- scalar type ``int16``,
- value range ``(-6114, 16383)``,
- identity direction matrix.

The clinical dataset itself is not used: it is not committed to the
repository (``testing.md`` §13.5) and may contain PHI. The synthetic
volume exercises the same reslice code path with the same
dimensions and scalar type. The oblique-direction case is Phase 7
work (``next_steps.md`` §10.2 item 2) and is out of scope here.

Result policy: the benchmark **records** timings and does not
assert a threshold. ``testing.md`` §10 and
``implementation_plan.md`` §7.2 treat performance as a reviewed
measurement, not a verified claim. Thresholds, if ever introduced,
belong to a dedicated performance budget, not to this test.

Run with::

    pytest tests/performance -m slow --benchmark-only

Headless: the reslice helpers are pure VTK data filters. No
``QApplication`` and no render window are created.
"""

from __future__ import annotations

from datetime import UTC, datetime

import numpy as np
import pytest

from cranioz.domain.imaging.image_metadata import ImageMetadata
from cranioz.domain.imaging.volume import IntensityScale, Volume
from cranioz.domain.imaging.volume_geometry import VolumeGeometry
from cranioz.domain.imaging.volume_provenance import VolumeProvenance
from cranioz.editors.views.mpr_viewer.view import MPRView

pytestmark = pytest.mark.slow

_CLINICAL_DIMENSIONS = (400, 400, 248)  # (nx, ny, nz)
_CLINICAL_SPACING = (0.2, 0.2, 0.2)
_CLINICAL_MIN = -6114
_CLINICAL_MAX = 16383


def _build_clinical_scale_volume() -> Volume:
    """Build a synthetic volume equivalent to the clinical reference dataset."""
    nx, ny, nz = _CLINICAL_DIMENSIONS
    # Linear ramp across the full range, in (z, y, x) order.
    flat = np.linspace(
        _CLINICAL_MIN,
        _CLINICAL_MAX,
        nz * ny * nx,
        dtype=np.int16,
    )
    data = flat.reshape((nz, ny, nx))

    return Volume(
        data=data,
        geometry=VolumeGeometry.identity(
            dimensions=_CLINICAL_DIMENSIONS,
            spacing=_CLINICAL_SPACING,
            origin=(0.0, 0.0, 0.0),
        ),
        metadata=ImageMetadata(),
        intensity_scale=IntensityScale.UNKNOWN,
        provenance=VolumeProvenance(import_timestamp=datetime.now(UTC)),
        volume_id="clinical-scale-synthetic",
    )


@pytest.fixture(scope="module")
def clinical_volume() -> Volume:
    return _build_clinical_scale_volume()


def test_benchmark_axial_reslice(benchmark, clinical_volume: Volume) -> None:
    view = MPRView(view_id="view.mpr_axial.bench", view_type="axial")
    view._volume = clinical_volume
    view._slice_index = clinical_volume.dimensions[2] // 2

    benchmark(view._axial_slice_via_reslice, clinical_volume)


def test_benchmark_coronal_reslice(benchmark, clinical_volume: Volume) -> None:
    view = MPRView(view_id="view.mpr_coronal.bench", view_type="coronal")
    view._volume = clinical_volume
    view._slice_index = clinical_volume.dimensions[1] // 2

    benchmark(view._coronal_slice_via_reslice, clinical_volume)


def test_benchmark_sagittal_reslice(benchmark, clinical_volume: Volume) -> None:
    view = MPRView(view_id="view.mpr_sagittal.bench", view_type="sagittal")
    view._volume = clinical_volume
    view._slice_index = clinical_volume.dimensions[0] // 2

    benchmark(view._sagittal_slice_via_reslice, clinical_volume)
