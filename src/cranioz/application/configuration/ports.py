"""Persistence ports and document model for configuration.

The application layer owns the contracts; concrete stores live under
``cranioz.infrastructure.configuration``. Store adapters translate
I/O, JSON, and migration failures into the typed store error family.
"""

from __future__ import annotations

import copy
from collections.abc import Mapping
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Protocol, runtime_checkable

from cranioz.application.configuration.context import ConfigurationContext
from cranioz.application.configuration.errors import ConfigurationDocumentError
from cranioz.config.schema import ConfigurationScope


@dataclass(frozen=True)
class ConfigurationDocument:
    """One owner-scoped, versioned configuration document."""

    owner_id: str
    schema_version: int
    values: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.owner_id, str) or not self.owner_id.strip():
            raise ConfigurationDocumentError("document owner_id must be a non-empty string")
        if (
            not isinstance(self.schema_version, int)
            or isinstance(self.schema_version, bool)
            or self.schema_version < 1
        ):
            raise ConfigurationDocumentError(
                f"document schema_version must be a positive integer: {self.schema_version!r}",
                owner_id=self.owner_id,
            )
        if not isinstance(self.values, Mapping):
            raise ConfigurationDocumentError(
                "document values must be a mapping",
                owner_id=self.owner_id,
            )
        if any(not isinstance(key, str) or not key for key in self.values):
            raise ConfigurationDocumentError(
                "document value keys must be non-empty strings",
                owner_id=self.owner_id,
            )
        frozen_values = MappingProxyType(copy.deepcopy(dict(self.values)))
        object.__setattr__(self, "values", frozen_values)


@runtime_checkable
class ConfigurationStore(Protocol):
    """Persistence boundary for owner-scoped configuration documents."""

    def load(self, owner_id: str) -> ConfigurationDocument | None:
        """Return the persisted document, or ``None`` when absent."""
        ...

    def save(self, document: ConfigurationDocument) -> None:
        """Atomically persist ``document`` for its owner."""
        ...

    def delete(self, owner_id: str) -> None:
        """Remove any persisted document for ``owner_id``."""
        ...


@runtime_checkable
class ConfigurationStoreProvider(Protocol):
    """Resolve the persisted store for an explicit scope and context."""

    def store(
        self,
        scope: ConfigurationScope,
        context: ConfigurationContext,
    ) -> ConfigurationStore:
        """Return a store for ``scope`` in ``context``."""
        ...
