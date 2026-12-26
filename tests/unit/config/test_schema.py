"""Tests for configuration setting definitions and value validation."""

from __future__ import annotations

from dataclasses import FrozenInstanceError
from typing import Any

import pytest

from cranioz.config.schema import (
    ApplicationPolicy,
    ConfigError,
    ConfigurationSchemaError,
    ConfigurationScope,
    SettingDataType,
    SettingDefinition,
    SettingOwnerType,
    build_config,
    validate_setting_value,
)


def _definition(**overrides: Any) -> SettingDefinition:
    values: dict[str, Any] = {
        "id": "test.setting",
        "owner_id": "cranioz.core",
        "owner_type": SettingOwnerType.CORE,
        "data_type": SettingDataType.STRING,
        "default": "value",
        "allowed_scopes": frozenset({ConfigurationScope.APPLICATION}),
        "application_policy": ApplicationPolicy.IMMEDIATE,
    }
    values.update(overrides)
    return SettingDefinition(**values)


def test_valid_definition_exposes_declared_metadata() -> None:
    definition = _definition(
        metadata={"category": "appearance"},
        depends_on=("other.setting",),
        snapshot_on_create=True,
    )

    assert definition.id == "test.setting"
    assert definition.owner_id == "cranioz.core"
    assert definition.default == "value"
    assert definition.allowed_scopes == frozenset({ConfigurationScope.APPLICATION})
    assert definition.metadata["category"] == "appearance"
    assert definition.depends_on == ("other.setting",)
    assert definition.snapshot_on_create is True


def test_definition_is_frozen() -> None:
    definition = _definition()
    with pytest.raises(FrozenInstanceError):
        definition.id = "other"  # type: ignore[misc]


def test_definition_metadata_is_copied_and_read_only() -> None:
    source: dict[str, Any] = {"nested": {"items": [1]}}
    definition = _definition(metadata=source)
    source["nested"]["items"].append(2)

    assert definition.metadata["nested"] == {"items": [1]}
    with pytest.raises(TypeError):
        definition.metadata["new"] = "value"  # type: ignore[index]


def test_definition_default_is_copied() -> None:
    default = ["a"]
    definition = _definition(data_type=SettingDataType.STRING_LIST, default=default)
    default.append("b")

    assert definition.default == ["a"]


@pytest.mark.parametrize("bad_id", ["", "   ", None, 42])
def test_definition_rejects_invalid_id(bad_id: Any) -> None:
    with pytest.raises(ConfigurationSchemaError, match="setting id"):
        _definition(id=bad_id)


@pytest.mark.parametrize("bad_owner", ["", "   ", None, 42])
def test_definition_rejects_invalid_owner_id(bad_owner: Any) -> None:
    with pytest.raises(ConfigurationSchemaError, match="owner_id"):
        _definition(owner_id=bad_owner)


def test_definition_rejects_invalid_owner_type() -> None:
    with pytest.raises(ConfigurationSchemaError, match="owner_type"):
        _definition(owner_type="core")


def test_definition_rejects_invalid_data_type() -> None:
    with pytest.raises(ConfigurationSchemaError, match="data_type"):
        _definition(data_type="string")


def test_definition_rejects_invalid_application_policy() -> None:
    with pytest.raises(ConfigurationSchemaError, match="application_policy"):
        _definition(application_policy="immediate")


@pytest.mark.parametrize("bad_scopes", [frozenset(), {ConfigurationScope.APPLICATION}])
def test_definition_rejects_invalid_or_empty_allowed_scopes(bad_scopes: Any) -> None:
    with pytest.raises(ConfigurationSchemaError, match="allowed_scopes"):
        _definition(allowed_scopes=bad_scopes)


def test_definition_rejects_non_scope_in_allowed_scopes() -> None:
    with pytest.raises(ConfigurationSchemaError, match="ConfigurationScope"):
        _definition(allowed_scopes=frozenset({"application"}))


def test_definition_rejects_machine_local_with_other_scopes() -> None:
    with pytest.raises(ConfigurationSchemaError, match="only MACHINE"):
        _definition(
            allowed_scopes=frozenset({ConfigurationScope.MACHINE, ConfigurationScope.APPLICATION}),
            machine_local=True,
        )


