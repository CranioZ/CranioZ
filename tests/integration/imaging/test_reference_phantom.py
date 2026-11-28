"""Reference geometry and NumPy-to-VTK checks for the Phase 4A phantom."""

from __future__ import annotations

import numpy as np
import pytest
from tests.fixtures.imaging.reference_phantom import (
    PHANTOM_BACKGROUND_HU,
    PHANTOM_DIMENSIONS,
    PHANTOM_DIRECTION,
    PHANTOM_ID,
    PHANTOM_ORIGIN,
    PHANTOM_REGIONS,
    PHANTOM_SPACING,
    build_reference_phantom,
)

pytest.importorskip("vtk")

from cranioz.domain.imaging.volume import IntensityScale  # noqa: E402
from cranioz.infrastructure.visualization.vtk_image_adapter import (  # noqa: E402
    VtkImageAdapter,
)

pytestmark = pytest.mark.integration


def test_reference_phantom_defines_its_physical_geometry() -> None:
    volume = build_reference_phantom()

    assert volume.volume_id == PHANTOM_ID
    assert volume.geometry.dimensions == PHANTOM_DIMENSIONS
    assert volume.geometry.spacing == PHANTOM_SPACING
    assert volume.geometry.origin == PHANTOM_ORIGIN
    assert volume.geometry.direction == PHANTOM_DIRECTION
    assert volume.intensity_scale is IntensityScale.HU
    assert volume.metadata.series_description == PHANTOM_ID


def test_reference_phantom_is_deterministic() -> None:
    first = build_reference_phantom()
    second = build_reference_phantom()

    assert np.array_equal(first.data, second.data)
    assert first.geometry == second.geometry
    assert first.provenance == second.provenance


def test_reference_phantom_has_distinct_probe_intensities() -> None:
    volume = build_reference_phantom()

    assert volume.data[5, 5, 5] == PHANTOM_BACKGROUND_HU
    for region in PHANTOM_REGIONS:
        x, y, z = region.probe_ijk
        assert volume.data[z, y, x] == region.value_hu


def test_reference_phantom_probes_resolve_through_volume_geometry() -> None:
    volume = build_reference_phantom()

    for region in PHANTOM_REGIONS:
        world = volume.geometry.index_to_world(region.probe_ijk)
        assert volume.sample_world(world) == region.value_hu

    outside = volume.geometry.index_to_world(PHANTOM_DIMENSIONS)
    assert volume.sample_world(outside) is None


def test_vtk_adapter_preserves_reference_geometry_and_intensities() -> None:
    volume = build_reference_phantom()
    image = VtkImageAdapter().to_vtk(volume)

    assert image.GetDimensions() == PHANTOM_DIMENSIONS
    assert image.GetSpacing() == pytest.approx(PHANTOM_SPACING)
    assert image.GetOrigin() == pytest.approx(PHANTOM_ORIGIN)

    direction = image.GetDirectionMatrix()
    for row in range(3):
        for column in range(3):
            assert direction.GetElement(row, column) == pytest.approx(
                PHANTOM_DIRECTION[row][column]
            )

    for region in PHANTOM_REGIONS:
        x, y, z = region.probe_ijk
        assert image.GetScalarComponentAsFloat(x, y, z, 0) == region.value_hu

    x, y, z = 0, 0, 0
    assert image.GetScalarComponentAsFloat(x, y, z, 0) == PHANTOM_BACKGROUND_HU


@pytest.mark.parametrize("probe_ijk", [(0, 0, 0), (13, 11, 9), (7, 6, 5)])
def test_vtk_adapter_preserves_reference_physical_coordinates(
    probe_ijk: tuple[int, int, int],
) -> None:
    volume = build_reference_phantom()
    image = VtkImageAdapter().to_vtk(volume)
    physical = [0.0, 0.0, 0.0]

    image.TransformIndexToPhysicalPoint(probe_ijk, physical)

    assert tuple(physical) == pytest.approx(volume.geometry.index_to_world(probe_ijk))
