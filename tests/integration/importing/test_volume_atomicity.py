"""Atomicity: a failing Scene commit must not leave a partial store entry (Volume)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("pydicom")

from pydicom.dataset import Dataset, FileMetaDataset
from pydicom.uid import ExplicitVRLittleEndian, generate_uid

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
from cranioz.application.importing.handlers.volume import VolumeImportHandler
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


def _write_synthetic_dcm(
    path: Path,
    series_uid: str,
    instance_number: int,
    z_position: float,
    *,
    rows: int = 4,
    cols: int = 4,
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
    pixel_data = np.zeros((rows, cols), dtype=np.int16) + instance_number
    ds.PixelData = pixel_data.tobytes()
    ds.save_as(str(path), enforce_file_format=True)


@pytest.fixture
def dicom_dir(tmp_path: Path) -> Path:
    for i in range(3):
        _write_synthetic_dcm(tmp_path / f"slice_{i:03d}.dcm", "1.2.3.4.5", i, float(i))
    return tmp_path


def test_failing_scene_rolls_back_store(dicom_dir: Path) -> None:
    store = DomainObjectStore()
    commit = ImportObjectHandler(scene=_FailingScene(), store=store).handle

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
    registry = ImportRegistry(
        categories=categories,
        handlers={HandlerId("volume.dicom"): VolumeImportHandler()},
    )
    service = ImportApplicationService(
        registry=registry,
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

    errors: list = []
    service.submit(request, on_error=errors.append)

    assert len(errors) == 1
    assert isinstance(errors[0], ImportOperationError)
    assert len(store) == 0
