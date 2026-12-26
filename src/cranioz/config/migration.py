"""Configuration schema migration.

Handles two independent persisted artifacts:

- Packaged system configuration (``ConfigMigrator``), currently at
  schema version 1 with no migrations.
- Owner-scoped configuration documents (``ConfigurationDocumentMigrator``),
  registered per ``(owner_id, from_version, to_version)``.

Rules for configuration documents:

- Migrations are pure, deterministic functions over deep copies.
- Sequential migrations are applied in deterministic order.
- Future schema versions and missing paths are rejected.
- Failure never mutates or discards the caller's original document.
"""

from __future__ import annotations

import copy
from collections import deque
from collections.abc import Callable, Mapping
from typing import Any, TypeGuard

CURRENT_SCHEMA_VERSION = 1
CURRENT_CONFIGURATION_SCHEMA_VERSION = 1


class ConfigMigrationError(Exception):
    """Error during configuration migration."""


class ConfigurationDocumentMigrationError(Exception):
    """Raised when a configuration document cannot be migrated."""


ConfigurationMigration = Callable[[dict[str, Any]], dict[str, Any]]


class ConfigMigrator:
    def migrate(self, data: dict[str, Any], from_version: int) -> dict[str, Any]:
        if from_version == CURRENT_SCHEMA_VERSION:
            return data

        if from_version > CURRENT_SCHEMA_VERSION:
            raise ConfigMigrationError(
                f"schema {from_version} is newer than supported ({CURRENT_SCHEMA_VERSION})"
            )

        # Extension point for future migrations.
        raise ConfigMigrationError(
            f"no migration defined from schema {from_version} to {CURRENT_SCHEMA_VERSION}"
        )


def _is_positive_version(value: Any) -> TypeGuard[int]:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 1


class ConfigurationDocumentMigrator:
    """Migrates owner-scoped configuration documents to a current schema.

    Migrations are registered per ``(owner_id, from_version, to_version)``
    and must transform the complete document dictionary, preserving the
    ``owner_id`` and setting ``schema_version`` to the target version.
    """

    def __init__(self, *, current_version: int = CURRENT_CONFIGURATION_SCHEMA_VERSION) -> None:
        if not _is_positive_version(current_version):
            raise ValueError("current_version must be a positive integer")
        self._current_version = current_version
        self._migrations: dict[tuple[str, int, int], ConfigurationMigration] = {}

    @property
    def current_version(self) -> int:
        """Schema version supported by this migrator."""
        return self._current_version

    def register(
        self,
        owner_id: str,
        from_version: int,
        to_version: int,
        migration: ConfigurationMigration,
    ) -> None:
        """Register one deterministic migration step for ``owner_id``."""
        if not isinstance(owner_id, str) or not owner_id.strip():
            raise ValueError("owner_id must be a non-empty string")
        if not _is_positive_version(from_version) or not _is_positive_version(to_version):
            raise ValueError("migration versions must be positive integers")
        if to_version <= from_version:
            raise ValueError("migration target version must be greater than source version")
        if to_version > self._current_version:
            raise ValueError("migration target version exceeds the current schema version")
        if not callable(migration):
            raise TypeError("migration must be callable")
        key = (owner_id, from_version, to_version)
        if key in self._migrations:
            raise ValueError(
                f"migration from {from_version} to {to_version} is already registered "
                f"for owner {owner_id!r}"
            )
        self._migrations[key] = migration

    def migrate(self, document: Mapping[str, Any], *, owner_id: str) -> dict[str, Any]:
        """Return a migrated copy of ``document`` for ``owner_id``.

        Raises:
            ConfigurationDocumentMigrationError: invalid schema version,
                future schema, missing migration path, or a migration
                that raises or returns an invalid document.
        """
        if not isinstance(owner_id, str) or not owner_id.strip():
            raise ConfigurationDocumentMigrationError("owner_id must be a non-empty string")
        if not isinstance(document, Mapping):
            raise ConfigurationDocumentMigrationError("configuration document must be a mapping")

        raw_version = document.get("schema_version")
        if not _is_positive_version(raw_version):
            raise ConfigurationDocumentMigrationError(
                f"invalid configuration schema_version: {raw_version!r}"
            )
        from_version = int(raw_version)

        if from_version > self._current_version:
            raise ConfigurationDocumentMigrationError(
                f"configuration schema {from_version} for owner {owner_id!r} is newer than "
                f"supported ({self._current_version})"
            )

        result = copy.deepcopy(dict(document))
        if from_version == self._current_version:
            return result

        path = self._find_path(owner_id, from_version, self._current_version)
        if path is None:
            raise ConfigurationDocumentMigrationError(
                f"no migration defined from schema {from_version} to {self._current_version} "
                f"for owner {owner_id!r}"
            )

        for step_from, step_to in path:
            migration = self._migrations[(owner_id, step_from, step_to)]
            try:
                migrated = migration(copy.deepcopy(result))
            except Exception as exc:
                raise ConfigurationDocumentMigrationError(
                    f"migration from schema {step_from} to {step_to} failed for owner "
                    f"{owner_id!r}: {exc}"
                ) from exc
            if not isinstance(migrated, dict):
                raise ConfigurationDocumentMigrationError(
                    f"migration from schema {step_from} to {step_to} for owner {owner_id!r} "
                    "must return a dictionary"
                )
            if migrated.get("owner_id") != owner_id:
                raise ConfigurationDocumentMigrationError(
                    f"migration from schema {step_from} to {step_to} for owner {owner_id!r} "
                    "must preserve owner_id"
                )
            if migrated.get("schema_version") != step_to:
                raise ConfigurationDocumentMigrationError(
                    f"migration from schema {step_from} to {step_to} for owner {owner_id!r} "
                    f"must set schema_version to {step_to}"
                )
            result = copy.deepcopy(migrated)

        return result

    def _find_path(self, owner_id: str, start: int, target: int) -> list[tuple[int, int]] | None:
        adjacency: dict[int, list[int]] = {}
        for m_owner, from_version, to_version in sorted(self._migrations):
            if m_owner != owner_id:
                continue
            if from_version < start or to_version > target:
                continue
            adjacency.setdefault(from_version, []).append(to_version)

        queue: deque[tuple[int, list[tuple[int, int]]]] = deque([(start, [])])
        visited = {start}
        while queue:
            version, path = queue.popleft()
            if version == target:
                return path
            for next_version in sorted(adjacency.get(version, [])):
                if next_version in visited:
                    continue
                visited.add(next_version)
                queue.append((next_version, [*path, (version, next_version)]))
        return None
