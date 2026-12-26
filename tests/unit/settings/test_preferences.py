"""Tests for built-in configuration definitions."""

from __future__ import annotations

from cranioz.config.schema import (
    ApplicationPolicy,
    ConfigurationScope,
    SettingDataType,
    SettingDefinition,
    SettingOwnerType,
    validate_setting_value,
)
from cranioz.infrastructure.settings.keys import (
    APPEARANCE_THEME_MODE,
    KNOWN_KEYS,
    PROFESSIONAL_UI_COLLAPSED_SECTIONS,
    PROFESSIONAL_UI_LAST_SECTION,
    PROFESSIONAL_UI_NAVIGATION_ORDER,
    PROFESSIONAL_UI_VISIBLE_SECTIONS,
)
from cranioz.settings.preferences import (
    CORE_OWNER_ID,
    PROFESSIONAL_OWNER_ID,
    builtin_setting_definitions,
)


def _by_id() -> dict[str, SettingDefinition]:
    return {definition.id: definition for definition in builtin_setting_definitions()}


def test_builtin_definitions_match_legacy_known_keys() -> None:
    definitions = builtin_setting_definitions()

    assert len(definitions) == 5
    assert {definition.id for definition in definitions} == set(KNOWN_KEYS)


def test_theme_mode_definition_contract() -> None:
    definition = _by_id()[APPEARANCE_THEME_MODE]

    assert definition.owner_id == CORE_OWNER_ID
    assert definition.owner_type is SettingOwnerType.CORE
    assert definition.data_type is SettingDataType.STRING
    assert definition.default == "dark"
    assert definition.allowed_scopes == frozenset({ConfigurationScope.MACHINE})
    assert definition.machine_local is True
    assert definition.application_policy is ApplicationPolicy.PREVIEW

    for mode in ("dark", "light", "system"):
        assert validate_setting_value(definition, mode) is None
    assert validate_setting_value(definition, "purple") is not None
    assert validate_setting_value(definition, "") is not None


def test_professional_last_section_definition_contract() -> None:
    definition = _by_id()[PROFESSIONAL_UI_LAST_SECTION]

    assert definition.owner_id == PROFESSIONAL_OWNER_ID
    assert definition.owner_type is SettingOwnerType.MODULE
    assert definition.data_type is SettingDataType.STRING
    assert definition.default == "professional"
    assert definition.allowed_scopes == frozenset({ConfigurationScope.APPLICATION})
    assert definition.application_policy is ApplicationPolicy.IMMEDIATE
    assert definition.machine_local is False

    assert validate_setting_value(definition, "other_section") is None
    assert validate_setting_value(definition, "") is not None
    assert validate_setting_value(definition, "   ") is not None


def test_professional_list_definitions_contract() -> None:
    definitions = _by_id()
    list_ids = (
        PROFESSIONAL_UI_NAVIGATION_ORDER,
        PROFESSIONAL_UI_COLLAPSED_SECTIONS,
        PROFESSIONAL_UI_VISIBLE_SECTIONS,
    )

    for setting_id in list_ids:
        definition = definitions[setting_id]
        assert definition.owner_id == PROFESSIONAL_OWNER_ID
        assert definition.owner_type is SettingOwnerType.MODULE
        assert definition.data_type is SettingDataType.STRING_LIST
        assert definition.default == []
        assert definition.allowed_scopes == frozenset({ConfigurationScope.APPLICATION})
        assert definition.application_policy is ApplicationPolicy.IMMEDIATE
        assert validate_setting_value(definition, []) is None
        assert validate_setting_value(definition, ["section"]) is None
        assert validate_setting_value(definition, [""]) is not None
        assert validate_setting_value(definition, ["   "]) is not None
        assert validate_setting_value(definition, [1]) is not None


def test_builtin_definitions_are_returned_in_stable_order() -> None:
    first = [definition.id for definition in builtin_setting_definitions()]
    second = [definition.id for definition in builtin_setting_definitions()]
    assert first == second
