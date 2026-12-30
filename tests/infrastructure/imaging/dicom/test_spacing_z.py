# Regression test for Z spacing calculation from ImagePositionPatient

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
from pydicom.dataset import Dataset, FileMetaDataset
from pydicom.tag import Tag
from pydicom.uid import (
    CTImageStorage,
    ExplicitVRLittleEndian,
    generate_uid,
)

from cranioz.infrastructure.imaging.dicom.dicom_series_reader import (
    DicomSeriesReader,
)


def _write_synthetic_dcm(
    path: Path,
    *,
    study_uid: str,
    series_uid: str,
    implementation_uid: str,
    instance_number: int,
    z_position: float,
    rows: int = 4,
    cols: int = 4,
    slice_thickness: float = 1.0,
) -> None:
    sop_instance_uid = generate_uid()

    file_meta = FileMetaDataset()
    file_meta.MediaStorageSOPClassUID = CTImageStorage
    file_meta.MediaStorageSOPInstanceUID = sop_instance_uid
    file_meta.TransferSyntaxUID = ExplicitVRLittleEndian
    file_meta.add_new(Tag(0x0002, 0x0012), "UI", implementation_uid)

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
    ds.SliceThickness = slice_thickness
    ds.ImagePositionPatient = [0.0, 0.0, z_position]
    ds.ImageOrientationPatient = [1.0, 0.0, 0.0, 0.0, 1.0, 0.0]

    ds.RescaleSlope = 1.0
    ds.RescaleIntercept = -1024.0

    ds.StudyInstanceUID = study_uid
    ds.SeriesInstanceUID = series_uid
    ds.SOPInstanceUID = sop_instance_uid
    ds.SOPClassUID = CTImageStorage
    ds.InstanceNumber = instance_number

    pixel_data = np.full((rows, cols), instance_number, dtype=np.int16)
    ds.PixelData = pixel_data.tobytes()

    ds.save_as(str(path), enforce_file_format=True)


@pytest.fixture
def spacing_regression_series(tmp_path: Path) -> Path:
    study_uid = generate_uid()
    series_uid = generate_uid()
    implementation_uid = generate_uid()

    positions = [0.0, 0.2, 0.4, 0.6]

    for instance_number, z_position in enumerate(positions, start=1):
        _write_synthetic_dcm(
            tmp_path / f"slice_{instance_number:03d}.dcm",
            study_uid=study_uid,
            series_uid=series_uid,
            implementation_uid=implementation_uid,
            instance_number=instance_number,
            z_position=z_position,
            slice_thickness=1.0,
        )

    return tmp_path


def test_spacing_z_from_image_position_patient(
    spacing_regression_series: Path,
) -> None:
    reader = DicomSeriesReader()
    volume, _ = reader.read(spacing_regression_series)

    assert volume.spacing[2] == pytest.approx(0.2, abs=0.01), (
        f"spacing_z={volume.spacing[2]}. Expected approximately 0.2 mm "
        "from ImagePositionPatient differences. If the result is near "
        "1.0 mm, the reader is using SliceThickness instead."
    )
