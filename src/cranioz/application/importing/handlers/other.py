"""Other volume import handler placeholder.

Implements a minimal handler for ``volume.other`` (VTK, NRRD, NIfTI).
It validates the source file exists and has an accepted format, then
returns a ``PreparedImportObject`` with a placeholder payload. Full
decoding and Scene integration is deferred to a later slice.

The handler does not classify, does not generate object IDs, and does
not commit: the service owns those (import_objects.md §22, §23).
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

from cranioz.application.importing.contracts import (
    GeometricType,
    ImportMetadata,
    ImportRequest,
    ImportWarning,
)
from cranioz.application.importing.errors import (
    ImportSourceError,
    UnsupportedImportFormat,
)
from cranioz.application.importing.handler import PreparedImportObject
from cranioz.application.tasks.base import CancelToken


class OtherVolumeImportHandler:
    """Minimal handler for ``volume.other`` (VTK / NRRD / NIfTI)."""

    def __init__(self) -> None:
        self._accepted_formats = ("vtk", "nrrd", "nii", "nii.gz")

    def process(
        self,
        request: ImportRequest,
        progress: Callable[[float], None],
        cancel_token: CancelToken,
    ) -> tuple[PreparedImportObject, ...]:
        paths = request.source.paths
        if not paths:
            raise ImportSourceError("volume import requires at least one source path")

        path = Path(paths[0])
        if not path.is_file():
            raise ImportSourceError(f"source not found: {path}")

        # Normalize compound extensions such as .nii.gz.
        name_lower = path.name.lower()
        matched = None
        for fmt in self._accepted_formats:
            if name_lower.endswith("." + fmt.lower()):
                matched = fmt
                break
        if matched is None:
            raise UnsupportedImportFormat(
                f"format {path.suffix!r} not accepted (accepted: {self._accepted_formats!r})"
            )

        progress(0.3)
        cancel_token.raise_if_cancelled()

        metadata = ImportMetadata(
            source_name=path.name,
            source_format=matched,
            source_reference=str(path),
            imported_at=datetime.now(UTC),
        )
        progress(1.0)

        return (
            PreparedImportObject(
                payload=_PlaceholderOtherVolume(path=path, format=matched),
                geometric_type=GeometricType.SCALAR_VOLUME,
                metadata=metadata,
                warnings=(
                    ImportWarning(
                        code="volume_reader_placeholder",
                        message=(
                            f"Full {matched.upper()} decoding and Scene "
                            "visualization is not yet implemented; the "
                            "object is recorded as a placeholder."
                        ),
                    ),
                ),
            ),
        )


class _PlaceholderOtherVolume:
    """Lightweight placeholder payload for other volume imports."""

    def __init__(self, path: Path, format: str) -> None:
        self.path = path
        self.format = format

    def __repr__(self) -> str:
        return f"_PlaceholderOtherVolume(path={self.path!r}, format={self.format!r})"
