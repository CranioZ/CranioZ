"""One-time migration from the legacy ``settings.json`` document.

The legacy file groups known keys under their first dotted segment::

    {
        "schema_version": 1,
        "appearance": {"theme_mode": "dark"},
        "professional": {"ui.last_section": "budgets"},
    }

Migration copies registered settings into the owner-scoped configuration
documents of the new subsystem and then renames the legacy file to a
unique ``.migrated`` backup. Policy:

- Destination wins: a setting already present in the destination
  document is never overwritten.
- Invalid legacy values are logged and skipped; the remaining values
  are still migrated.
- Malformed JSON, unsupported schemas, migration failures, corrupted
  destination documents, and storage failures leave the legacy file in
  place so a later startup can retry safely. The operation is
  idempotent because values already written to the destination win.
- Failures never propagate out of the migration and logs never include
  persisted values.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Mapping
from pathlib import Path
from typing import Any, cast

from cranioz.application.configuration import (
    ConfigurationContext,
    ConfigurationError,
    ConfigurationManager,
    ConfigurationValidationError,
)
from cranioz.config.schema import ConfigurationScope, SettingDefinition
from cranioz.infrastructure.settings.errors import SettingsMigrationError
from cranioz.infrastructure.settings.migrator import SettingsMigrator

_logger = logging.getLogger(__name__)

_MIGRATION_SCOPES = frozenset({ConfigurationScope.MACHINE, ConfigurationScope.APPLICATION})


class LegacySettingsMigrationError(Exception):
    """Internal marker for an invalid or unmigratable legacy document."""


def migrate_legacy_settings(
    *,
    legacy_path: Path,
    manager: ConfigurationManager,
    context: ConfigurationContext,
    migrator: SettingsMigrator | None = None,
) -> bool:
    """Migrate the legacy settings file into the configuration subsystem.

    Args:
        legacy_path: Path to the legacy ``settings.json`` document.
        manager: Configuration manager that owns the destination documents.
        context: Explicit application configuration context.
        migrator: Optional legacy schema migrator; defaults to a fresh
            ``SettingsMigrator``.

    Returns:
        ``True`` when the legacy file was migrated and renamed to a
        backup; ``False`` when there was nothing to do or the migration
        was aborted without touching the legacy file.
    """
    path = Path(legacy_path)
    if not path.exists():
        _logger.debug("legacy settings file %s does not exist; nothing to migrate", path)
        return False

    document = _prepare_migration(path, migrator if migrator is not None else SettingsMigrator())
    if document is None:
        return False

    if manager.pending_changes(context):
        _logger.warning(
            "cannot migrate legacy settings %s while the configuration context "
            "has pending changes; leaving it untouched",
            path,
        )
        return False

    if not _apply_legacy_document(document, manager, context, path):
        _discard_pending_migration(manager, context)
        return False

    if not _commit_migration(manager, context, path):
        _discard_pending_migration(manager, context)
        return False

    return _rename_legacy_backup(path)


def _prepare_migration(
    path: Path,
    migrator: SettingsMigrator,
) -> dict[str, Any] | None:
    try:
        return _load_legacy_document(path, migrator)
    except LegacySettingsMigrationError as exc:
        _logger.warning("%s; leaving %s untouched", exc, path)
        return None


def _apply_legacy_document(
    document: Mapping[str, Any],
    manager: ConfigurationManager,
    context: ConfigurationContext,
    path: Path,
) -> bool:
    for definition in manager.list_definitions():
        scope = _legacy_scope(definition)
        if scope is None:
            continue
        found, value = _legacy_setting_value(document, definition.id)
        if not found:
            continue
        if not _apply_legacy_setting(
            definition,
            scope=scope,
            value=value,
            manager=manager,
            context=context,
            path=path,
        ):
            return False
    return True


def _apply_legacy_setting(
    definition: SettingDefinition,
    *,
    scope: ConfigurationScope,
    value: Any,
    manager: ConfigurationManager,
    context: ConfigurationContext,
    path: Path,
) -> bool:
    try:
        resolved = manager.resolve(definition.id, context=context)
    except ConfigurationError as exc:
        _logger.warning(
            "cannot resolve destination for legacy setting %r (%s); leaving %s untouched",
            definition.id,
            exc,
            path,
        )
        return False

    if resolved.source_scope is not None:
        _logger.debug(
            "legacy setting %r skipped; destination already has a value in %s scope",
            definition.id,
            resolved.source_scope.value,
        )
        return True

    try:
        manager.set_value(definition.id, value, scope=scope, context=context)
    except ConfigurationValidationError as exc:
        _logger.warning("skipping invalid legacy setting %r: %s", definition.id, exc.reason)
    except ConfigurationError as exc:
        _logger.warning(
            "cannot persist legacy setting %r (%s); leaving %s untouched",
            definition.id,
            exc,
            path,
        )
        return False
    return True


def _commit_migration(
    manager: ConfigurationManager,
    context: ConfigurationContext,
    path: Path,
) -> bool:
    if not manager.pending_changes(context):
        return True
    try:
        manager.commit(context)
    except ConfigurationError as exc:
        _logger.warning(
            "cannot commit migrated legacy settings (%s); leaving %s untouched",
            exc,
            path,
        )
        return False
    return True


def _rename_legacy_backup(path: Path) -> bool:
    backup_path = _next_backup_path(path)
    try:
        path.rename(backup_path)
    except OSError as exc:
        _logger.warning(
            "cannot rename migrated legacy settings %s to %s: %s",
            path,
            backup_path,
            exc,
        )
        return False
    _logger.info("migrated legacy settings %s to backup %s", path, backup_path)
    return True


def _discard_pending_migration(
    manager: ConfigurationManager,
    context: ConfigurationContext,
) -> None:
    """Drop pending preview values queued by an aborted migration."""
    try:
        manager.discard_pending(context)
    except ConfigurationError as exc:
        _logger.warning("cannot discard aborted legacy settings previews: %s", exc)


def _load_legacy_document(
    path: Path,
    migrator: SettingsMigrator,
) -> dict[str, Any]:
    try:
        raw_bytes = path.read_bytes()
    except OSError as exc:
        raise LegacySettingsMigrationError(
            f"cannot read legacy settings file {path}: {exc}"
        ) from exc
    try:
        raw_document = json.loads(raw_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise LegacySettingsMigrationError(
            f"legacy settings file {path} is not valid JSON: {exc}"
        ) from exc
    if not isinstance(raw_document, dict):
        raise LegacySettingsMigrationError(f"legacy settings file {path} is not a JSON object")
    document = cast("dict[str, Any]", raw_document)

    raw_version = document.get("schema_version", 0)
    if isinstance(raw_version, bool) or not isinstance(raw_version, int) or raw_version < 0:
        raise LegacySettingsMigrationError(
            f"legacy settings file {path} has invalid schema_version {raw_version!r}"
        )
    try:
        migrated = migrator.migrate(document, raw_version)
    except SettingsMigrationError as exc:
        raise LegacySettingsMigrationError(
            f"cannot migrate legacy settings file {path}: {exc}"
        ) from exc
    if not isinstance(migrated, dict):
        raise LegacySettingsMigrationError(
            f"legacy settings migration for {path} did not return a JSON object"
        )
    return migrated


def _legacy_scope(definition: SettingDefinition) -> ConfigurationScope | None:
    if len(definition.allowed_scopes) != 1:
        return None
    scope = next(iter(definition.allowed_scopes))
    if scope not in _MIGRATION_SCOPES:
        return None
    return scope


def _legacy_setting_value(
    document: Mapping[str, Any],
    setting_id: str,
) -> tuple[bool, Any]:
    head, separator, tail = setting_id.partition(".")
    if not separator or not tail:
        return False, None
    section = document.get(head)
    if not isinstance(section, Mapping) or tail not in section:
        return False, None
    return True, section[tail]


def _next_backup_path(path: Path) -> Path:
    candidate = path.with_name(f"{path.name}.migrated")
    if not candidate.exists():
        return candidate
    index = 1
    while True:
        candidate = path.with_name(f"{path.name}.migrated.{index}")
        if not candidate.exists():
            return candidate
        index += 1


__all__ = ["migrate_legacy_settings"]
