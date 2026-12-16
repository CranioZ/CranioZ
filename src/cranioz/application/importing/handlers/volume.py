"""Volume import handler for the Volume category.

Implements the shared ``volume.dicom`` handler. The handler reads a
DICOM directory through ``DicomSeriesReader`` and returns a
``PreparedImportObject`` carrying the ``Volume`` payload and
provenance metadata.

The handler does not classify, does not generate object IDs, and does
not commit: the service owns those (import_objects.md §22, §23).

The DICOM reader converts the series from LPS to RAS, so the metadata
declares ``coordinate_system="RAS"``. ``units`` is left ``None``
because DICOM does not declare a unit; the ``Volume`` payload already
carries the spacing and direction.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

from cranioz.application.importing.contracts import (
    GeometricType,
    ImportMetadata,
    ImportRequest,
)
from cranioz.application.importing.errors import (
    ImportGeometryError,
    ImportSourceError,
)
from cranioz.application.importing.handler import PreparedImportObject
from cranioz.application.tasks.base import CancelToken
from cranioz.infrastructure.imaging.dicom.dicom_series_reader import (
    DicomSeriesReader,
    DicomSeriesReaderError,
)


class VolumeImportHandler:
    """Shared handler for ``volume.dicom``."""

    def process(
        self,
        request: ImportRequest,
        progress: Callable[[float], None],
        cancel_token: CancelToken,
    ) -> tuple[PreparedImportObject, ...]:
        paths = request.source.paths
        if not paths:
            raise ImportSourceError("volume import requires a source directory")

        path = Path(paths[0])
        if not path.is_dir():
            raise ImportSourceError(f"source is not a directory: {path}")

        progress(0.05)
        cancel_token.raise_if_cancelled()

        try:
            volume, _report = DicomSeriesReader().read(path)
        except DicomSeriesReaderError as exc:
            raise ImportGeometryError(
                f"cannot assemble DICOM series from {path}: {exc}"
            ) from exc

        progress(0.9)
        cancel_token.raise_if_cancelled()

        series_description = volume.metadata.series_description
        source_name = str(series_description) if series_description else path.name

        metadata = ImportMetadata(
            source_name=source_name,
            source_format="dicom",
            source_reference=str(path),
            imported_at=datetime.now(UTC),
            units=None,
            coordinate_system="RAS",
        )
        progress(1.0)
        return (
            PreparedImportObject(
                payload=volume,
                geometric_type=GeometricType.SCALAR_VOLUME,
                metadata=metadata,
            ),
        )
