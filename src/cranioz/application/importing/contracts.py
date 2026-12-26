"""Application contracts for the unified import pipeline.

These are the immutable values exchanged between the Import Window,
the Import Application Service, the handlers, and the Scene commit.
They are import-agnostic: no handler, no UI, no infrastructure.

`ObjectClassification` is re-exported from the domain: classification
is a domain concept, not an application one.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from pathlib import Path
from typing import TYPE_CHECKING, NewType, Protocol

from cranioz.domain.scene.object_classification import ObjectClassification

if TYPE_CHECKING:
    from cranioz.application.importing.errors import ImportOperationError
    from cranioz.application.tasks.base import TaskHandle

CategoryId = NewType("CategoryId", str)
SubcategoryId = NewType("SubcategoryId", str)
HandlerId = NewType("HandlerId", str)
ObjectId = NewType("ObjectId", str)
ProjectId = NewType("ProjectId", str)


class GeometricType(StrEnum):
    """Geometric type of an importable object."""

    SCALAR_VOLUME = "scalar_volume"
    MESH = "mesh"
    MESH_COLLECTION = "mesh_collection"
    IMAGE_2D = "image_2d"
    DOCUMENT = "document"


class ImportOrigin(StrEnum):
    """Where the import source comes from."""

    FROM_FILE = "from_file"
    FROM_PROJECT = "from_project"
    FROM_LIBRARY = "from_library"
    ONLINE = "online"
    GENERATED = "generated"


class SourceStructure(StrEnum):
    """Structure of the source selected by the user."""

    FILE = "file"
    FILES = "files"
    DIRECTORY = "directory"
    COMPOUND = "compound"


@dataclass(frozen=True, kw_only=True)
class ImportContext:
    """Identity of the import: project, category, subcategory."""

    project_id: ProjectId
    category: CategoryId
    subcategory: SubcategoryId


@dataclass(frozen=True, kw_only=True)
class ImportSource:
    """The source selected by the user."""

    origin: ImportOrigin
    structure: SourceStructure
    paths: tuple[Path, ...] = ()


@dataclass(frozen=True, kw_only=True)
class ImportOptions:
    """Format-specific options. Empty for the first slice."""


@dataclass(frozen=True, kw_only=True)
class ImportWarning:
    """A non-fatal warning produced during import."""

    code: str
    message: str


@dataclass(frozen=True, kw_only=True)
class ImportMetadata:
    """Provenance of an imported object.

    Active-session only until Phase 8 persistence.
    """

    source_name: str
    source_format: str
    source_reference: str
    imported_at: datetime
    source_hash: str | None = None
    units: str | None = None
    coordinate_system: str | None = None
    processing_notes: tuple[str, ...] = ()


@dataclass(frozen=True, kw_only=True)
class ImportRequest:
    """An explicit request to import one object."""

    context: ImportContext
    source: ImportSource
    options: ImportOptions


@dataclass(frozen=True, kw_only=True)
class ImportedObject:
    """An object successfully incorporated into the target Scene."""

    object_id: ObjectId
    geometric_type: GeometricType
    classification: ObjectClassification
    metadata: ImportMetadata
    resource_references: tuple[object, ...] = ()


@dataclass(frozen=True, kw_only=True)
class ImportResult:
    """Successful outcome of an import operation."""

    imported_objects: tuple[ImportedObject, ...]
    warnings: tuple[ImportWarning, ...] = ()


class ImportServicePort(Protocol):
    """Application-level port for submitting a unified import.

    The Unified Import Window and the Editors depend on this port,
    not on the concrete ``ImportApplicationService``
    (import_objects.md §17.1). ``ImportApplicationService`` satisfies
    it structurally.
    """

    def submit(
        self,
        request: ImportRequest,
        *,
        on_progress: Callable[[float], None] | None = None,
        on_result: Callable[[ImportResult], None] | None = None,
        on_error: Callable[[ImportOperationError], None] | None = None,
        on_cancel: Callable[[], None] | None = None,
    ) -> TaskHandle: ...


ImportOperationResult = ImportResult

__all__ = [
    "CategoryId",
    "GeometricType",
    "HandlerId",
    "ImportContext",
    "ImportMetadata",
    "ImportOperationResult",
    "ImportOptions",
    "ImportOrigin",
    "ImportRequest",
    "ImportResult",
    "ImportServicePort",
    "ImportSource",
    "ImportWarning",
    "ImportedObject",
    "ObjectClassification",
    "ObjectId",
    "ProjectId",
    "SourceStructure",
    "SubcategoryId",
]