def test_definition_rejects_machine_scope_without_machine_local() -> None:
    with pytest.raises(ConfigurationSchemaError, match="machine_local"):
        _definition(allowed_scopes=frozenset({ConfigurationScope.MACHINE}))


def test_definition_accepts_machine_local_with_only_machine_scope() -> None:
    definition = _definition(
        allowed_scopes=frozenset({ConfigurationScope.MACHINE}),
        machine_local=True,
    )
    assert definition.machine_local is True
    assert definition.allowed_scopes == frozenset({ConfigurationScope.MACHINE})


def test_definition_rejects_non_boolean_snapshot_on_create() -> None:
    with pytest.raises(ConfigurationSchemaError, match="snapshot_on_create"):
        _definition(snapshot_on_create=1)


def test_definition_rejects_non_callable_validation() -> None:
    with pytest.raises(ConfigurationSchemaError, match="validation"):
        _definition(validation="not callable")


@pytest.mark.parametrize("bad_dependencies", [["dep"], ("",), ("  ",), (1,)])
def test_definition_rejects_invalid_depends_on(bad_dependencies: Any) -> None:
    with pytest.raises(ConfigurationSchemaError, match="depends_on"):
        _definition(depends_on=bad_dependencies)


def test_definition_rejects_self_dependency() -> None:
    with pytest.raises(ConfigurationSchemaError, match="itself"):
        _definition(depends_on=("test.setting",))


def test_definition_rejects_duplicate_dependencies() -> None:
    with pytest.raises(ConfigurationSchemaError, match="duplicates"):
        _definition(depends_on=("other", "other"))


def test_definition_rejects_non_mapping_metadata() -> None:
    with pytest.raises(ConfigurationSchemaError, match="metadata"):
        _definition(metadata=["not", "mapping"])


def test_definition_rejects_default_with_wrong_type() -> None:
    with pytest.raises(ConfigurationSchemaError, match="invalid default"):
        _definition(data_type=SettingDataType.INTEGER, default="not an integer")


def test_definition_rejects_default_failing_custom_validation() -> None:
    with pytest.raises(ConfigurationSchemaError, match="invalid default"):
        _definition(validation=lambda value: "not allowed")


@pytest.mark.parametrize(
    ("data_type", "valid_value", "invalid_value"),
    [
        (SettingDataType.STRING, "text", 1),
        (SettingDataType.INTEGER, 3, True),
        (SettingDataType.FLOAT, 1.5, False),
        (SettingDataType.BOOLEAN, True, 1),
        (SettingDataType.STRING_LIST, ["a", "b"], ["a", 2]),
    ],
)
def test_validate_setting_value_checks_data_type(
    data_type: SettingDataType,
    valid_value: Any,
    invalid_value: Any,
) -> None:
    definition = _definition(data_type=data_type, default=valid_value)

    assert validate_setting_value(definition, valid_value) is None
    reason = validate_setting_value(definition, invalid_value)
    assert isinstance(reason, str)
    assert "expected" in reason


def test_validate_setting_value_accepts_int_for_float() -> None:
    definition = _definition(data_type=SettingDataType.FLOAT, default=1.0)
    assert validate_setting_value(definition, 2) is None


def test_validate_setting_value_runs_custom_validator() -> None:
    definition = _definition(
        default="ok",
        validation=lambda value: None if value == "ok" else "must be ok",
    )

    assert validate_setting_value(definition, "ok") is None
    assert validate_setting_value(definition, "bad") == "must be ok"


def test_validate_setting_value_uses_fallback_for_empty_validator_reason() -> None:
    definition = _definition(
        default="ok",
        validation=lambda value: "" if value == "bad" else None,
    )
    assert validate_setting_value(definition, "bad") == "validation failed"


def test_existing_build_config_behaviour_is_preserved() -> None:
    config = build_config(
        {
            "app": {
                "name": "CranioZ",
                "version": "0.3.0",
                "language": "pt-BR",
                "theme": "dark",
                "recent_projects_limit": 10,
            },
            "logging": {"level": "INFO", "format": "%(message)s"},
        },
        {
            "paths": {
                "project_root": None,
                "flows_root": None,
                "cache_root": None,
                "settings_root": None,
            }
        },
    )

    assert config.app.name == "CranioZ"
    assert config.app.recent_projects_limit == 10
    with pytest.raises(ConfigError, match="missing key"):
        build_config({"app": {}}, {"paths": {}})
