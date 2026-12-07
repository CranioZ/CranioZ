"""Shared fixtures for Unified Import Window tests."""

from __future__ import annotations

from typing import Any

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
from cranioz.application.importing.handler import ImportHandler
from cranioz.application.importing.registry import ImportRegistry


class _FakeHandler(ImportHandler):
    def process(self, request: Any, progress: Any, cancel_token: Any) -> Any:
        raise NotImplementedError("Fake handler should not be called in the UI")


@pytest.fixture
def fake_registry() -> ImportRegistry:
    """Creates a registry with enabled categories for UI tests."""
    scans = ImportCategoryDefinition(
        id=CategoryId("scans"),
        label="Scans",
        subcategories=(
            ImportSubcategoryDefinition(
                id=SubcategoryId("arches"),
                label="Arches",
                enabled=True,
                handler=HandlerId("scans.mesh"),
                geometric_type=GeometricType.MESH,
                accepted_formats=("stl",),
                source_structure=SourceStructure.FILE,
                source_types=("file",),
            ),
        ),
    )

    volume = ImportCategoryDefinition(
        id=CategoryId("volume"),
        label="Volume",
        subcategories=(
            ImportSubcategoryDefinition(
                id=SubcategoryId("dicom"),
                label="DICOM",
                enabled=True,
                handler=HandlerId("volume.dicom"),
                geometric_type=GeometricType.SCALAR_VOLUME,
                accepted_formats=("dcm",),
                source_structure=SourceStructure.DIRECTORY,
                source_types=("directory",),
            ),
        ),
    )

    handlers = {
        HandlerId("scans.mesh"): _FakeHandler(),
        HandlerId("volume.dicom"): _FakeHandler(),
    }

    return ImportRegistry(categories=(scans, volume), handlers=handlers)
