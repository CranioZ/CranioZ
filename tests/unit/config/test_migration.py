"""Tests for configuration schema migration."""

from __future__ import annotations

from typing import Any

import pytest

from cranioz.config.migration import (
    CURRENT_CONFIGURATION_SCHEMA_VERSION,
    CURRENT_SCHEMA_VERSION,
    ConfigMigrationError,
    ConfigMigrator,
    ConfigurationDocumentMigrationError,
    ConfigurationDocumentMigrator,
)


def _document(owner_id: str = "cranioz.core", version: int = 1) -> dict[str, Any]:
    return {
        "owner_id": owner_id,
        "schema_version": version,
        "values": {"appearance.theme_mode": "dark"},
    }


# ----- Packaged system configuration migrator -----------------------


def test_config_migrator_returns_current_schema_data() -> None:
    data = {"app": {"name": "CranioZ"}}
    migrated = ConfigMigrator().migrate(data, CURRENT_SCHEMA_VERSION)
    assert migrated == data


def test_config_migrator_rejects_future_schema() -> None:
    with pytest.raises(ConfigMigrationError, match="newer"):
        ConfigMigrator().migrate({}, CURRENT_SCHEMA_VERSION + 1)


def test_config_migrator_rejects_missing_path() -> None:
    with pytest.raises(ConfigMigrationError, match="no migration"):
        ConfigMigrator().migrate({}, CURRENT_SCHEMA_VERSION - 1)


# ----- Configuration document migrator -------------------------------


def test_document_migrator_returns_deep_copy_of_current_document() -> None:
    original = _document()
    migrated = ConfigurationDocumentMigrator().migrate(original, owner_id="cranioz.core")
    migrated["values"]["appearance.theme_mode"] = "light"

    assert original["values"]["appearance.theme_mode"] == "dark"


def test_document_migrator_runs_sequential_steps() -> None:
    migrator = ConfigurationDocumentMigrator(current_version=3)
    calls: list[str] = []

    def step_one(document: dict[str, Any]) -> dict[str, Any]:
        calls.append("1->2")
        document["values"]["intermediate"] = True
        document["schema_version"] = 2
        return document

    def step_two(document: dict[str, Any]) -> dict[str, Any]:
        calls.append("2->3")
        document["values"].pop("intermediate")
        document["values"]["final"] = "yes"
        document["schema_version"] = 3
        return document

    migrator.register("cranioz.core", 1, 2, step_one)
    migrator.register("cranioz.core", 2, 3, step_two)
    original = _document(version=1)

    migrated = migrator.migrate(original, owner_id="cranioz.core")

    assert calls == ["1->2", "2->3"]
    assert migrated == {
        "owner_id": "cranioz.core",
        "schema_version": 3,
        "values": {"appearance.theme_mode": "dark", "final": "yes"},
    }
    assert original == _document(version=1)


def test_document_migrator_starts_from_supported_intermediate_version() -> None:
    migrator = ConfigurationDocumentMigrator(current_version=3)
    migrator.register(
        "cranioz.core",
        2,
        3,
        lambda document: {**document, "schema_version": 3},
    )

    migrated = migrator.migrate(_document(version=2), owner_id="cranioz.core")
    assert migrated["schema_version"] == 3


def test_document_migrator_keeps_owners_isolated() -> None:
    migrator = ConfigurationDocumentMigrator(current_version=2)
    migrator.register(
        "cranioz.core",
        1,
        2,
        lambda document: {**document, "schema_version": 2},
    )

    with pytest.raises(ConfigurationDocumentMigrationError, match="no migration"):
        migrator.migrate(_document("professional", version=1), owner_id="professional")


def test_document_migrator_rejects_future_schema() -> None:
    migrator = ConfigurationDocumentMigrator(current_version=2)
    with pytest.raises(ConfigurationDocumentMigrationError, match="newer"):
        migrator.migrate(_document(version=3), owner_id="cranioz.core")


@pytest.mark.parametrize("bad_version", [0, -1, True, "1", None])
def test_document_migrator_rejects_invalid_schema_version(bad_version: Any) -> None:
    document = _document()
    document["schema_version"] = bad_version
    with pytest.raises(ConfigurationDocumentMigrationError, match="invalid"):
        ConfigurationDocumentMigrator().migrate(document, owner_id="cranioz.core")


