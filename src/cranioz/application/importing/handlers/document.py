"""Document import handler for the Graphs category.

Implements a minimal handler for ``graphs.smile_template``. It is an
operational stub: it validates the source file exists and has an
accepted document format, then returns a ``PreparedImportObject`` with
a placeholder payload. Full document decoding and Scene integration is
deferred to a later slice.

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


class DocumentImportHandler:
    """Minimal handler for document subcategories (PDF).

    Accepts a single document file, validates its existence and suffix,
    and returns a placeholder payload. The placeholder is intentionally
    lightweight so the store + Scene commit can proceed without a real
    document reader.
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
            raise ImportSourceError("document import requires at least one source path")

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

        # Placeholder payload: a real document reader will replace this
        # in a later slice. The store + Scene commit proceeds with the
        # placeholder so the object is canonically recorded.
        return (
            PreparedImportObject(
                payload=_PlaceholderDocument(path=path, format=suffix),
                geometric_type=GeometricType.DOCUMENT,
                metadata=metadata,
                warnings=(
                    ImportWarning(
                        code="document_reader_placeholder",
                        message=(
                            "Full document decoding and Scene visualization "
                            f"for {suffix.upper()} is not yet implemented; "
                            "the object is recorded as a placeholder."
                        ),
                    ),
                ),
            ),
        )


class _PlaceholderDocument:
    """Lightweight placeholder payload for document imports."""

    def __init__(self, path: Path, format: str) -> None:
        self.path = path
        self.format = format

    def __repr__(self) -> str:
        return f"_PlaceholderDocument(path={self.path!r}, format={self.format!r})"
