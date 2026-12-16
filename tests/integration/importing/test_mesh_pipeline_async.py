"""End-to-end Volume pipeline with the real QtTaskManager (Slice 4B.3.4).

Mirrors ``test_volume_pipeline.py`` but replaces ``NoOpTaskManager``
with the production ``QtTaskManager``. Callbacks are marshalled to the
GUI thread via ``QueuedConnection``; the tests wait with
``qtbot.waitUntil`` on ``threading.Event`` instances they control,
following the pattern in ``tests/unit/infrastructure/tasks/test_qt_task_manager.py``.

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

import numpy as np
import pytest
from pytestqt.qtbot import QtBot

pytest.importorskip("pydicom")

from pydicom.dataset import Dataset, FileMetaDataset
from pydicom.uid import ExplicitVRLittleEndian, generate_uid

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
from cranioz.application.importing.errors import (
    ImportGeometryError,
    ImportSourceError,
)
from cranioz.application.importing.handlers.volume import VolumeImportHandler
from cranioz.application.importing.registry import ImportRegistry
from cranioz.application.importing.service import ImportApplicationService
from cranioz.application.scene.commands.scene_commands import ImportObjectCommand
from cranioz.application.scene.handlers.scene_handlers import ImportObjectHandler
from cranioz.application.tasks.base import TaskState
from cranioz.domain.imaging.volume import Volume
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


def _write_synthetic_dcm(
    path: Path,
    series_uid: str,
    instance_number: int,
    z_position: float,
    *,
    rows: int = 4,
    cols: int = 4,
    series_description: str | None = None,
) -> None:
    file_meta = FileMetaDataset()
    file_meta.MediaStorageSOPClassUID = generate_uid()
    file_meta.MediaStorageSOPInstanceUID = generate_uid()
    file_meta.TransferSyntaxUID = ExplicitVRLittleEndian
    file_meta.ImplementationClassUID = generate_uid()

    ds = Dataset()
    ds.file_meta = file_meta
    ds.Modality = "CT"
    ds.Rows = rows
    ds.Columns = cols
    ds.BitsAllocated = 16
    ds.BitsStored = 16
    ds.HighBit = 15
    ds.PixelRepresentation = 1
    ds.SamplesPerPixel = 1
    ds.PhotometricInterpretation = "MONOCHROME2"
    ds.PixelSpacing = [0.5, 0.5]
    ds.SliceThickness = 1.0
    ds.ImagePositionPatient = [0.0, 0.0, z_position]
    ds.ImageOrientationPatient = [1.0, 0.0, 0.0, 0.0, 1.0, 0.0]
    ds.RescaleSlope = 1.0
    ds.RescaleIntercept = -1024.0
    ds.SeriesInstanceUID = series_uid
    ds.StudyInstanceUID = "1.2.3.4"
    ds.SOPInstanceUID = file_meta.MediaStorageSOPInstanceUID
    ds.SOPClassUID = file_meta.MediaStorageSOPClassUID
    ds.InstanceNumber = instance_number
    if series_description is not None:
        ds.SeriesDescription = series_description
    pixel_data = np.zeros((rows, cols), dtype=np.int16) + instance_number
    ds.PixelData = pixel_data.tobytes()
    ds.save_as(str(path), enforce_file_format=True)


@pytest.fixture
def dicom_dir(tmp_path: Path) -> Path:
    series_uid = "1.2.3.4.5"
    for i in range(3):
        _write_synthetic_dcm(
            tmp_path / f"slice_{i:03d}.dcm",
            series_uid,
            i,
            float(i),
            series_description="Mandible CBCT",
        )
    return tmp_path


def _registry() -> ImportRegistry:
    categories = (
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
    )
    return ImportRegistry(
        categories=categories,
        handlers={HandlerId("volume.dicom"): VolumeImportHandler()},
    )


def _request(path: Path) -> ImportRequest:
    return ImportRequest(
        context=ImportContext(project_id="p1", category="volume", subcategory="dicom"),
        source=ImportSource(
            origin=ImportOrigin.FROM_FILE,
            structure=SourceStructure.DIRECTORY,
            paths=(path,),
        ),
        options=ImportOptions(),
    )


def _wait_until(qtbot: QtBot, predicate: Callable[[], bool], timeout_ms: int = 3000) -> None:
    qtbot.waitUntil(predicate, timeout=timeout_ms)


# ----- Primary: async execution with _CallableDispatcher ----------------


def test_async_volume_import_commits_to_store_and_scene(
    task_manager: QtTaskManager, qtbot: QtBot, dicom_dir: Path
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

    handle = service.submit(_request(dicom_dir), on_result=_on_result)
    _wait_until(qtbot, done.is_set)

    assert handle.state is TaskState.COMPLETED
    assert len(results) == 1
    result = results[0]
    assert len(result.imported_objects) == 1
    imported = result.imported_objects[0]
    assert imported.geometric_type is GeometricType.SCALAR_VOLUME
    assert imported.classification == ObjectClassification(category="volume", subcategory="dicom")
    assert store.contains(str(imported.object_id))
    record = store.get_record(str(imported.object_id))
    assert record.display_name == "Mandible CBCT"
    payload = store.get(str(imported.object_id))
    assert isinstance(payload, Volume)
    assert payload.metadata.series_instance_uid == "1.2.3.4.5"
    assert scene.contains(str(imported.object_id))


def test_async_volume_import_reports_source_error(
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

    missing = tmp_path / "does-not-exist"
    handle = service.submit(_request(missing), on_error=_on_error)
    _wait_until(qtbot, done.is_set)

    assert handle.state is TaskState.FAILED
    assert len(errors) == 1
    assert isinstance(errors[0], ImportSourceError)
    assert not store  # nothing committed


def test_async_volume_import_reports_geometry_error(
    task_manager: QtTaskManager, qtbot: QtBot, tmp_path: Path
) -> None:
    """An empty directory is a valid source but an invalid DICOM series."""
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

    handle = service.submit(_request(tmp_path), on_error=_on_error)
    _wait_until(qtbot, done.is_set)

    assert handle.state is TaskState.FAILED
    assert len(errors) == 1
    assert isinstance(errors[0], ImportGeometryError)
    assert not store  # nothing committed


# ----- Secondary: real CommandExecutor path -----------------------------


def test_async_volume_import_through_command_executor(
    task_manager: QtTaskManager, qtbot: QtBot, dicom_dir: Path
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

    service.submit(_request(dicom_dir), on_result=_on_result)
    _wait_until(qtbot, done.is_set)

    assert len(results) == 1
    result = results[0]
    assert len(result.imported_objects) == 1
    assert store.contains(str(result.imported_objects[0].object_id))
    assert scene.contains(str(result.imported_objects[0].object_id))
    # Imports are not reversible in this slice.
    assert executor.can_undo() is False
