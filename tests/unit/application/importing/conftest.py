"""Fixtures shared by ImportApplicationService unit tests (Slice 4B.3.3)."""

from __future__ import annotations

from datetime import datetime
from unittest.mock import MagicMock

import pytest

from cranioz.application.importing.contracts import (
    CategoryId,
    GeometricType,
    HandlerId,
    ImportMetadata,
    SourceStructure,
    SubcategoryId,
)
from cranioz.application.importing.definitions.model import (
    ImportCategoryDefinition,
    ImportSubcategoryDefinition,
)
from cranioz.application.importing.handler import PreparedImportObject
from cranioz.application.importing.registry import ImportRegistry
from cranioz.application.tasks.noop_task_manager import NoOpTaskManager


@pytest.fixture
def noop_task_manager() -> NoOpTaskManager:
    return NoOpTaskManager()


@pytest.fixture
def fake_registry() -> ImportRegistry:
    """A registry with one scans.arches subcategory and a fake handler."""
    scans_handler_id = HandlerId("handler.scans.arches")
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
    )

    def _fake_process(request, progress, cancel_token):
        return (
            PreparedImportObject(
                payload=object(),
                geometric_type=GeometricType.MESH,
                metadata=ImportMetadata(
                    source_name="arch.stl",
                    source_format="stl",
                    source_reference="arch.stl",
                    imported_at=datetime(2026, 12, 7),
                ),
            ),
        )

    handler = MagicMock(name="scans_handler")
    handler.process.side_effect = _fake_process
    handlers = {scans_handler_id: handler}
    return ImportRegistry(categories=categories, handlers=handlers)
