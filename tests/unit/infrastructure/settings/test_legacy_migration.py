"""Tests for the one-time legacy settings migration."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from cranioz.application.configuration import (
    ConfigurationContext,
    ConfigurationDocument,
    ConfigurationManager,
    ConfigurationStorageError,
    ConfigurationStore,
)
from cranioz.application.configuration.ports import ConfigurationStoreProvider
from cranioz.config.migration import CURRENT_CONFIGURATION_SCHEMA_VERSION
from cranioz.config.schema import ConfigurationScope
from cranioz.infrastructure.configuration import FilesystemConfigurationStoreProvider
from cranioz.infrastructure.settings.errors import SettingsMigrationError
from cranioz.infrastructure.settings.legacy_migration import migrate_legacy_settings
from cranioz.infrastructure.settings.migrator import SettingsMigrator
from cranioz.settings.preferences import (
    CORE_OWNER_ID,
    PROFESSIONAL_OWNER_ID,
    builtin_setting_definitions,
)

_CONTEXT = ConfigurationContext(application_id="cranioz")
_LEGACY_FILENAME = "settings.json"


class _RecordingPublisher:
    def __init__(self) -> None:
        self.events: list[Any] = []

    def publish(self, event: Any) -> None:
        self.events.append(event)


def _manager(
    settings_root: Path,
    *,
    store_provider: ConfigurationStoreProvider | None = None,
) -> ConfigurationManager:
    provider = store_provider or FilesystemConfigurationStoreProvider(
        settings_root=settings_root,
    )
    manager = ConfigurationManager(
        store_provider=provider,
        event_publisher=_RecordingPublisher(),
    )
    for definition in builtin_setting_definitions():
        manager.register_definition(definition)
    return manager


def _write_legacy(settings_root: Path, payload: Any) -> Path:
    path = settings_root / _LEGACY_FILENAME
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(payload, str):
        path.write_text(payload, encoding="utf-8")
    else:
        path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def _full_legacy_document() -> dict[str, Any]:
    return {
        "schema_version": CURRENT_CONFIGURATION_SCHEMA_VERSION,
        "appearance": {"theme_mode": "light"},
        "professional": {
            "ui.last_section": "budgets",
            "ui.navigation_order": ["identification", "address"],
            "ui.collapsed_sections": ["address"],
            "ui.visible_sections": ["identification", "budgets"],
        },
    }


def _load_values(settings_root: Path, folder: str, owner_id: str) -> dict[str, Any] | None:
    provider = FilesystemConfigurationStoreProvider(settings_root=settings_root)
    scope = ConfigurationScope.MACHINE if folder == "machine" else ConfigurationScope.APPLICATION
    store = provider.store(scope, _CONTEXT)
    document = store.load(owner_id)
    return None if document is None else dict(document.values)


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def test_missing_legacy_file_is_noop(tmp_path: Path) -> None:
    settings_root = tmp_path / "settings"
    settings_root.mkdir()
    manager = _manager(settings_root)

    assert (
        migrate_legacy_settings(
            legacy_path=settings_root / _LEGACY_FILENAME,
            manager=manager,
            context=_CONTEXT,
        )
        is False
    )
    assert not (settings_root / "machine").exists()
    assert not (settings_root / "application").exists()


def test_valid_legacy_file_migrates_by_owner_scope_and_is_backed_up(
    tmp_path: Path,
) -> None:
    settings_root = tmp_path / "settings"
    legacy_path = _write_legacy(settings_root, _full_legacy_document())
    original_text = legacy_path.read_text(encoding="utf-8")
    manager = _manager(settings_root)

    assert (
        migrate_legacy_settings(
            legacy_path=legacy_path,
            manager=manager,
            context=_CONTEXT,
        )
        is True
    )

    assert not legacy_path.exists()
    backup_path = settings_root / f"{_LEGACY_FILENAME}.migrated"
    assert backup_path.read_text(encoding="utf-8") == original_text

    assert _load_values(settings_root, "machine", CORE_OWNER_ID) == {
        "appearance.theme_mode": "light",
    }
    assert _load_values(settings_root, "application", PROFESSIONAL_OWNER_ID) == {
        "professional.ui.last_section": "budgets",
        "professional.ui.navigation_order": ["identification", "address"],
        "professional.ui.collapsed_sections": ["address"],
        "professional.ui.visible_sections": ["identification", "budgets"],
    }
    resolved = manager.resolve("appearance.theme_mode", context=_CONTEXT)
    assert resolved.source_scope is ConfigurationScope.MACHINE
    assert resolved.value == "light"
    assert manager.pending_changes(_CONTEXT) == ()

    # The legacy file is gone, so a second startup is a no-op.
    assert (
        migrate_legacy_settings(
            legacy_path=legacy_path,
            manager=manager,
            context=_CONTEXT,
        )
        is False
    )


def test_backup_name_is_unique(tmp_path: Path) -> None:
    settings_root = tmp_path / "settings"
    settings_root.mkdir()
    existing = settings_root / f"{_LEGACY_FILENAME}.migrated"
    existing.write_text("previous backup", encoding="utf-8")
    legacy_path = _write_legacy(settings_root, _full_legacy_document())
    manager = _manager(settings_root)

    assert (
        migrate_legacy_settings(
            legacy_path=legacy_path,
            manager=manager,
            context=_CONTEXT,
        )
        is True
    )

    assert existing.read_text(encoding="utf-8") == "previous backup"
    assert (settings_root / f"{_LEGACY_FILENAME}.migrated.1").exists()


def test_destination_value_wins_and_is_not_overwritten(tmp_path: Path) -> None:
    settings_root = tmp_path / "settings"
    legacy_path = _write_legacy(settings_root, _full_legacy_document())
    manager = _manager(settings_root)
    manager.set_value(
        "appearance.theme_mode",
        "system",
        scope=ConfigurationScope.MACHINE,
        context=_CONTEXT,
    )
    manager.commit(_CONTEXT)
    manager.set_value(
        "professional.ui.last_section",
        "schedule",
        scope=ConfigurationScope.APPLICATION,
        context=_CONTEXT,
    )

    assert (
        migrate_legacy_settings(
            legacy_path=legacy_path,
            manager=manager,
            context=_CONTEXT,
        )
        is True
    )

    assert _load_values(settings_root, "machine", CORE_OWNER_ID) == {
        "appearance.theme_mode": "system",
    }
    application_values = _load_values(settings_root, "application", PROFESSIONAL_OWNER_ID)
    assert application_values is not None
    assert application_values["professional.ui.last_section"] == "schedule"
    assert application_values["professional.ui.navigation_order"] == [
        "identification",
        "address",
    ]
    assert (settings_root / f"{_LEGACY_FILENAME}.migrated").exists()


def test_invalid_values_are_skipped_while_valid_values_migrate(tmp_path: Path) -> None:
    settings_root = tmp_path / "settings"
    legacy_path = _write_legacy(
        settings_root,
        {
            "schema_version": CURRENT_CONFIGURATION_SCHEMA_VERSION,
            "appearance": {"theme_mode": "purple"},
            "professional": {
                "ui.last_section": "",
                "ui.navigation_order": ["valid"],
                "ui.collapsed_sections": [1],
                "ui.visible_sections": ["valid", "  "],
            },
        },
    )
    manager = _manager(settings_root)

    assert (
        migrate_legacy_settings(
            legacy_path=legacy_path,
            manager=manager,
            context=_CONTEXT,
        )
        is True
    )

    assert _load_values(settings_root, "machine", CORE_OWNER_ID) is None
    assert _load_values(settings_root, "application", PROFESSIONAL_OWNER_ID) == {
        "professional.ui.navigation_order": ["valid"],
    }
    assert (settings_root / f"{_LEGACY_FILENAME}.migrated").exists()
    assert not legacy_path.exists()
    assert manager.pending_changes(_CONTEXT) == ()


@pytest.mark.parametrize(
    "payload",
    [
        "{not valid json",
        [1, 2, 3],
        {"schema_version": True, "appearance": {"theme_mode": "light"}},
        {"schema_version": 2, "appearance": {"theme_mode": "light"}},
        {"appearance": {"theme_mode": "light"}},
    ],
)
def test_invalid_or_unsupported_legacy_document_is_preserved(
    tmp_path: Path,
    payload: Any,
) -> None:
    settings_root = tmp_path / "settings"
    legacy_path = _write_legacy(settings_root, payload)
    original_text = legacy_path.read_text(encoding="utf-8")
    manager = _manager(settings_root)

    assert (
        migrate_legacy_settings(
            legacy_path=legacy_path,
            manager=manager,
            context=_CONTEXT,
        )
        is False
    )

    assert legacy_path.read_text(encoding="utf-8") == original_text
    assert not (settings_root / f"{_LEGACY_FILENAME}.migrated").exists()
    assert not (settings_root / "machine").exists()
    assert not (settings_root / "application").exists()


def test_migration_error_preserves_legacy_file(tmp_path: Path) -> None:
    class FailingMigrator(SettingsMigrator):
        def migrate(self, data: dict[str, Any], from_version: int) -> dict[str, Any]:
            raise SettingsMigrationError("boom")

    settings_root = tmp_path / "settings"
    legacy_path = _write_legacy(settings_root, _full_legacy_document())
    original_text = legacy_path.read_text(encoding="utf-8")
    manager = _manager(settings_root)

    assert (
        migrate_legacy_settings(
            legacy_path=legacy_path,
            manager=manager,
            context=_CONTEXT,
            migrator=FailingMigrator(),
        )
        is False
    )

    assert legacy_path.read_text(encoding="utf-8") == original_text
    assert not (settings_root / f"{_LEGACY_FILENAME}.migrated").exists()


@pytest.mark.parametrize(
    "destination_content",
    [
        "{not valid json",
        json.dumps(
            {
                "owner_id": PROFESSIONAL_OWNER_ID,
                "schema_version": CURRENT_CONFIGURATION_SCHEMA_VERSION + 99,
                "values": {},
            }
        ),
    ],
)
def test_corrupted_or_future_destination_is_not_overwritten_and_blocks_rename(
    tmp_path: Path,
    destination_content: str,
) -> None:
    settings_root = tmp_path / "settings"
    application_dir = settings_root / "application"
    application_dir.mkdir(parents=True)
    destination = application_dir / f"{PROFESSIONAL_OWNER_ID}.json"
    destination.write_text(destination_content, encoding="utf-8")
    legacy_path = _write_legacy(
        settings_root,
        {
            "schema_version": CURRENT_CONFIGURATION_SCHEMA_VERSION,
            "professional": {"ui.last_section": "budgets"},
        },
    )
    manager = _manager(settings_root)

    assert (
        migrate_legacy_settings(
            legacy_path=legacy_path,
            manager=manager,
            context=_CONTEXT,
        )
        is False
    )

    assert destination.read_text(encoding="utf-8") == destination_content
    assert legacy_path.exists()
    assert not (settings_root / f"{_LEGACY_FILENAME}.migrated").exists()


class _FailOnceStore:
    def __init__(self, inner: ConfigurationStore) -> None:
        self._inner = inner
        self._failed = False

    def load(self, owner_id: str) -> ConfigurationDocument | None:
        return self._inner.load(owner_id)

    def save(self, document: ConfigurationDocument) -> None:
        if not self._failed:
            self._failed = True
            raise ConfigurationStorageError(
                "injected save failure",
                owner_id=document.owner_id,
            )
        self._inner.save(document)

    def delete(self, owner_id: str) -> None:
        self._inner.delete(owner_id)


class _FailOnceApplicationProvider:
    def __init__(self, inner: ConfigurationStoreProvider) -> None:
        self._inner = inner
        self._failing_store: _FailOnceStore | None = None

    def store(
        self,
        scope: ConfigurationScope,
        context: ConfigurationContext,
    ) -> ConfigurationStore:
        store = self._inner.store(scope, context)
        if scope is ConfigurationScope.APPLICATION:
            if self._failing_store is None:
                self._failing_store = _FailOnceStore(store)
            return self._failing_store
        return store


def test_storage_failure_keeps_legacy_file_and_next_run_is_idempotent(
    tmp_path: Path,
) -> None:
    settings_root = tmp_path / "settings"
    legacy_path = _write_legacy(settings_root, _full_legacy_document())
    base_provider = FilesystemConfigurationStoreProvider(settings_root=settings_root)
    failing_manager = _manager(
        settings_root,
        store_provider=_FailOnceApplicationProvider(base_provider),
    )

    assert (
        migrate_legacy_settings(
            legacy_path=legacy_path,
            manager=failing_manager,
            context=_CONTEXT,
        )
        is False
    )

    assert legacy_path.exists()
    assert not (settings_root / f"{_LEGACY_FILENAME}.migrated").exists()
    assert _load_values(settings_root, "machine", CORE_OWNER_ID) is None
    assert _load_values(settings_root, "application", PROFESSIONAL_OWNER_ID) is None
    assert failing_manager.pending_changes(_CONTEXT) == ()

    retry_manager = _manager(settings_root)
    assert (
        migrate_legacy_settings(
            legacy_path=legacy_path,
            manager=retry_manager,
            context=_CONTEXT,
        )
        is True
    )
    assert not legacy_path.exists()
    assert (settings_root / f"{_LEGACY_FILENAME}.migrated").exists()
    assert _load_values(settings_root, "machine", CORE_OWNER_ID) == {
        "appearance.theme_mode": "light",
    }


def test_unknown_legacy_keys_are_ignored_and_preserved_in_backup(tmp_path: Path) -> None:
    settings_root = tmp_path / "settings"
    payload = _full_legacy_document()
    payload["unknown"] = {"value": 1}
    payload["professional"]["ui.unknown"] = "kept-only-in-backup"
    legacy_path = _write_legacy(settings_root, payload)
    original_text = legacy_path.read_text(encoding="utf-8")
    manager = _manager(settings_root)

    assert (
        migrate_legacy_settings(
            legacy_path=legacy_path,
            manager=manager,
            context=_CONTEXT,
        )
        is True
    )

    backup = settings_root / f"{_LEGACY_FILENAME}.migrated"
    assert backup.read_text(encoding="utf-8") == original_text
    assert _read_json(backup) == payload
    application_values = _load_values(settings_root, "application", PROFESSIONAL_OWNER_ID)
    assert application_values is not None
    assert "professional.ui.unknown" not in application_values
