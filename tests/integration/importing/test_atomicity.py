"""Atomicity: a failing Scene commit must not leave a partial store entry."""

from __future__ import annotations

from pathlib import Path

import pytest

from cranioz.application.importing.contracts import (
    GeometricType,
    HandlerId,
    ImportContext,
    ImportOptions,
    ImportOrigin,
    ImportRequest,
    ImportSource,
    SourceStructure,
)
from cranioz.application.importing.definitions.model import (
    ImportCategoryDefinition,
    ImportSubcategoryDefinition,
)
from cranioz.application.importing.errors import ImportOperationError
from cranioz.application.importing.handlers.mesh import MeshImportHandler
from cranioz.application.importing.registry import ImportRegistry
from cranioz.application.importing.service import ImportApplicationService
from cranioz.application.scene.handlers.scene_handlers import ImportObjectHandler
from cranioz.application.tasks.noop_task_manager import NoOpTaskManager
from cranioz.domain.scene.domain_object_store import DomainObjectStore


class _FailingScene:
    """Fake Scene whose add_object always raises (after store insert)."""

    scene_id = "scene-1"

    def add_object(self, object_id: str) -> None:
        raise RuntimeError("scene rejected the object")


@pytest.fixture
def stl_file(tmp_path: Path) -> Path:
    path = tmp_path / "arch.stl"
    path.write_text(
        "solid arch\n"
        "  facet normal 0 0 1\n"
        "    outer loop\n"
        "      vertex 0 0 0\n"
        "      vertex 1 0 0\n"
        "      vertex 0 1 0\n"
        "    endloop\n"
        "  endfacet\n"
        "endsolid arch\n"
    )
    return path


def test_failing_scene_rolls_back_store(stl_file):
    store = DomainObjectStore()
    commit = ImportObjectHandler(scene=_FailingScene(), store=store).handle

    categories = (
        ImportCategoryDefinition(
            id="scans",
            label="Scans",
            subcategories=(
                ImportSubcategoryDefinition(
                    id="arches",
                    label="Arches",
                    enabled=True,
                    handler=HandlerId("scans.mesh"),
                    geometric_type=GeometricType.MESH,
                    accepted_formats=("stl",),
                    source_structure=SourceStructure.FILE,
                ),
            ),
        ),
    )
    registry = ImportRegistry(
        categories=categories,
        handlers={HandlerId("scans.mesh"): MeshImportHandler()},
    )
    service = ImportApplicationService(
        registry=registry,
        task_manager=NoOpTaskManager(),
        dispatch_command=commit,
        scene_id="scene-1",
    )
    request = ImportRequest(
        context=ImportContext(project_id="p1", category="scans", subcategory="arches"),
        source=ImportSource(
            origin=ImportOrigin.FROM_FILE,
            structure=SourceStructure.FILE,
            paths=(stl_file,),
        ),
        options=ImportOptions(),
    )

    errors: list = []
    service.submit(request, on_error=errors.append)

    assert len(errors) == 1
    assert isinstance(errors[0], ImportOperationError)
    assert len(store) == 0
