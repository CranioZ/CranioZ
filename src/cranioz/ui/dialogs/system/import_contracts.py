"""Re-exports of import contracts and models for the UI layer.

The UI must depend on application-layer contracts, never on
infrastructure or domain implementations directly.
"""

from cranioz.application.importing.contracts import (
    CategoryId,
    GeometricType,
    HandlerId,
    ImportContext,
    ImportMetadata,
    ImportOptions,
    ImportOrigin,
    ImportRequest,
    ImportResult,
    ImportSource,
    ImportWarning,
    ObjectClassification,
    ProjectId,
    SourceStructure,
    SubcategoryId,
)
from cranioz.application.importing.definitions.model import (
    ImportCategoryDefinition,
    ImportSubcategoryDefinition,
)
from cranioz.application.importing.registry import ImportRegistry

__all__ = [
    "CategoryId",
    "GeometricType",
    "HandlerId",
    "ImportCategoryDefinition",
    "ImportContext",
    "ImportMetadata",
    "ImportOptions",
    "ImportOrigin",
    "ImportRegistry",
    "ImportRequest",
    "ImportResult",
    "ImportSource",
    "ImportSubcategoryDefinition",
    "ImportWarning",
    "ObjectClassification",
    "ProjectId",
    "SourceStructure",
    "SubcategoryId",
]
