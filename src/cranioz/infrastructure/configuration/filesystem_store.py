"""Filesystem persistence adapter for owner-scoped configuration.

Each owner has one UTF-8 JSON document::

    {"owner_id": "cranioz.core", "schema_version": 1, "values": {"appearance.theme_mode": "dark"}}

Writes are atomic (temporary file then replace). Load failures put the
store into a safe read-only state for that owner so a malformed, newer,
or unmigratable document is never overwritten or silently discarded.
"""

from __future__ import annotations

import copy
import json
import logging
from pathlib import Path
from typing import Any

from cranioz.application.configuration.context import ConfigurationContext
from cranioz.application.configuration.errors import (
    ConfigurationDocumentError,
    ConfigurationFutureSchemaError,
    ConfigurationMigrationError,
    ConfigurationStorageError,
    ConfigurationStoreError,
    ConfigurationStoreUnavailable,
    InvalidConfigurationContext,
)
from cranioz.application.configuration.ports import ConfigurationDocument, ConfigurationStore
from cranioz.config.migration import (
    ConfigurationDocumentMigrationError,
    ConfigurationDocumentMigrator,
)
from cranioz.config.schema import ConfigurationScope
from cranioz.domain.project.project_id import ProjectId
from cranioz.infrastructure.project.project_path_resolver import (
    ProjectPathInaccessible,
    ProjectPathResolver,
)

_logger = logging.getLogger(__name__)

APPLICATION_DIR_NAME = "application"
MACHINE_DIR_NAME = "machine"
_DOCUMENT_KEYS = frozenset({"owner_id", "schema_version", "values"})


def _document_path(root: Path, owner_id: str) -> Path:
    if not isinstance(owner_id, str) or not owner_id.strip():
        raise ConfigurationDocumentError("configuration owner_id must be a non-empty string")
    if "/" in owner_id or "\\" in owner_id:
        raise ConfigurationDocumentError(
            f"configuration owner_id must not contain path separators: {owner_id!r}",
            owner_id=owner_id,
        )
    if ".." in owner_id:
        raise ConfigurationDocumentError(
            f"configuration owner_id must not contain '..': {owner_id!r}",
            owner_id=owner_id,
        )
    if ":" in owner_id:
        raise ConfigurationDocumentError(
            f"configuration owner_id must not contain ':': {owner_id!r}",
            owner_id=owner_id,
        )
    if any(ord(ch) < 0x20 for ch in owner_id):
        raise ConfigurationDocumentError(
            f"configuration owner_id must not contain control characters: {owner_id!r}",
            owner_id=owner_id,
        )
    if owner_id.startswith("."):
        raise ConfigurationDocumentError(
            f"configuration owner_id must not start with '.': {owner_id!r}",
            owner_id=owner_id,
        )
    return root / f"{owner_id}.json"


def _parse_document(data: Any, *, owner_id: str) -> tuple[int, dict[str, Any]]:
    if not isinstance(data, dict):
        raise ConfigurationDocumentError(
            "configuration document must be a JSON object",
            owner_id=owner_id,
        )
    extra_keys = set(data) - _DOCUMENT_KEYS
    if extra_keys:
        names = ", ".join(sorted(str(key) for key in extra_keys))
        raise ConfigurationDocumentError(
            f"configuration document has unknown root keys: {names}",
            owner_id=owner_id,
        )
    if data.get("owner_id") != owner_id:
        raise ConfigurationDocumentError(
            f"configuration document owner_id does not match {owner_id!r}",
            owner_id=owner_id,
        )
    raw_version = data.get("schema_version")
    if not isinstance(raw_version, int) or isinstance(raw_version, bool) or raw_version < 1:
        raise ConfigurationDocumentError(
            f"configuration document has invalid schema_version: {raw_version!r}",
            owner_id=owner_id,
        )
    values = data.get("values")
    if not isinstance(values, dict) or any(not isinstance(key, str) or not key for key in values):
        raise ConfigurationDocumentError(
            "configuration document values must be an object with non-empty string keys",
            owner_id=owner_id,
        )
    return raw_version, copy.deepcopy(values)


