"""Error taxonomy for the unified import pipeline.

Rooted at ImportOperationError, deliberately distinct from Python's
built-in ImportError. No name collides with a builtin.
"""

from __future__ import annotations


class ImportOperationError(Exception):
    """Base of all import-operation failures."""


class ImportDefinitionError(ImportOperationError):
    """The import definitions are missing, invalid, or inconsistent."""


class ImportHandlerUnavailable(ImportOperationError):
    """No handler is registered for the selected subcategory."""


class ImportSourceNotFound(ImportOperationError):
    """The selected source does not exist or cannot be read."""


class ImportSourceError(ImportOperationError):
    """The source exists but cannot be decoded."""


class UnsupportedImportFormat(ImportOperationError):
    """The source format is not accepted by the selected definition."""


class ImportGeometryError(ImportOperationError):
    """The decoded geometry is invalid."""


class ImportCompatibilityError(ImportOperationError):
    """The produced geometric type does not match the definition."""


class ImportClassificationError(ImportOperationError):
    """The classification could not be assigned."""


class ImportIntegrationError(ImportOperationError):
    """The commit into the Scene/store failed."""


class ImportCancelled(ImportOperationError):
    """The operation was cancelled before commit."""


class ImportStorageError(ImportOperationError):
    """The storage layer rejected the commit."""
