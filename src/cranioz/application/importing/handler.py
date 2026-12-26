"""ImportHandler Protocol and PreparedImportObject.

A handler performs category/format-specific processing. It returns a
PreparedImportObject without classification: the service assigns the
classification from request.context. Handlers never generate object
IDs; the service does.

See import_objects.md §22, §23.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Protocol, runtime_checkable

from cranioz.application.importing.contracts import (
    GeometricType,
    ImportMetadata,
    ImportRequest,
    ImportWarning,
)
from cranioz.application.tasks.base import CancelToken


@dataclass(frozen=True, kw_only=True)
class PreparedImportObject:
    """Result of a handler's processing, before classification.

    ``tags`` are handler-produced organizational tags. They are merged
    with the definition's ``default_tags`` by the import service and
    committed to ``StoredObject.tags`` independently of
    ``ObjectClassification``.
    """

    payload: Any
    geometric_type: GeometricType
    metadata: ImportMetadata
    warnings: tuple[ImportWarning, ...] = ()
    tags: tuple[str, ...] = ()


@runtime_checkable
class ImportHandler(Protocol):
    """Category/format-specific import processor.

    Returns one or more prepared objects, one per source path in the
    request.
    """

    def process(
        self,
        request: ImportRequest,
        progress: Callable[[float], None],
        cancel_token: CancelToken,
    ) -> tuple[PreparedImportObject, ...]: ...
