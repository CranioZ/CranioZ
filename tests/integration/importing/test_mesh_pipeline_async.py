"""End-to-end Mesh pipeline with the real QtTaskManager (Slice 4B.3.3).

Mirrors ``test_mesh_pipeline.py`` but replaces ``NoOpTaskManager`` with
the production ``QtTaskManager``. Callbacks are marshalled to the GUI
thread via ``QueuedConnection``; the tests wait with ``qtbot.waitUntil``
on ``threading.Event`` instances they control, following the pattern in
``tests/unit/infrastructure/tasks/test_qt_task_manager.py``.

The primary success/error tests use ``_CallableDispatcher`` (the same
adapter as the deterministic pipeline test) so the only variable under
test is the async execution path. A secondary test exercises the real
``CommandExecutor`` to cover the production commit path.
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from pytestqt.qtbot import QtBot

from cranioz.application.commands.base import Command
from cranioz.application.commands.executor import CommandExecutor
from cranioz.application.commands.in_memory_bus import InMemoryCommandBus
from cranioz.application.commands.stack import InMemoryCommandStack
from cranioz.application.commands.transaction import InMemoryTransactionManager
from cranioz.application.event_bus import EventBus
from cranioz.application.importing.contracts import (
    GeometricType,
    HandlerId,
    ImportContext,
    ImportOptions,
    ImportOrigin,
    ImportRequest,
    ImportResult,
    ImportSource,
    SourceStructure,
)
from cranioz.application.importing.definitions.model import (
    ImportCategoryDefinition,
    ImportSubcategoryDefinition,
)
from cranioz.application.importing.errors import ImportSourceError
from cranioz.application.importing.handlers.mesh import MeshImportHandler
from cranioz.application.importing.registry import ImportRegistry
from cranioz.application.importing.service import ImportApplicationService
from cranioz.application.scene.commands.scene_commands import ImportObjectCommand
from cranioz.application.scene.handlers.scene_handlers import ImportObjectHandler
from cranioz.application.tasks.base import TaskState
from cranioz.domain.scene.domain_object_store import DomainObjectStore
from cranioz.domain.scene.object_classification import ObjectClassification
from cranioz.domain.scene.scene import Scene
from cranioz.infrastructure.tasks.qt_task_manager import QtTaskManager


class _CallableDispatcher:
    """Adapts a plain callable to the CommandDispatcher protocol."""

    def __init__(self, fn: Callable[[Command], Any]) -> None:
        self._fn = fn

    def dispatch(self, command: Command) -> Any:
        return self._fn(command)


@pytest.fixture
def task_manager(qapp: Any) -> QtTaskManager:
    tm = QtTaskManager(max_threads=2)
    yield tm
    tm.shutdown(grace_seconds=2.0)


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


def _wait_until(qtbot: QtBot, predicate: Callable[[], bool], timeout_ms: int = 3000) -> None:
    qtbot.waitUntil(predicate, timeout=timeout_ms)


# ----- Primary: async execution with _CallableDispatcher ----------------


def test_async_mesh_import_commits_to_store_and_scene(
    task_manager: QtTaskManager, qtbot: QtBot, stl_file: Path
) -> None:
    scene = Scene(scene_id="scene-1")
    store = DomainObjectStore()
    commit = _CallableDispatcher(ImportObjectHandler(scene=scene, store=store).handle)

    service = ImportApplicationService(
        registry=_registry(),
        task_manager=task_manager,
        dispatch_command=commit,
        scene_id="scene-1",
    )

    results: list[ImportResult] = []
    done = threading.Event()

    def _on_result(value: ImportResult) -> None:
        results.append(value)
        done.set()

    handle = service.submit(_request(stl_file), on_result=_on_result)
    _wait_until(qtbot, done.is_set)

    assert handle.state is TaskState.COMPLETED
    assert len(results) == 1
    result = results[0]
    assert result.geometric_type is GeometricType.MESH
    assert result.classification == ObjectClassification(category="scans", subcategory="arches")
    assert store.contains(str(result.object_id))
    record = store.get_record(str(result.object_id))
    assert record.display_name == "arch.stl"
    assert scene.contains(str(result.object_id))


def test_async_mesh_import_reports_source_error(
    task_manager: QtTaskManager, qtbot: QtBot, tmp_path: Path
) -> None:
    scene = Scene(scene_id="scene-1")
    store = DomainObjectStore()
    commit = _CallableDispatcher(ImportObjectHandler(scene=scene, store=store).handle)

    service = ImportApplicationService(
        registry=_registry(),
        task_manager=task_manager,
        dispatch_command=commit,
        scene_id="scene-1",
    )

    errors: list[BaseException] = []
    done = threading.Event()

    def _on_error(exc: BaseException) -> None:
        errors.append(exc)
        done.set()

    missing = tmp_path / "missing.stl"
    handle = service.submit(_request(missing), on_error=_on_error)
    _wait_until(qtbot, done.is_set)

    assert handle.state is TaskState.FAILED
    assert len(errors) == 1
    assert isinstance(errors[0], ImportSourceError)
    assert not store  # nothing committed


# ----- Secondary: real CommandExecutor path -----------------------------


def test_async_mesh_import_through_command_executor(
    task_manager: QtTaskManager, qtbot: QtBot, stl_file: Path
) -> None:
    scene = Scene(scene_id="scene-1")
    store = DomainObjectStore()

    bus = InMemoryCommandBus()
    bus.register(
        ImportObjectCommand,
        ImportObjectHandler(scene=scene, store=store),
    )
    executor = CommandExecutor(
        command_bus=bus,
        command_stack=InMemoryCommandStack(),
        event_bus=EventBus(),
        transaction_manager=InMemoryTransactionManager(),
    )

    service = ImportApplicationService(
        registry=_registry(),
        task_manager=task_manager,
        dispatch_command=executor,
        scene_id="scene-1",
    )

    results: list[ImportResult] = []
    done = threading.Event()

    def _on_result(value: ImportResult) -> None:
        results.append(value)
        done.set()

    service.submit(_request(stl_file), on_result=_on_result)
    _wait_until(qtbot, done.is_set)

    assert len(results) == 1
    result = results[0]
    assert store.contains(str(result.object_id))
    assert scene.contains(str(result.object_id))
    # Imports are not reversible in this slice.
    assert executor.can_undo() is False
