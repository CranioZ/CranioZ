"""2D image import handler for Radiographs and Photographs categories.

Implements minimal handlers for ``radiographs.panoramic`` and
``photographs.face``. These are operational stubs: they validate the
source file exists and has an accepted image format, then return a
``PreparedImportObject`` with a placeholder payload. Full image decoding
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


class Image2DImportHandler:
    """Minimal handler for 2D image subcategories (PNG/JPG).

    Accepts a single image file, validates its existence and suffix,
    and returns a placeholder payload. The placeholder is intentionally
    lightweight so the store + Scene commit can proceed without a real
    image reader.
    """

    def __init__(self, accepted_formats: tuple[str, ...]) -> None:
        self._accepted_formats = tuple(f.lower() for f in accepted_formats)

    def process(
        self,
        request: ImportRequest,
        progress: Callable[[float], None],
        cancel_token: CancelToken,
    ) -> tuple[PreparedImportObject, ...]:
        paths = request.source.paths
        if not paths:
            raise ImportSourceError("image import requires at least one source path")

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

        # Placeholder payload: a real image reader will replace this in
        # a later slice. The store + Scene commit proceeds with the
        # placeholder so the object is canonically recorded.
        return (
            PreparedImportObject(
                payload=_PlaceholderImage2D(path=path, format=suffix),
                geometric_type=GeometricType.IMAGE_2D,
                metadata=metadata,
                warnings=(
                    ImportWarning(
                        code="image_reader_placeholder",
                        message=(
                            "Full image decoding and Scene visualization for "
                            f"{suffix.upper()} is not yet implemented; the "
                            "object is recorded as a placeholder."
                        ),
                    ),
                ),
            ),
        )


class _PlaceholderImage2D:
    """Lightweight placeholder payload for 2D image imports."""

    def __init__(self, path: Path, format: str) -> None:
        self.path = path
        self.format = format

    def __repr__(self) -> str:
        return f"_PlaceholderImage2D(path={self.path!r}, format={self.format!r})"
