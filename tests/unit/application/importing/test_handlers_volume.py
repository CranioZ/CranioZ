"""Unit tests for the shared ``volume.dicom`` handler."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("pydicom")

from pydicom.dataset import Dataset, FileMetaDataset
from pydicom.uid import ExplicitVRLittleEndian, generate_uid

from cranioz.application.importing.contracts import (
    GeometricType,
    ImportContext,
    ImportOptions,
    ImportOrigin,
    ImportRequest,
    ImportSource,
    SourceStructure,
)
from cranioz.application.importing.errors import (
    ImportGeometryError,
    ImportSourceError,
)
from cranioz.application.importing.handlers.volume import VolumeImportHandler
from cranioz.domain.imaging.volume import Volume


class _NoopCancelToken:
    """A CancelToken that is never cancelled (for unit tests)."""

    @property
    def is_cancelled(self) -> bool:
        return False

    def raise_if_cancelled(self) -> None:
        return None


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


def _run(handler: VolumeImportHandler, path: Path):
    return handler.process(_request(path), lambda _v: None, _NoopCancelToken())[0]


def test_volume_handler_returns_scalar_volume(tmp_path: Path) -> None:
    series_uid = "1.2.3.4.5"
    for i in range(3):
        _write_synthetic_dcm(tmp_path / f"slice_{i:03d}.dcm", series_uid, i, float(i))

    prepared = _run(VolumeImportHandler(), tmp_path)

    assert prepared.geometric_type is GeometricType.SCALAR_VOLUME
    assert isinstance(prepared.payload, Volume)
    assert prepared.metadata.source_format == "dicom"
    assert prepared.metadata.coordinate_system == "RAS"
    assert prepared.metadata.units is None
    assert prepared.metadata.source_name == tmp_path.name
    assert prepared.warnings == ()


def test_volume_handler_uses_series_description_as_source_name(
    tmp_path: Path,
) -> None:
    for i in range(3):
        _write_synthetic_dcm(
            tmp_path / f"slice_{i:03d}.dcm",
            "1.2.3.4.5",
            i,
            float(i),
            series_description="Mandible CBCT",
        )

    prepared = _run(VolumeImportHandler(), tmp_path)

    assert prepared.metadata.source_name == "Mandible CBCT"


def test_volume_handler_default_tags_are_empty(tmp_path: Path) -> None:
    series_uid = "1.2.3.4.5"
    for i in range(3):
        _write_synthetic_dcm(tmp_path / f"slice_{i:03d}.dcm", series_uid, i, float(i))

    prepared = _run(VolumeImportHandler(), tmp_path)
    assert prepared.tags == ()


def test_volume_handler_rejects_missing_directory(tmp_path: Path) -> None:
    missing = tmp_path / "does-not-exist"
    with pytest.raises(ImportSourceError):
        _run(VolumeImportHandler(), missing)


def test_volume_handler_rejects_file_as_source(tmp_path: Path) -> None:
    file_path = tmp_path / "not-a-dir.dcm"
    file_path.write_bytes(b"")
    with pytest.raises(ImportSourceError):
        _run(VolumeImportHandler(), file_path)


def test_volume_handler_maps_reader_error_to_geometry_error(
    tmp_path: Path,
) -> None:
    # Empty directory: DicomSeriesReader raises "no files found".
    with pytest.raises(ImportGeometryError):
        _run(VolumeImportHandler(), tmp_path)
