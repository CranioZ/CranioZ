"""In-memory configuration store for tests and composition."""

from __future__ import annotations

import copy

from cranioz.application.configuration.context import ConfigurationContext
from cranioz.application.configuration.errors import (
    ConfigurationStoreUnavailable,
    InvalidConfigurationContext,
)
from cranioz.application.configuration.ports import (
    ConfigurationDocument,
    ConfigurationStore,
)
from cranioz.config.schema import ConfigurationScope


class InMemoryConfigurationStore:
    """Dictionary-backed ``ConfigurationStore`` with defensive copies."""

    def __init__(self) -> None:
        self._documents: dict[str, ConfigurationDocument] = {}

    def load(self, owner_id: str) -> ConfigurationDocument | None:
        """Return a copy of the stored document, if present."""
        document = self._documents.get(owner_id)
        if document is None:
            return None
        return ConfigurationDocument(
            owner_id=document.owner_id,
            schema_version=document.schema_version,
            values=copy.deepcopy(dict(document.values)),
        )

    def save(self, document: ConfigurationDocument) -> None:
        """Persist a copy of ``document`` keyed by owner id."""
        if not isinstance(document, ConfigurationDocument):
            raise TypeError("document must be a ConfigurationDocument")
        self._documents[document.owner_id] = ConfigurationDocument(
            owner_id=document.owner_id,
            schema_version=document.schema_version,
            values=copy.deepcopy(dict(document.values)),
        )

    def delete(self, owner_id: str) -> None:
        """Remove any stored document for ``owner_id``."""
        self._documents.pop(owner_id, None)


class InMemoryConfigurationStoreProvider:
    """Scope-keyed in-memory ``ConfigurationStoreProvider`` for tests and composition."""

    def __init__(self) -> None:
        self._stores: dict[
            tuple[ConfigurationScope, str | None],
            InMemoryConfigurationStore,
        ] = {}

    def store(
        self,
        scope: ConfigurationScope,
        context: ConfigurationContext,
    ) -> ConfigurationStore:
        """Return the cached in-memory store for ``scope`` in ``context``."""
        if not isinstance(scope, ConfigurationScope):
            raise InvalidConfigurationContext("scope must be a ConfigurationScope")
        if not isinstance(context, ConfigurationContext):
            raise InvalidConfigurationContext("context must be a ConfigurationContext")

        if scope is ConfigurationScope.APPLICATION or scope is ConfigurationScope.MACHINE:
            key: tuple[ConfigurationScope, str | None] = (scope, None)
        elif scope is ConfigurationScope.PROJECT:
            if context.project_id is None:
                raise InvalidConfigurationContext(
                    "project_id is required for PROJECT configuration storage"
                )
            key = (scope, context.project_id)
        elif scope is ConfigurationScope.STUDY:
            if context.project_id is None or context.study_id is None:
                raise InvalidConfigurationContext(
                    "project_id and study_id are required for STUDY configuration storage"
                )
            key = (scope, f"{context.project_id}/{context.study_id}")
        else:
            raise ConfigurationStoreUnavailable(
                f"unsupported configuration scope: {scope.value!r}",
                scope=scope,
            )

        store = self._stores.get(key)
        if store is None:
            store = InMemoryConfigurationStore()
            self._stores[key] = store
        return store
