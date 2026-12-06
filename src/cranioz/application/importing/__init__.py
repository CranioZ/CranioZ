"""Unified import application layer.

Public re-exports for the import contracts, error taxonomy, handler
protocol, definitions, and registry. Internal modules are not part of
the public surface.
"""

from __future__ import annotations

from cranioz.application.importing.contracts import (
    CategoryId,
    GeometricType,
    HandlerId,
    ImportContext,
    ImportMetadata,
    ImportOperationResult,
    ImportOptions,
    ImportOrigin,
    ImportRequest,
    ImportResult,
    ImportSource,
    ImportWarning,
    ObjectClassification,
    ObjectId,
    ProjectId,
    SourceStructure,
    SubcategoryId,
)
from cranioz.application.importing.errors import (
    ImportCancelled,
    ImportClassificationError,
    ImportCompatibilityError,
    ImportDefinitionError,
    ImportGeometryError,
    ImportHandlerUnavailable,
    ImportIntegrationError,
    ImportOperationError,
    ImportSourceError,
    ImportSourceNotFound,
    ImportStorageError,
    UnsupportedImportFormat,
)
from cranioz.application.importing.handler import (
    ImportHandler,
    PreparedImportObject,
)
from cranioz.application.importing.registry import ImportRegistry

__all__ = [
    "CategoryId",
    "GeometricType",
    "HandlerId",
    "ImportCancelled",
    "ImportClassificationError",
    "ImportCompatibilityError",
    "ImportContext",
    "ImportDefinitionError",
    "ImportGeometryError",
    "ImportHandler",
    "ImportHandlerUnavailable",
    "ImportIntegrationError",
    "ImportMetadata",
    "ImportOperationError",
    "ImportOperationResult",
    "ImportOptions",
    "ImportOrigin",
    "ImportRegistry",
    "ImportRequest",
    "ImportResult",
    "ImportSource",
    "ImportSourceError",
    "ImportSourceNotFound",
    "ImportStorageError",
    "ImportWarning",
    "ObjectClassification",
    "ObjectId",
    "PreparedImportObject",
    "ProjectId",
    "SourceStructure",
    "SubcategoryId",
    "UnsupportedImportFormat",
]
