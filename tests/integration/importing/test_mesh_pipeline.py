"""End-to-end Mesh pipeline with NoOpTaskManager (Slice 4B.3.3).

Uses the real ImportObjectHandler as the command dispatcher to test
the full service -> handler -> store + Scene path deterministically.
The real CommandExecutor path is covered separately by
tests/unit/application/commands/test_executor.py.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from cranioz.application.commands.base import Command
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
from cranioz.application.importing.handlers.mesh import MeshImportHandler
from cranioz.application.importing.registry import ImportRegistry
from cranioz.application.importing.service import ImportApplicationService
from cranioz.application.scene.handlers.scene_handlers import ImportObjectHandler
from cranioz.application.tasks.noop_task_manager import NoOpTaskManager
from cranioz.domain.scene.domain_object_store import DomainObjectStore
from cranioz.domain.scene.object_classification import ObjectClassification
from cranioz.domain.scene.scene import Scene


class _CallableDispatcher:
    """Adapts a plain callable to the CommandDispatcher protocol."""

    def __init__(self, fn: Callable[[Command], Any]) -> None:
        self._fn = fn

    def dispatch(self, command: Command) -> Any:
        return self._fn(command)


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


def _registry() -> ImportRegistry:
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
    return ImportRegistry(
        categories=categories,
        handlers={HandlerId("scans.mesh"): MeshImportHandler()},
    )


def test_mesh_import_commits_to_store_and_scene(stl_file: Path) -> None:
    scene = Scene(scene_id="scene-1")
    store = DomainObjectStore()
    commit = _CallableDispatcher(ImportObjectHandler(scene=scene, store=store).handle)

    service = ImportApplicationService(
        registry=_registry(),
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

    results: list = []
    service.submit(request, on_result=results.append)

    assert len(results) == 1
    result = results[0]
    assert len(result.imported_objects) == 1
    imported = result.imported_objects[0]
    assert imported.geometric_type is GeometricType.MESH
    assert imported.classification == ObjectClassification(category="scans", subcategory="arches")
    assert store.contains(str(imported.object_id))
    record = store.get_record(str(imported.object_id))
    assert record.display_name == "arch.stl"
    assert record.classification == imported.classification
    assert record.import_metadata is not None
    assert record.import_metadata.source_reference == str(stl_file)
    assert scene.contains(str(imported.object_id))


class _TagProducingHandler:
    """A handler that returns a PreparedImportObject with tags."""

    def process(
        self,
        request: ImportRequest,
        progress: Callable[[float], None],
        cancel_token: Any,
    ) -> tuple[Any, ...]:
        from cranioz.application.importing.handler import PreparedImportObject
        from cranioz.application.importing.contracts import (
            GeometricType,
            ImportMetadata,
        )
        from datetime import UTC, datetime

        path = request.source.paths[0]
        metadata = ImportMetadata(
            source_name=Path(path).name,
            source_format="stl",
            source_reference=str(path),
            imported_at=datetime.now(UTC),
        )
        prepared = PreparedImportObject(
            payload=object(),
            geometric_type=GeometricType.MESH,
            metadata=metadata,
            tags=("handler-tag", "arch"),
        )
        return (prepared,)


def test_mesh_import_with_merged_tags(stl_file: Path) -> None:
    """End-to-end: definition default_tags + handler tags are merged on StoredObject."""
    scene = Scene(scene_id="scene-1")
    store = DomainObjectStore()
    commit = _CallableDispatcher(ImportObjectHandler(scene=scene, store=store).handle)

    category = ImportCategoryDefinition(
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
                default_tags=("definition-tag", "arch"),
            ),
        ),
    )
    registry = ImportRegistry(
        categories=(category,),
        handlers={HandlerId("scans.mesh"): _TagProducingHandler()},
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

    results: list = []
    service.submit(request, on_result=results.append)

    assert len(results) == 1
    imported = results[0].imported_objects[0]
    record = store.get_record(str(imported.object_id))
    # Definition tags first, then handler tags, deduplicated preserving order.
    assert record.tags == ("definition-tag", "arch", "handler-tag")
    assert record.import_metadata is not None
    assert record.import_metadata.source_reference == str(stl_file)
    assert record.classification == ObjectClassification(category="scans", subcategory="arches")
