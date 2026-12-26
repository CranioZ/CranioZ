"""Tests for FilesystemConfigurationStore and its provider."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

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
from cranioz.application.configuration.ports import ConfigurationDocument
from cranioz.config.migration import ConfigurationDocumentMigrator
from cranioz.config.schema import ConfigurationScope
from cranioz.infrastructure.configuration.filesystem_store import (
    APPLICATION_DIR_NAME,
    MACHINE_DIR_NAME,
    FilesystemConfigurationStore,
    FilesystemConfigurationStoreProvider,
)


def _document(
    owner_id: str = "cranioz.core",
    *,
    version: int = 1,
    values: dict[str, Any] | None = None,
) -> ConfigurationDocument:
    return ConfigurationDocument(
        owner_id=owner_id,
        schema_version=version,
        values=values if values is not None else {"appearance.theme_mode": "dark"},
    )


def _raw_document(owner_id: str = "cranioz.core", *, version: int = 1) -> dict[str, Any]:
    return {
        "owner_id": owner_id,
        "schema_version": version,
        "values": {"appearance.theme_mode": "dark"},
    }


def _write_json(path: Path, payload: Any) -> bytes:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, indent=2) + "\n"
    path.write_text(text, encoding="utf-8", newline="\n")
    return path.read_bytes()


# ----- Basic load/save ---------------------------------------------------


def test_load_missing_document_returns_none(tmp_path: Path) -> None:
    store = FilesystemConfigurationStore(tmp_path)
    assert store.load("cranioz.core") is None


def test_save_and_load_round_trip(tmp_path: Path) -> None:
    store = FilesystemConfigurationStore(tmp_path)
    store.save(_document(values={"appearance.theme_mode": "light"}))

    loaded = store.load("cranioz.core")
    assert loaded == _document(values={"appearance.theme_mode": "light"})


def test_save_writes_exact_utf8_json_format(tmp_path: Path) -> None:
    store = FilesystemConfigurationStore(tmp_path)
    store.save(_document(values={"zeta": "último", "alpha": 1}))

    path = tmp_path / "cranioz.core.json"
    expected = (
        json.dumps(
            {
                "owner_id": "cranioz.core",
                "schema_version": 1,
                "values": {"alpha": 1, "zeta": "último"},
            },
            indent=2,
            sort_keys=True,
        )
        + "\n"
    )
    assert path.read_text(encoding="utf-8") == expected
    assert not path.with_name(path.name + ".tmp").exists()


def test_save_creates_missing_directories(tmp_path: Path) -> None:
    root = tmp_path / "nested" / "application"
    store = FilesystemConfigurationStore(root)
    store.save(_document())

    assert (root / "cranioz.core.json").is_file()


def test_save_preserves_unknown_values(tmp_path: Path) -> None:
    store = FilesystemConfigurationStore(tmp_path)
    store.save(_document(values={"known": "one", "legacy.unknown": {"x": [1, 2]}}))

    loaded = store.load("cranioz.core")
    assert loaded is not None
    updated = ConfigurationDocument(
        owner_id="cranioz.core",
        schema_version=loaded.schema_version,
        values={**loaded.values, "known": "two"},
    )
    store.save(updated)

    raw = json.loads((tmp_path / "cranioz.core.json").read_text(encoding="utf-8"))
    assert raw["values"] == {"known": "two", "legacy.unknown": {"x": [1, 2]}}


def test_save_serialization_failure_leaves_existing_file_untouched(tmp_path: Path) -> None:
    store = FilesystemConfigurationStore(tmp_path)
    path = tmp_path / "cranioz.core.json"
    original = _write_json(path, _raw_document())

    with pytest.raises(ConfigurationDocumentError, match="serialize"):
        store.save(_document(values={"bad": object()}))

    assert path.read_bytes() == original
    assert not path.with_name(path.name + ".tmp").exists()


def test_delete_removes_document_and_missing_delete_is_noop(tmp_path: Path) -> None:
    store = FilesystemConfigurationStore(tmp_path)
    store.save(_document())
    path = tmp_path / "cranioz.core.json"

    store.delete("cranioz.core")
    store.delete("cranioz.core")
    assert not path.exists()
    assert store.load("cranioz.core") is None


# ----- Owner id path safety ---------------------------------------------


@pytest.mark.parametrize(
    "bad_owner",
    [
        "",
        "   ",
        "../escape",
        "a/b",
        "a\\b",
        "C:evil",
        ".hidden",
        "a..b",
        "bad\x00name",
        "bad\nname",
    ],
)
def test_owner_id_must_be_safe_single_segment(tmp_path: Path, bad_owner: str) -> None:
    store = FilesystemConfigurationStore(tmp_path)
    with pytest.raises(ConfigurationDocumentError):
        store.load(bad_owner)
    with pytest.raises(ConfigurationDocumentError):
        store.delete(bad_owner)
    with pytest.raises(ConfigurationDocumentError):
        store.save(_document(bad_owner))


# ----- Malformed, future, and migrated documents ------------------------


@pytest.mark.parametrize(
    "payload",
    [
        {"owner_id": "other", "schema_version": 1, "values": {}},
        {"owner_id": "cranioz.core", "schema_version": 1},
        {
            "owner_id": "cranioz.core",
            "schema_version": 0,
            "values": {},
        },
        {
            "owner_id": "cranioz.core",
            "schema_version": True,
            "values": {},
        },
        {
            "owner_id": "cranioz.core",
            "schema_version": 1,
            "values": [],
        },
        {
            "owner_id": "cranioz.core",
            "schema_version": 1,
            "values": {"": "bad key"},
        },
        {
            "owner_id": "cranioz.core",
            "schema_version": 1,
            "values": {},
            "unexpected": True,
        },
        [1, 2, 3],
    ],
)
def test_malformed_document_raises_and_enters_safe_state(
    tmp_path: Path,
    payload: Any,
) -> None:
    store = FilesystemConfigurationStore(tmp_path)
    path = tmp_path / "cranioz.core.json"
    original = _write_json(path, payload)

    with pytest.raises(ConfigurationStoreError):
        store.load("cranioz.core")

    assert path.read_bytes() == original
    with pytest.raises(ConfigurationStoreError, match="refusing to overwrite"):
        store.save(_document())
    with pytest.raises(ConfigurationStoreError, match="refusing to delete"):
        store.delete("cranioz.core")
    assert path.read_bytes() == original


def test_invalid_json_raises_and_preserves_file(tmp_path: Path) -> None:
    store = FilesystemConfigurationStore(tmp_path)
    path = tmp_path / "cranioz.core.json"
    path.write_text("{not json", encoding="utf-8")
    original = path.read_bytes()

    with pytest.raises(ConfigurationDocumentError, match="invalid JSON"):
        store.load("cranioz.core")

    assert path.read_bytes() == original
    with pytest.raises(ConfigurationStoreError, match="refusing to overwrite"):
        store.save(_document())


def test_future_schema_raises_and_preserves_file(tmp_path: Path) -> None:
    store = FilesystemConfigurationStore(tmp_path)
    path = tmp_path / "cranioz.core.json"
    original = _write_json(path, _raw_document(version=2))

    with pytest.raises(ConfigurationFutureSchemaError, match="newer"):
        store.load("cranioz.core")

    assert path.read_bytes() == original
    with pytest.raises(ConfigurationStoreError, match="refusing to overwrite"):
        store.save(_document())


def test_migration_from_older_schema_creates_backup_and_preserves_original(
    tmp_path: Path,
) -> None:
    migrator = ConfigurationDocumentMigrator(current_version=2)

    def migrate_v1_to_v2(document: dict[str, Any]) -> dict[str, Any]:
        values = dict(document["values"])
        values["new.setting"] = "migrated"
        return {**document, "schema_version": 2, "values": values}

    migrator.register("cranioz.core", 1, 2, migrate_v1_to_v2)
    store = FilesystemConfigurationStore(tmp_path, migrator=migrator)
    path = tmp_path / "cranioz.core.json"
    original = _write_json(path, _raw_document(version=1))

    loaded = store.load("cranioz.core")

    assert loaded == _document(
        version=2, values={"appearance.theme_mode": "dark", "new.setting": "migrated"}
    )
    backup = tmp_path / "cranioz.core.json.v1.bak"
    assert backup.read_bytes() == original
    assert json.loads(path.read_text(encoding="utf-8"))["schema_version"] == 1

    store.save(loaded)
    persisted = json.loads(path.read_text(encoding="utf-8"))
    assert persisted["schema_version"] == 2
    assert persisted["values"]["new.setting"] == "migrated"


def test_failed_migration_preserves_original_and_blocks_overwrite(tmp_path: Path) -> None:
    migrator = ConfigurationDocumentMigrator(current_version=2)

    def failing_migration(document: dict[str, Any]) -> dict[str, Any]:
        raise RuntimeError("cannot migrate")

    migrator.register("cranioz.core", 1, 2, failing_migration)
    store = FilesystemConfigurationStore(tmp_path, migrator=migrator)
    path = tmp_path / "cranioz.core.json"
    original = _write_json(path, _raw_document(version=1))

    with pytest.raises(ConfigurationMigrationError, match="cannot migrate"):
        store.load("cranioz.core")

    assert path.read_bytes() == original
    with pytest.raises(ConfigurationStoreError, match="refusing to overwrite"):
        store.save(_document(version=2, values={"replacement": True}))


def test_migration_with_wrong_target_version_is_rejected(tmp_path: Path) -> None:
    migrator = ConfigurationDocumentMigrator(current_version=2)
    migrator.register(
        "cranioz.core",
        1,
        2,
        lambda document: {**document, "schema_version": 3},
    )
    store = FilesystemConfigurationStore(tmp_path, migrator=migrator)
    path = tmp_path / "cranioz.core.json"
    original = _write_json(path, _raw_document(version=1))

    with pytest.raises(ConfigurationMigrationError):
        store.load("cranioz.core")

    assert path.read_bytes() == original


def test_missing_migration_is_reported_as_migration_error(tmp_path: Path) -> None:
    store = FilesystemConfigurationStore(
        tmp_path,
        migrator=ConfigurationDocumentMigrator(current_version=2),
    )
    path = tmp_path / "cranioz.core.json"
    original = _write_json(path, _raw_document(version=1))

    with pytest.raises(ConfigurationMigrationError, match="no migration"):
        store.load("cranioz.core")

    assert path.read_bytes() == original


def test_save_rejects_future_schema_version(tmp_path: Path) -> None:
    store = FilesystemConfigurationStore(tmp_path)
    with pytest.raises(ConfigurationFutureSchemaError):
        store.save(_document(version=2))


def test_save_rejects_non_document(tmp_path: Path) -> None:
    store = FilesystemConfigurationStore(tmp_path)
    with pytest.raises(TypeError, match="ConfigurationDocument"):
        store.save({"owner_id": "cranioz.core"})  # type: ignore[arg-type]


def test_save_io_failure_raises_storage_error(tmp_path: Path) -> None:
    root = tmp_path / "configuration"
    root.mkdir()
    # A file where the owner document's parent/name conflicts is less portable;
    # make the owner document path itself a directory so replace fails.
    (root / "cranioz.core.json").mkdir()
    store = FilesystemConfigurationStore(root)

    with pytest.raises(ConfigurationStorageError):
        store.save(_document())


# ----- Provider ----------------------------------------------------------


def _context(**overrides: str) -> ConfigurationContext:
    values = {"application_id": "cranioz", "project_id": "project-1"}
    values.update(overrides)
    return ConfigurationContext(**values)


def test_provider_application_location(tmp_path: Path) -> None:
    settings_root = tmp_path / "settings"
    provider = FilesystemConfigurationStoreProvider(settings_root=settings_root)
    store = provider.store(ConfigurationScope.APPLICATION, _context())
    store.save(_document())

    path = settings_root / APPLICATION_DIR_NAME / "cranioz.core.json"
    assert path.is_file()
    assert provider.store(ConfigurationScope.APPLICATION, _context()) is store


def test_provider_machine_location(tmp_path: Path) -> None:
    settings_root = tmp_path / "settings"
    provider = FilesystemConfigurationStoreProvider(settings_root=settings_root)
    store = provider.store(ConfigurationScope.MACHINE, _context())
    store.save(_document())

    path = settings_root / MACHINE_DIR_NAME / "cranioz.core.json"
    assert path.is_file()


def test_provider_project_location_uses_project_path_resolver(tmp_path: Path) -> None:
    settings_root = tmp_path / "settings"
    projects_root = tmp_path / "projects"
    provider = FilesystemConfigurationStoreProvider(
        settings_root=settings_root,
        projects_root=projects_root,
    )
    context = _context(project_id="abc-123")
    store = provider.store(ConfigurationScope.PROJECT, context)
    store.save(_document())

    path = projects_root / "abc-123" / "configuration" / "cranioz.core.json"
    assert path.is_file()
    assert provider.store(ConfigurationScope.PROJECT, context) is store
    other_context = _context(project_id="other-project")
    assert provider.store(ConfigurationScope.PROJECT, other_context) is not store


def test_provider_study_scope_is_unavailable(tmp_path: Path) -> None:
    provider = FilesystemConfigurationStoreProvider(
        settings_root=tmp_path / "settings",
        projects_root=tmp_path / "projects",
    )
    context = _context(study_id="study-1")
    with pytest.raises(ConfigurationStoreUnavailable, match="STUDY"):
        provider.store(ConfigurationScope.STUDY, context)


def test_provider_project_scope_requires_projects_root(tmp_path: Path) -> None:
    provider = FilesystemConfigurationStoreProvider(settings_root=tmp_path / "settings")
    with pytest.raises(ConfigurationStoreUnavailable, match="projects_root"):
        provider.store(ConfigurationScope.PROJECT, _context())


def test_provider_project_scope_requires_project_id(tmp_path: Path) -> None:
    provider = FilesystemConfigurationStoreProvider(
        settings_root=tmp_path / "settings",
        projects_root=tmp_path / "projects",
    )
    context = ConfigurationContext(application_id="cranioz")
    with pytest.raises(InvalidConfigurationContext, match="project_id"):
        provider.store(ConfigurationScope.PROJECT, context)


def test_provider_rejects_invalid_project_id_as_invalid_context(tmp_path: Path) -> None:
    provider = FilesystemConfigurationStoreProvider(
        settings_root=tmp_path / "settings",
        projects_root=tmp_path / "projects",
    )
    context = _context(project_id="abc/def")
    with pytest.raises(InvalidConfigurationContext, match="invalid project_id"):
        provider.store(ConfigurationScope.PROJECT, context)


def test_provider_rejects_invalid_scope_and_context(tmp_path: Path) -> None:
    provider = FilesystemConfigurationStoreProvider(settings_root=tmp_path / "settings")
    with pytest.raises(InvalidConfigurationContext, match="scope"):
        provider.store("application", _context())  # type: ignore[arg-type]
    with pytest.raises(InvalidConfigurationContext, match="context"):
        provider.store(ConfigurationScope.APPLICATION, "not a context")  # type: ignore[arg-type]
