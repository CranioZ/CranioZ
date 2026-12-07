from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from cranioz.application.importing.contracts import (
    CategoryId,
    GeometricType,
    HandlerId,
    SourceStructure,
    SubcategoryId,
)
from cranioz.application.importing.definitions.model import (
    ImportCategoryDefinition,
    ImportSubcategoryDefinition,
)
from cranioz.application.importing.registry import ImportRegistry


@pytest.fixture
def fake_registry() -> ImportRegistry:
    scans_handler_id = HandlerId("handler.scans.arches")
    dicom_handler_id = HandlerId("handler.volume.dicom")

    categories = (
        ImportCategoryDefinition(
            id=CategoryId("scans"),
            label="Scans",
            subcategories=(
                ImportSubcategoryDefinition(
                    id=SubcategoryId("arches"),
                    label="Arches",
                    enabled=True,
                    handler=scans_handler_id,
                    geometric_type=GeometricType.MESH,
                    accepted_formats=(".stl", ".ply"),
                    source_structure=SourceStructure.FILE,
                ),
            ),
        ),
        ImportCategoryDefinition(
            id=CategoryId("volume"),
            label="Volume",
            subcategories=(
                ImportSubcategoryDefinition(
                    id=SubcategoryId("dicom"),
                    label="DICOM",
                    enabled=True,
                    handler=dicom_handler_id,
                    geometric_type=GeometricType.SCALAR_VOLUME,
                    accepted_formats=(".dcm",),
                    source_structure=SourceStructure.DIRECTORY,
                ),
            ),
        ),
    )
    handlers = {
        scans_handler_id: MagicMock(name="scans_handler"),
        dicom_handler_id: MagicMock(name="dicom_handler"),
    }
    return ImportRegistry(categories=categories, handlers=handlers)
