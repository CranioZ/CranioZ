"""Mesh import handler for the Scans category.

Implements the shared ``scans.mesh`` handler used by ``scans.arches``
and, later, ``scans.face_scan`` (import_objects.md Appendix A.2).

The handler:

- reads one or more STL sources through ``read_stl``;
- returns one ``PreparedImportObject`` per source path, each carrying a
  ``Mesh`` payload and provenance metadata;
- does not classify, does not generate object IDs, and does not
  commit (the service owns those).

STL carries neither units nor a coordinate frame. This handler
declares both explicitly, as required by ``stl.py``. The provisional
policy is ``unit_scale=1.0`` and ``CoordinateFrame.identity()``
(RAS). A per-request option to override them belongs to a later
slice; ``ImportOptions`` is intentionally empty in this slice.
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
    ImportGeometryError,
    ImportSourceError,
)
from cranioz.application.importing.handler import PreparedImportObject
from cranioz.application.tasks.base import CancelToken
from cranioz.domain.geometry.coordinate_frame import CoordinateFrame
from cranioz.infrastructure.geometry.io.stl import StlReadError, read_stl


class MeshImportHandler:
    """Shared handler for ``scans.arches`` and ``scans.face_scan``."""

    def process(
        self,
        request: ImportRequest,
        progress: Callable[[float], None],
        cancel_token: CancelToken,
    ) -> tuple[PreparedImportObject, ...]:
        paths = request.source.paths
        if not paths:
            raise ImportSourceError("mesh import requires at least one source path")

        total = len(paths)
        prepared: list[PreparedImportObject] = []

        for index, raw_path in enumerate(paths):
            cancel_token.raise_if_cancelled()
            progress(index / total if total else 0.0)

            path = Path(raw_path)
            if not path.is_file():
                raise ImportSourceError(f"source not found: {path}")

            try:
                mesh = read_stl(
                    path,
                    unit_scale=1.0,
                    coordinate_frame=CoordinateFrame.identity(),
                )
            except StlReadError as exc:
                raise ImportGeometryError(
                    f"cannot decode STL {path}: {exc}"
                ) from exc

            warnings: list[ImportWarning] = []

            metadata = ImportMetadata(
                source_name=path.name,
                source_format="stl",
                source_reference=str(path),
                imported_at=datetime.now(UTC),
                units="mm",
                coordinate_system=mesh.coordinate_frame.name,
            )
            prepared.append(
                PreparedImportObject(
                    payload=mesh,
                    geometric_type=GeometricType.MESH,
                    metadata=metadata,
                    warnings=tuple(warnings),
                )
            )

        progress(1.0)
        return tuple(prepared)