class FilesystemConfigurationStore:
    """Owner-document store rooted at a scope-specific directory."""

    def __init__(
        self,
        root: Path,
        *,
        migrator: ConfigurationDocumentMigrator | None = None,
    ) -> None:
        self._root = Path(root)
        self._migrator = migrator if migrator is not None else ConfigurationDocumentMigrator()
        self._unsafe_owners: set[str] = set()

    @property
    def root(self) -> Path:
        """Directory that contains owner documents."""
        return self._root

    @property
    def current_version(self) -> int:
        """Schema version supported by this store's migrator."""
        return self._migrator.current_version

    def load(self, owner_id: str) -> ConfigurationDocument | None:
        """Load and migrate ``owner_id``'s document.

        A missing document returns ``None``. Any malformed, future, or
        unmigratable document marks the owner unsafe and raises a typed
        store error without modifying the original file.
        """
        path = _document_path(self._root, owner_id)
        if not path.exists():
            self._unsafe_owners.discard(owner_id)
            return None
        try:
            return self._load_existing(path, owner_id)
        except ConfigurationStoreError:
            self._unsafe_owners.add(owner_id)
            raise

    def save(self, document: ConfigurationDocument) -> None:
        """Atomically write ``document`` for its owner."""
        if not isinstance(document, ConfigurationDocument):
            raise TypeError("document must be a ConfigurationDocument")
        owner_id = document.owner_id
        path = _document_path(self._root, owner_id)
        if owner_id in self._unsafe_owners:
            raise ConfigurationStoreError(
                f"refusing to overwrite configuration document for {owner_id!r} "
                "after a failed load",
                owner_id=owner_id,
            )
        current_version = self._migrator.current_version
        if document.schema_version > current_version:
            raise ConfigurationFutureSchemaError(
                f"cannot save schema {document.schema_version} for owner {owner_id!r}; "
                f"supported schema is {current_version}",
                owner_id=owner_id,
            )
        if document.schema_version != current_version:
            raise ConfigurationDocumentError(
                f"cannot save schema {document.schema_version} for owner {owner_id!r}; "
                f"expected current schema {current_version}",
                owner_id=owner_id,
            )

        payload = {
            "owner_id": owner_id,
            "schema_version": document.schema_version,
            "values": copy.deepcopy(dict(document.values)),
        }
        try:
            text = json.dumps(payload, indent=2, sort_keys=True) + "\n"
        except (TypeError, ValueError) as exc:
            raise ConfigurationDocumentError(
                f"cannot serialize configuration document for {owner_id!r}: {exc}",
                owner_id=owner_id,
            ) from exc

        tmp = path.with_name(path.name + ".tmp")
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            with tmp.open("w", encoding="utf-8", newline="\n") as handle:
                handle.write(text)
            tmp.replace(path)
        except OSError as exc:
            try:
                tmp.unlink(missing_ok=True)
            except OSError:
                _logger.warning("could not remove stale configuration temp file %s", tmp)
            raise ConfigurationStorageError(
                f"cannot write configuration document {path}: {exc}",
                owner_id=owner_id,
            ) from exc

    def delete(self, owner_id: str) -> None:
        """Remove ``owner_id``'s persisted document, if present."""
        path = _document_path(self._root, owner_id)
        if owner_id in self._unsafe_owners:
            raise ConfigurationStoreError(
                f"refusing to delete configuration document for {owner_id!r} after a failed load",
                owner_id=owner_id,
            )
        if not path.exists():
            return
        try:
            path.unlink()
        except OSError as exc:
            raise ConfigurationStorageError(
                f"cannot delete configuration document {path}: {exc}",
                owner_id=owner_id,
            ) from exc

    # ----- Internal ---------------------------------------------------

    def _load_existing(self, path: Path, owner_id: str) -> ConfigurationDocument:
        try:
            raw_bytes = path.read_bytes()
        except OSError as exc:
            raise ConfigurationStorageError(
                f"cannot read configuration document {path}: {exc}",
                owner_id=owner_id,
            ) from exc
        try:
            data = json.loads(raw_bytes.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ConfigurationDocumentError(
                f"invalid JSON in configuration document {path}: {exc}",
                owner_id=owner_id,
            ) from exc

        from_version, values = _parse_document(data, owner_id=owner_id)
        current_version = self._migrator.current_version
        if from_version > current_version:
            raise ConfigurationFutureSchemaError(
                f"configuration schema {from_version} for owner {owner_id!r} is newer "
                f"than supported ({current_version})",
                owner_id=owner_id,
            )
        if from_version < current_version:
            self._ensure_migration_backup(path, raw_bytes, from_version, owner_id=owner_id)
            try:
                migrated = self._migrator.migrate(data, owner_id=owner_id)
            except ConfigurationDocumentMigrationError as exc:
                raise ConfigurationMigrationError(str(exc), owner_id=owner_id) from exc
            try:
                migrated_version, migrated_values = _parse_document(
                    migrated,
                    owner_id=owner_id,
                )
            except ConfigurationDocumentError as exc:
                raise ConfigurationMigrationError(
                    f"migrated configuration document is invalid: {exc}",
                    owner_id=owner_id,
                ) from exc
            if migrated_version != current_version:
                raise ConfigurationMigrationError(
                    f"migration for owner {owner_id!r} produced schema "
                    f"{migrated_version}, expected {current_version}",
                    owner_id=owner_id,
                )
            values = migrated_values

        return ConfigurationDocument(
            owner_id=owner_id,
            schema_version=current_version,
            values=values,
        )

    @staticmethod
    def _ensure_migration_backup(
        path: Path,
        raw_bytes: bytes,
        from_version: int,
        *,
        owner_id: str,
    ) -> None:
        backup_path = path.with_name(f"{path.name}.v{from_version}.bak")
        if backup_path.exists():
            return
        try:
            with backup_path.open("xb") as handle:
                handle.write(raw_bytes)
        except FileExistsError:
            return
        except OSError as exc:
            raise ConfigurationStorageError(
                f"cannot create configuration migration backup {backup_path}: {exc}",
                owner_id=owner_id,
            ) from exc


class FilesystemConfigurationStoreProvider:
    """Resolve and cache filesystem stores for supported scopes."""

    def __init__(
        self,
        *,
        settings_root: Path,
        projects_root: Path | None = None,
        migrator: ConfigurationDocumentMigrator | None = None,
    ) -> None:
        self._settings_root = Path(settings_root)
        self._projects_root = Path(projects_root) if projects_root is not None else None
        self._migrator = migrator if migrator is not None else ConfigurationDocumentMigrator()
        self._stores: dict[tuple[ConfigurationScope, str | None], FilesystemConfigurationStore] = {}

    def store(
        self,
        scope: ConfigurationScope,
        context: ConfigurationContext,
    ) -> ConfigurationStore:
        """Return a cached store for ``scope`` in ``context``."""
        if not isinstance(scope, ConfigurationScope):
            raise InvalidConfigurationContext("scope must be a ConfigurationScope")
        if not isinstance(context, ConfigurationContext):
            raise InvalidConfigurationContext("context must be a ConfigurationContext")

        if scope is ConfigurationScope.APPLICATION:
            return self._cached(
                scope,
                None,
                self._settings_root / APPLICATION_DIR_NAME,
            )
        if scope is ConfigurationScope.MACHINE:
            return self._cached(
                scope,
                None,
                self._settings_root / MACHINE_DIR_NAME,
            )
        if scope is ConfigurationScope.PROJECT:
            if self._projects_root is None:
                raise ConfigurationStoreUnavailable(
                    "projects_root is required for PROJECT configuration storage",
                    scope=scope,
                )
            if context.project_id is None:
                raise InvalidConfigurationContext(
                    "project_id is required for PROJECT configuration storage"
                )
            cached = self._stores.get((scope, context.project_id))
            if cached is not None:
                return cached
            try:
                resolver = ProjectPathResolver(
                    self._projects_root,
                    ProjectId(context.project_id),
                )
            except ProjectPathInaccessible as exc:
                raise InvalidConfigurationContext(
                    f"invalid project_id for PROJECT configuration storage: {exc}"
                ) from exc
            return self._cached(scope, context.project_id, resolver.configuration_dir)
        if scope is ConfigurationScope.STUDY:
            raise ConfigurationStoreUnavailable(
                "STUDY configuration storage is not available yet",
                scope=scope,
            )
        raise ConfigurationStoreUnavailable(
            f"unsupported configuration scope: {scope.value!r}",
            scope=scope,
        )

    def _cached(
        self,
        scope: ConfigurationScope,
        key: str | None,
        root: Path,
    ) -> FilesystemConfigurationStore:
        cache_key = (scope, key)
        store = self._stores.get(cache_key)
        if store is None:
            store = FilesystemConfigurationStore(root, migrator=self._migrator)
            self._stores[cache_key] = store
        return store
