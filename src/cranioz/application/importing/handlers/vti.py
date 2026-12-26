"""VTI volume import handler placeholder.

Implements a minimal handler for ``volume.vti``. It validates the
source file exists and has an accepted VTI format, then returns a
``PreparedImportObject`` with a placeholder payload. Full VTI decoding
and Scene integration is deferred to a later slice.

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


class VtiImportHandler:
    """Minimal handler for ``volume.vti`` (VTK Image Data)."""

    def __init__(self) -> None:
        self._accepted_formats = ("vti",)

    def process(
        self,
        request: ImportRequest,
        progress: Callable[[float], None],
        cancel_token: CancelToken,
    ) -> tuple[PreparedImportObject, ...]:
        paths = request.source.paths
        if not paths:
            raise ImportSourceError("vti import requires at least one source path")

        path = Path(paths[0])
        if not path.is_file():
            raise ImportSourceError(f"source not found: {path}")

        suffix = path.suffix.lower().lstrip(".")
        if suffix not in self._accepted_formats:
            raise UnsupportedImportFormat(
                f"format {path.suffix!r} not accepted (accepted: {self._accepted_formats!r})"
            )

        progress(0.3)
        cancel_token.raise_if_cancelled()

        metadata = ImportMetadata(
            source_name=path.name,
            source_format=suffix,
            source_reference=str(path),
            imported_at=datetime.now(UTC),
        )
        progress(1.0)

        return (
            PreparedImportObject(
                payload=_PlaceholderVtiVolume(path=path),
                geometric_type=GeometricType.SCALAR_VOLUME,
                metadata=metadata,
                warnings=(
                    ImportWarning(
                        code="vti_reader_placeholder",
                        message=(
                            "Full VTI decoding and Scene visualization is "
                            "not yet implemented; the object is recorded "
                            "as a placeholder."
                        ),
                    ),
                ),
            ),
        )


class _PlaceholderVtiVolume:
    """Lightweight placeholder payload for VTI volume imports."""

    def __init__(self, path: Path) -> None:
        self.path = path

    def __repr__(self) -> str:
        return f"_PlaceholderVtiVolume(path={self.path!r})"
