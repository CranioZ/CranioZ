"""End-to-end Volume pipeline with NoOpTaskManager (Slice 4B.3.4).

Uses the real ImportObjectHandler as the command dispatcher to test
the full service -> handler -> store + Scene path deterministically.
The real CommandExecutor path is covered separately by
tests/unit/application/commands/test_executor.py and, for the async
variant, by tests/integration/importing/test_volume_pipeline_async.py.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np
import pytest

pytest.importorskip("pydicom")

from pydicom.dataset import Dataset, FileMetaDataset
from pydicom.uid import ExplicitVRLittleEndian, generate_uid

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
from cranioz.application.importing.handlers.volume import VolumeImportHandler
from cranioz.application.importing.registry import ImportRegistry
from cranioz.application.importing.service import ImportApplicationService
from cranioz.application.scene.handlers.scene_handlers import ImportObjectHandler
from cranioz.application.tasks.noop_task_manager import NoOpTaskManager
from cranioz.domain.imaging.volume import Volume
from cranioz.domain.scene.domain_object_store import DomainObjectStore
from cranioz.domain.scene.object_classification import ObjectClassification
from cranioz.domain.scene.scene import Scene


class _CallableDispatcher:
    """Adapts a plain callable to the CommandDispatcher protocol."""

    def __init__(self, fn: Callable[[Command], Any]) -> None:
        self._fn = fn

    def dispatch(self, command: Command) -> Any:
        return self._fn(command)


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


def test_volume_import_commits_to_store_and_scene(dicom_dir: Path) -> None:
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
        context=ImportContext(project_id="p1", category="volume", subcategory="dicom"),
        source=ImportSource(
            origin=ImportOrigin.FROM_FILE,
            structure=SourceStructure.DIRECTORY,
            paths=(dicom_dir,),
        ),
        options=ImportOptions(),
    )

    results: list = []
    service.submit(request, on_result=results.append)

    assert len(results) == 1
    result = results[0]
    assert len(result.imported_objects) == 1
    imported = result.imported_objects[0]
    assert imported.geometric_type is GeometricType.SCALAR_VOLUME
    assert imported.classification == ObjectClassification(category="volume", subcategory="dicom")
    assert store.contains(str(imported.object_id))
    record = store.get_record(str(imported.object_id))
    assert record.display_name == "Mandible CBCT"
    assert record.classification == imported.classification
    payload = store.get(str(imported.object_id))
    assert isinstance(payload, Volume)
    assert payload.metadata.series_instance_uid == "1.2.3.4.5"
    assert scene.contains(str(imported.object_id))
