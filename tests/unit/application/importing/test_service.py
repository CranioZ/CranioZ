"""Unit tests for ImportApplicationService (Slice 4B.3.3).

Lives in tests/unit/application/importing/ so the local conftest.py
supplies `fake_registry` and `noop_task_manager`. Uses a fake handler,
the shared fake registry, and the NoOpTaskManager (synchronous and
deterministic).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

import pytest

from cranioz.application.commands.base import Command
from cranioz.application.importing.contracts import (
    GeometricType,
    HandlerId,
    ImportContext,
    ImportMetadata,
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
from cranioz.application.importing.errors import (
    ImportCompatibilityError,
    ImportOperationError,
    ImportSourceError,
    UnsupportedImportFormat,
)
from cranioz.application.importing.handler import PreparedImportObject
from cranioz.application.importing.registry import ImportRegistry
from cranioz.application.importing.service import ImportApplicationService
from cranioz.application.scene.commands.scene_commands import ImportObjectCommand
from cranioz.application.tasks.base import CancelToken
from cranioz.application.tasks.noop_task_manager import NoOpTaskManager
from cranioz.domain.scene.object_classification import ObjectClassification


class _RecordingDispatcher:
    """A CommandDispatcher that records every dispatched command."""

    def __init__(self) -> None:
        self.commands: list[Command] = []

    def dispatch(self, command: Command) -> Any:
        self.commands.append(command)
        return None


@dataclass
class _FakeHandler:
    """A handler that returns a fixed PreparedImportObject tuple."""

    prepared: PreparedImportObject

    def process(
        self,
        request: ImportRequest,
        progress: Callable[[float], None],
        cancel_token: CancelToken,
    ) -> tuple[PreparedImportObject, ...]:
        cancel_token.raise_if_cancelled()
        return (self.prepared,)


class _BoomHandler:
    """A handler that raises a non-import exception."""

    def process(
        self,
        request: ImportRequest,
        progress: Callable[[float], None],
        cancel_token: CancelToken,
    ) -> tuple[PreparedImportObject, ...]:
        raise RuntimeError("boom")


def _install_handler(
    registry: ImportRegistry,
    handler: _FakeHandler | _BoomHandler,
) -> None:
    """Replace the fake registry's handler for scans.arches.

    ImportRegistry is a pure in-memory structure whose handlers are
    supplied at construction; tests that need a specific handler
    overwrite the map entry directly.
    """
    registry._handlers["handler.scans.arches"] = handler


def _request(path: Path) -> ImportRequest:
    return ImportRequest(
        context=ImportContext(project_id="p1", category="scans", subcategory="arches"),
        source=ImportSource(
            origin=ImportOrigin.FROM_FILE,
            structure=SourceStructure.FILE,
            paths=(path,),
        ),
        options=ImportOptions(),
    )


def _prepared(
    path: Path,
    geometric_type: GeometricType = GeometricType.MESH,
    tags: tuple[str, ...] = (),
) -> PreparedImportObject:
    return PreparedImportObject(
        payload=object(),
        geometric_type=geometric_type,
        metadata=ImportMetadata(
            source_name=path.name,
            source_format="stl",
            source_reference=str(path),
            imported_at=datetime(2026, 12, 7),
        ),
        tags=tags,
    )


def _volume_registry(handler: _FakeHandler) -> ImportRegistry:
    """Local registry with a volume.dicom definition for directory tests."""
    return ImportRegistry(
        categories=(
            ImportCategoryDefinition(
                id="volume",
                label="Volume",
                subcategories=(
                    ImportSubcategoryDefinition(
                        id="dicom",
                        label="DICOM",
                        enabled=True,
                        handler=HandlerId("volume.dicom"),
                        geometric_type=GeometricType.SCALAR_VOLUME,
                        accepted_formats=("dcm",),
                        source_structure=SourceStructure.DIRECTORY,
                    ),
                ),
            ),
        ),
        handlers={HandlerId("volume.dicom"): handler},
    )


@pytest.fixture
def stl_file(tmp_path: Path) -> Path:
    path = tmp_path / "arch.stl"
    path.write_bytes(b"solid arch\nendsolid arch\n")
    return path


def _service(
    fake_registry: ImportRegistry,
    noop_task_manager: NoOpTaskManager,
    dispatch_command: _RecordingDispatcher,
) -> ImportApplicationService:
    return ImportApplicationService(
        registry=fake_registry,
        task_manager=noop_task_manager,
        dispatch_command=dispatch_command,
        scene_id="scene-1",
    )


def test_submit_commits_and_returns_result(
    fake_registry: ImportRegistry,
    noop_task_manager: NoOpTaskManager,
    stl_file: Path,
) -> None:
    prepared = _prepared(stl_file)
    _install_handler(fake_registry, _FakeHandler(prepared))
    dispatcher = _RecordingDispatcher()
    service = _service(fake_registry, noop_task_manager, dispatcher)
    results: list = []

    service.submit(_request(stl_file), on_result=results.append)

    assert len(results) == 1
    assert len(results[0].imported_objects) == 1
    imported = results[0].imported_objects[0]
    assert imported.geometric_type is GeometricType.MESH
    assert imported.classification == ObjectClassification(category="scans", subcategory="arches")
    assert len(dispatcher.commands) == 1
    command = dispatcher.commands[0]
    assert isinstance(command, ImportObjectCommand)
    assert command.scene_id == "scene-1"
    assert command.display_name == "arch.stl"
    assert command.is_reversible is False
    assert command.tags == ()


def test_tags_merge_definition_and_handler_tags(
    fake_registry: ImportRegistry,
    noop_task_manager: NoOpTaskManager,
    stl_file: Path,
) -> None:
    prepared = _prepared(
        stl_file,
        tags=("handler-tag", "arch"),
    )
    category = ImportCategoryDefinition(
        id="scans",
        label="Scans",
        subcategories=(
            ImportSubcategoryDefinition(
                id="arches",
                label="Arches",
                enabled=True,
                handler=HandlerId("scans.arches"),
                geometric_type=GeometricType.MESH,
                accepted_formats=("stl",),
                source_structure=SourceStructure.FILE,
                default_tags=("def-tag", "arch"),
            ),
        ),
    )
    registry = ImportRegistry(
        categories=(category,),
        handlers={HandlerId("scans.arches"): _FakeHandler(prepared)},
    )
    dispatcher = _RecordingDispatcher()
    service = ImportApplicationService(
        registry=registry,
        task_manager=noop_task_manager,
        dispatch_command=dispatcher,
        scene_id="scene-1",
    )
    results: list = []
    service.submit(_request(stl_file), on_result=results.append)

    command = dispatcher.commands[0]
    assert isinstance(command, ImportObjectCommand)
    # Definition tags first, then handler tags, deduplicated preserving order.
    assert command.tags == ("def-tag", "arch", "handler-tag")


def test_dispatched_command_carries_handler_metadata(
    fake_registry: ImportRegistry,
    noop_task_manager: NoOpTaskManager,
    stl_file: Path,
) -> None:
    prepared = _prepared(stl_file)
    _install_handler(fake_registry, _FakeHandler(prepared))
    dispatcher = _RecordingDispatcher()
    service = _service(fake_registry, noop_task_manager, dispatcher)
    results: list = []

    service.submit(_request(stl_file), on_result=results.append)

    assert len(results) == 1
    assert len(dispatcher.commands) == 1
    command = dispatcher.commands[0]
    assert isinstance(command, ImportObjectCommand)
    assert command.import_metadata == prepared.metadata
    assert command.import_metadata.source_reference == str(stl_file)


def test_geometric_type_mismatch_is_compatibility_error(
    fake_registry: ImportRegistry,
    noop_task_manager: NoOpTaskManager,
    stl_file: Path,
) -> None:
    prepared = _prepared(stl_file, geometric_type=GeometricType.SCALAR_VOLUME)
    _install_handler(fake_registry, _FakeHandler(prepared))
    service = _service(fake_registry, noop_task_manager, _RecordingDispatcher())
    errors: list = []

    service.submit(_request(stl_file), on_error=errors.append)

    assert len(errors) == 1
    assert isinstance(errors[0], ImportCompatibilityError)


def test_missing_source_raises_source_error(
    fake_registry: ImportRegistry,
    noop_task_manager: NoOpTaskManager,
    tmp_path: Path,
) -> None:
    prepared = _prepared(tmp_path / "missing.stl")
    _install_handler(fake_registry, _FakeHandler(prepared))
    service = _service(fake_registry, noop_task_manager, _RecordingDispatcher())
    errors: list = []

    service.submit(_request(tmp_path / "missing.stl"), on_error=errors.append)

    assert len(errors) == 1
    assert isinstance(errors[0], ImportSourceError)


def test_unsupported_format_raises_unsupported_error(
    fake_registry: ImportRegistry,
    noop_task_manager: NoOpTaskManager,
    tmp_path: Path,
) -> None:
    obj_file = tmp_path / "arch.obj"
    obj_file.write_bytes(b"v 0 0 0\n")
    prepared = _prepared(obj_file)
    _install_handler(fake_registry, _FakeHandler(prepared))
    service = _service(fake_registry, noop_task_manager, _RecordingDispatcher())
    errors: list = []

    service.submit(_request(obj_file), on_error=errors.append)

    assert len(errors) == 1
    assert isinstance(errors[0], UnsupportedImportFormat)


def test_unexpected_error_is_wrapped_as_operation_error(
    fake_registry: ImportRegistry,
    noop_task_manager: NoOpTaskManager,
    stl_file: Path,
) -> None:
    """A handler that raises a non-import exception surfaces as ImportOperationError."""
    _install_handler(fake_registry, _BoomHandler())
    service = _service(fake_registry, noop_task_manager, _RecordingDispatcher())
    errors: list = []

    service.submit(_request(stl_file), on_error=errors.append)

    assert len(errors) == 1
    assert isinstance(errors[0], ImportOperationError)
    assert "boom" in str(errors[0])


def test_directory_source_is_accepted(
    noop_task_manager: NoOpTaskManager,
    tmp_path: Path,
) -> None:
    """Slice 4B.3.4: a directory source is validated structurally.

    ``volume.dicom`` declares ``source_structure=directory`` and
    ``accepted_formats=("dcm",)``. A directory has no suffix, so the
    old suffix-based validation would reject it unconditionally.
    """
    prepared = _prepared(tmp_path, geometric_type=GeometricType.SCALAR_VOLUME)
    dispatcher = _RecordingDispatcher()
    service = ImportApplicationService(
        registry=_volume_registry(_FakeHandler(prepared)),
        task_manager=noop_task_manager,
        dispatch_command=dispatcher,
        scene_id="scene-1",
    )
    request = ImportRequest(
        context=ImportContext(project_id="p1", category="volume", subcategory="dicom"),
        source=ImportSource(
            origin=ImportOrigin.FROM_FILE,
            structure=SourceStructure.DIRECTORY,
            paths=(tmp_path,),
        ),
        options=ImportOptions(),
    )
    results: list = []

    service.submit(request, on_result=results.append)

    assert len(results) == 1
    assert len(results[0].imported_objects) == 1
    imported = results[0].imported_objects[0]
    assert imported.geometric_type is GeometricType.SCALAR_VOLUME
    assert len(dispatcher.commands) == 1
    assert dispatcher.commands[0].classification == ObjectClassification(
        category="volume", subcategory="dicom"
    )


def test_directory_source_rejects_file(
    noop_task_manager: NoOpTaskManager,
    tmp_path: Path,
) -> None:
    """A directory source declared as such must reject a file path."""
    prepared = _prepared(tmp_path, geometric_type=GeometricType.SCALAR_VOLUME)
    service = ImportApplicationService(
        registry=_volume_registry(_FakeHandler(prepared)),
        task_manager=noop_task_manager,
        dispatch_command=_RecordingDispatcher(),
        scene_id="scene-1",
    )
    file_path = tmp_path / "x.dcm"
    file_path.write_bytes(b"")
    request = ImportRequest(
        context=ImportContext(project_id="p1", category="volume", subcategory="dicom"),
        source=ImportSource(
            origin=ImportOrigin.FROM_FILE,
            structure=SourceStructure.DIRECTORY,
            paths=(file_path,),
        ),
        options=ImportOptions(),
    )
    errors: list = []

    service.submit(request, on_error=errors.append)

    assert len(errors) == 1
    assert isinstance(errors[0], ImportSourceError)
    assert "not a directory" in str(errors[0])
