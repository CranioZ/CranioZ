"""Load the real packaged category definitions (Slice 4B.3.3, Passo 0).

These tests read the packaged TOML files through ``load_categories()``
with no ``base_path``. They guard against the silent regression where
``scans.toml`` declared ``enabled = false`` / ``handler = "stl_mesh"``,
which caused the registry to omit ``scans.arches`` entirely.

Slice 4B.3.4 extends the same guard to ``volume.toml`` (``volume.dicom``).
"""

from __future__ import annotations

from cranioz.application.importing.contracts import (
    GeometricType,
    HandlerId,
    SourceStructure,
)
from cranioz.application.importing.definitions.loader import load_categories
from cranioz.application.importing.handlers.mesh import MeshImportHandler
from cranioz.application.importing.handlers.volume import VolumeImportHandler
from cranioz.application.importing.registry import ImportRegistry


def test_packaged_scans_arches_is_enabled_with_shared_handler() -> None:
    categories = load_categories()
    scans = next((c for c in categories if c.id == "scans"), None)
    assert scans is not None, "packaged definitions must include 'scans'"

    arches = next((s for s in scans.subcategories if s.id == "arches"), None)
    assert arches is not None, "scans must declare the 'arches' subcategory"
    assert arches.enabled is True
    assert arches.handler == HandlerId("scans.mesh")
    assert arches.geometric_type == "mesh"
    assert arches.accepted_formats == ("stl",)


def test_packaged_registry_exposes_scans_arches() -> None:
    registry = ImportRegistry(
        categories=load_categories(),
        handlers={HandlerId("scans.mesh"): MeshImportHandler()},
    )
    available = registry.available_subcategories("scans")
    assert any(sub.id == "arches" for sub in available)
    assert isinstance(registry.handler_for("scans", "arches"), MeshImportHandler)


def test_packaged_volume_dicom_is_enabled_with_shared_handler() -> None:
    categories = load_categories()
    volume = next((c for c in categories if c.id == "volume"), None)
    assert volume is not None, "packaged definitions must include 'volume'"

    dicom = next((s for s in volume.subcategories if s.id == "dicom"), None)
    assert dicom is not None, "volume must declare the 'dicom' subcategory"
    assert dicom.enabled is True
    assert dicom.handler == HandlerId("volume.dicom")
    assert dicom.geometric_type is GeometricType.SCALAR_VOLUME
    assert dicom.accepted_formats == ("dcm",)
    assert dicom.source_structure is SourceStructure.DIRECTORY


def test_packaged_registry_exposes_volume_dicom() -> None:
    registry = ImportRegistry(
        categories=load_categories(),
        handlers={
            HandlerId("scans.mesh"): MeshImportHandler(),
            HandlerId("volume.dicom"): VolumeImportHandler(),
        },
    )
    available = registry.available_subcategories("volume")
    assert any(sub.id == "dicom" for sub in available)
    assert isinstance(registry.handler_for("volume", "dicom"), VolumeImportHandler)