def test_document_migrator_rejects_non_mapping_document() -> None:
    with pytest.raises(ConfigurationDocumentMigrationError, match="mapping"):
        ConfigurationDocumentMigrator().migrate(
            ["not", "a", "mapping"],  # type: ignore[arg-type]
            owner_id="cranioz.core",
        )


def test_document_migrator_rejects_invalid_owner_id() -> None:
    with pytest.raises(ConfigurationDocumentMigrationError, match="owner_id"):
        ConfigurationDocumentMigrator().migrate(_document(), owner_id="  ")


def test_document_migrator_reports_missing_migration_path() -> None:
    with pytest.raises(ConfigurationDocumentMigrationError, match="no migration"):
        ConfigurationDocumentMigrator(current_version=2).migrate(
            _document(version=1), owner_id="cranioz.core"
        )


def test_document_migrator_wraps_failing_migration_and_preserves_input() -> None:
    migrator = ConfigurationDocumentMigrator(current_version=2)

    def failing_migration(document: dict[str, Any]) -> dict[str, Any]:
        document["values"]["mutated"] = True
        raise RuntimeError("boom")

    migrator.register("cranioz.core", 1, 2, failing_migration)
    original = _document()

    with pytest.raises(ConfigurationDocumentMigrationError, match="boom"):
        migrator.migrate(original, owner_id="cranioz.core")

    assert original == _document()


def test_document_migrator_rejects_migration_returning_non_dictionary() -> None:
    migrator = ConfigurationDocumentMigrator(current_version=2)
    migrator.register(
        "cranioz.core",
        1,
        2,
        lambda document: ["not", "a", "dict"],  # type: ignore[return-value]
    )

    with pytest.raises(ConfigurationDocumentMigrationError, match="dictionary"):
        migrator.migrate(_document(), owner_id="cranioz.core")


def test_document_migrator_rejects_owner_id_change() -> None:
    migrator = ConfigurationDocumentMigrator(current_version=2)
    migrator.register(
        "cranioz.core",
        1,
        2,
        lambda document: {**document, "owner_id": "other", "schema_version": 2},
    )

    with pytest.raises(ConfigurationDocumentMigrationError, match="preserve owner_id"):
        migrator.migrate(_document(), owner_id="cranioz.core")


def test_document_migrator_requires_target_schema_version() -> None:
    migrator = ConfigurationDocumentMigrator(current_version=2)
    migrator.register(
        "cranioz.core",
        1,
        2,
        lambda document: {**document, "schema_version": 1},
    )

    with pytest.raises(ConfigurationDocumentMigrationError, match="schema_version to 2"):
        migrator.migrate(_document(), owner_id="cranioz.core")


@pytest.mark.parametrize("current_version", [0, -1, True, "2"])
def test_document_migrator_rejects_invalid_current_version(current_version: Any) -> None:
    with pytest.raises(ValueError, match="current_version"):
        ConfigurationDocumentMigrator(current_version=current_version)


@pytest.mark.parametrize(
    ("owner_id", "from_version", "to_version", "message"),
    [
        ("", 1, 2, "owner_id"),
        ("cranioz.core", 0, 2, "positive"),
        ("cranioz.core", 2, 2, "greater"),
        ("cranioz.core", 2, 1, "greater"),
        ("cranioz.core", 1, 3, "exceeds"),
    ],
)
def test_document_migrator_rejects_invalid_registration(
    owner_id: str,
    from_version: int,
    to_version: int,
    message: str,
) -> None:
    migrator = ConfigurationDocumentMigrator(current_version=2)
    with pytest.raises(ValueError, match=message):
        migrator.register(owner_id, from_version, to_version, lambda document: document)


def test_document_migrator_rejects_non_callable_migration() -> None:
    migrator = ConfigurationDocumentMigrator(current_version=2)
    with pytest.raises(TypeError, match="callable"):
        migrator.register("cranioz.core", 1, 2, "not callable")  # type: ignore[arg-type]


def test_document_migrator_rejects_duplicate_registration() -> None:
    migrator = ConfigurationDocumentMigrator(current_version=2)
    migrator.register("cranioz.core", 1, 2, lambda document: document)
    with pytest.raises(ValueError, match="already registered"):
        migrator.register("cranioz.core", 1, 2, lambda document: document)


def test_default_current_version_constant() -> None:
    assert ConfigurationDocumentMigrator().current_version == CURRENT_CONFIGURATION_SCHEMA_VERSION
