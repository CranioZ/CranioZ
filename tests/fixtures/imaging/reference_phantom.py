"""Deterministic imaging reference phantom for Phase 4A validation.

The phantom is intentionally asymmetric so that axis inversion or
transposition changes both the voxel values and their physical positions.
It is generated in memory to keep the reference dataset reproducible and
free of patient data.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

import numpy as np

from cranioz.domain.imaging.image_metadata import ImageMetadata, ImageModality
from cranioz.domain.imaging.volume import IntensityScale, Volume
from cranioz.domain.imaging.volume_geometry import VolumeGeometry
from cranioz.domain.imaging.volume_provenance import VolumeProvenance

PHANTOM_ID = "imaging-reference-asymmetric-v1"
PHANTOM_DIMENSIONS = (14, 12, 10)
PHANTOM_SHAPE_ZYX = (10, 12, 14)
PHANTOM_SPACING = (0.6, 0.7, 1.5)
PHANTOM_ORIGIN = (-12.0, -8.0, 20.0)
PHANTOM_DIRECTION = (
    (0.0, -1.0, 0.0),
    (1.0, 0.0, 0.0),
    (0.0, 0.0, 1.0),
)
PHANTOM_BACKGROUND_HU = -1000


@dataclass(frozen=True)
class PhantomRegion:
    """An axis-aligned intensity marker in voxel-index coordinates."""

    name: str
    value_hu: int
    start_ijk: tuple[int, int, int]
    stop_ijk: tuple[int, int, int]
    probe_ijk: tuple[int, int, int]


PHANTOM_REGIONS = (
    PhantomRegion(
        name="positive_x",
        value_hu=1000,
        start_ijk=(10, 1, 1),
        stop_ijk=(13, 4, 4),
        probe_ijk=(11, 2, 2),
    ),
    PhantomRegion(
        name="positive_y",
        value_hu=800,
        start_ijk=(1, 8, 1),
        stop_ijk=(4, 11, 4),
        probe_ijk=(2, 9, 2),
    ),
    PhantomRegion(
        name="positive_z",
        value_hu=600,
        start_ijk=(1, 1, 7),
        stop_ijk=(4, 4, 9),
        probe_ijk=(2, 2, 7),
    ),
    PhantomRegion(
        name="center",
        value_hu=1400,
        start_ijk=(6, 5, 4),
        stop_ijk=(8, 7, 6),
        probe_ijk=(7, 6, 5),
    ),
)


def build_reference_phantom() -> Volume:
    """Build the immutable Phase 4A reference Volume."""
    data = np.full(PHANTOM_SHAPE_ZYX, PHANTOM_BACKGROUND_HU, dtype=np.int16)

    for region in PHANTOM_REGIONS:
        x0, y0, z0 = region.start_ijk
        x1, y1, z1 = region.stop_ijk
        data[z0:z1, y0:y1, x0:x1] = region.value_hu

    geometry = VolumeGeometry(
        dimensions=PHANTOM_DIMENSIONS,
        origin=PHANTOM_ORIGIN,
        spacing=PHANTOM_SPACING,
        direction=PHANTOM_DIRECTION,
    )
    metadata = ImageMetadata(
        modality=ImageModality.CT,
        series_description=PHANTOM_ID,
    )
    provenance = VolumeProvenance(
        import_timestamp=datetime(2026, 1, 1, tzinfo=UTC),
        source_format="SYNTHETIC",
        import_parameters=(("reference_dataset", PHANTOM_ID),),
    )

    return Volume(
        data=data,
        geometry=geometry,
        metadata=metadata,
        intensity_scale=IntensityScale.HU,
        provenance=provenance,
        volume_id=PHANTOM_ID,
    )
