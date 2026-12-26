"""Tests for SettingDefinitionRegistry."""

from __future__ import annotations

from typing import Any

import pytest

from cranioz.application.configuration.errors import (
    SettingDefinitionError,
    UnknownSettingError,
)
from cranioz.application.configuration.registry import SettingDefinitionRegistry
from cranioz.config.schema import (
    ApplicationPolicy,
    ConfigurationScope,
    SettingDataType,
    SettingDefinition,
    SettingOwnerType,
)


def _definition(
    setting_id: str,
    *,
    owner_id: str = "cranioz.core",
) -> SettingDefinition:
    return SettingDefinition(
        id=setting_id,
        owner_id=owner_id,
        owner_type=SettingOwnerType.CORE,
        data_type=SettingDataType.STRING,
        default="value",
        allowed_scopes=frozenset({ConfigurationScope.APPLICATION}),
        application_policy=ApplicationPolicy.IMMEDIATE,
    )


def test_empty_registry_has_no_definitions() -> None:
    registry = SettingDefinitionRegistry()
    assert len(registry) == 0
    assert registry.list() == ()
    assert registry.contains("missing") is False


def test_register_and_get_definition() -> None:
    definition = _definition("appearance.theme")
    registry = SettingDefinitionRegistry()
    registry.register(definition)

    assert registry.get("appearance.theme") is definition
    assert registry.contains("appearance.theme") is True
    assert len(registry) == 1


def test_constructor_registers_definitions() -> None:
    definitions = (_definition("b.setting"), _definition("a.setting"))
    registry = SettingDefinitionRegistry(definitions)
    assert len(registry) == 2
    assert [item.id for item in registry.list()] == ["a.setting", "b.setting"]


def test_register_rejects_duplicate_identifier() -> None:
    registry = SettingDefinitionRegistry([_definition("a.setting")])
    with pytest.raises(SettingDefinitionError, match="already registered") as exc_info:
        registry.register(_definition("a.setting"))

    assert exc_info.value.setting_id == "a.setting"


def test_register_rejects_non_definition() -> None:
    registry = SettingDefinitionRegistry()
    with pytest.raises(SettingDefinitionError, match="SettingDefinition"):
        registry.register("not a definition")  # type: ignore[arg-type]


def test_get_unknown_setting_raises_typed_error() -> None:
    registry = SettingDefinitionRegistry()
    with pytest.raises(UnknownSettingError, match=r"missing\.setting") as exc_info:
        registry.get("missing.setting")

    assert exc_info.value.setting_id == "missing.setting"


def test_list_is_sorted_by_id() -> None:
    registry = SettingDefinitionRegistry(
        [_definition("c.setting"), _definition("a.setting"), _definition("b.setting")]
    )
    assert [definition.id for definition in registry.list()] == [
        "a.setting",
        "b.setting",
        "c.setting",
    ]


def test_list_filters_by_owner_id() -> None:
    registry = SettingDefinitionRegistry(
        [
            _definition("core.setting", owner_id="cranioz.core"),
            _definition("module.setting", owner_id="professional"),
            _definition("other.setting", owner_id="professional"),
        ]
    )
    assert [definition.id for definition in registry.list(owner_id="professional")] == [
        "module.setting",
        "other.setting",
    ]
    assert registry.list(owner_id="unknown") == ()


@pytest.mark.parametrize("bad_definition", [None, "x", 42, object()])
def test_constructor_rejects_invalid_definitions(bad_definition: Any) -> None:
    with pytest.raises(SettingDefinitionError):
        SettingDefinitionRegistry([bad_definition])
