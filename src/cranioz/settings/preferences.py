"""Built-in application setting definitions.

These definitions describe the settings that originated in the legacy
flat ``settings.json`` document. ``infrastructure.settings.legacy_migration``
imports them once into owner-scoped configuration documents, and the
running application consumes them through ``ConfigurationManager``.
"""

from __future__ import annotations

from typing import Any

from cranioz.config.schema import (
    ApplicationPolicy,
    ConfigurationScope,
    SettingDataType,
    SettingDefinition,
    SettingOwnerType,
)

CORE_OWNER_ID = "cranioz.core"
PROFESSIONAL_OWNER_ID = "professional"
THEME_MODE_SETTING_ID = "appearance.theme_mode"
PROFESSIONAL_LAST_SECTION_SETTING_ID = "professional.ui.last_section"
PROFESSIONAL_NAVIGATION_ORDER_SETTING_ID = "professional.ui.navigation_order"
PROFESSIONAL_COLLAPSED_SECTIONS_SETTING_ID = "professional.ui.collapsed_sections"
PROFESSIONAL_VISIBLE_SECTIONS_SETTING_ID = "professional.ui.visible_sections"

_THEME_MODES = frozenset({"dark", "light", "system"})


def _validate_theme_mode(value: Any) -> str | None:
    if value not in _THEME_MODES:
        allowed = ", ".join(sorted(_THEME_MODES))
        return f"expected one of: {allowed}"
    return None


def _validate_non_empty_string(value: Any) -> str | None:
    if isinstance(value, str) and not value.strip():
        return "must not be empty or whitespace"
    return None


def _validate_non_empty_string_list(value: Any) -> str | None:
    if isinstance(value, list) and any(not item.strip() for item in value):
        return "items must not be empty or whitespace"
    return None


def builtin_setting_definitions() -> tuple[SettingDefinition, ...]:
    """Return the initial built-in configuration definitions.

    Returns:
        Definitions for the five existing keys: machine-local appearance
        theme and the Professional editor UI layout settings.
    """
    return (
        SettingDefinition(
            id=THEME_MODE_SETTING_ID,
            owner_id=CORE_OWNER_ID,
            owner_type=SettingOwnerType.CORE,
            data_type=SettingDataType.STRING,
            default="dark",
            allowed_scopes=frozenset({ConfigurationScope.MACHINE}),
            validation=_validate_theme_mode,
            application_policy=ApplicationPolicy.PREVIEW,
            machine_local=True,
        ),
        SettingDefinition(
            id=PROFESSIONAL_LAST_SECTION_SETTING_ID,
            owner_id=PROFESSIONAL_OWNER_ID,
            owner_type=SettingOwnerType.MODULE,
            data_type=SettingDataType.STRING,
            default="professional",
            allowed_scopes=frozenset({ConfigurationScope.APPLICATION}),
            validation=_validate_non_empty_string,
            application_policy=ApplicationPolicy.IMMEDIATE,
        ),
        SettingDefinition(
            id=PROFESSIONAL_NAVIGATION_ORDER_SETTING_ID,
            owner_id=PROFESSIONAL_OWNER_ID,
            owner_type=SettingOwnerType.MODULE,
            data_type=SettingDataType.STRING_LIST,
            default=[],
            allowed_scopes=frozenset({ConfigurationScope.APPLICATION}),
            validation=_validate_non_empty_string_list,
            application_policy=ApplicationPolicy.IMMEDIATE,
        ),
        SettingDefinition(
            id=PROFESSIONAL_COLLAPSED_SECTIONS_SETTING_ID,
            owner_id=PROFESSIONAL_OWNER_ID,
            owner_type=SettingOwnerType.MODULE,
            data_type=SettingDataType.STRING_LIST,
            default=[],
            allowed_scopes=frozenset({ConfigurationScope.APPLICATION}),
            validation=_validate_non_empty_string_list,
            application_policy=ApplicationPolicy.IMMEDIATE,
        ),
        SettingDefinition(
            id=PROFESSIONAL_VISIBLE_SECTIONS_SETTING_ID,
            owner_id=PROFESSIONAL_OWNER_ID,
            owner_type=SettingOwnerType.MODULE,
            data_type=SettingDataType.STRING_LIST,
            default=[],
            allowed_scopes=frozenset({ConfigurationScope.APPLICATION}),
            validation=_validate_non_empty_string_list,
            application_policy=ApplicationPolicy.IMMEDIATE,
        ),
    )


__all__ = [
    "CORE_OWNER_ID",
    "PROFESSIONAL_COLLAPSED_SECTIONS_SETTING_ID",
    "PROFESSIONAL_LAST_SECTION_SETTING_ID",
    "PROFESSIONAL_NAVIGATION_ORDER_SETTING_ID",
    "PROFESSIONAL_OWNER_ID",
    "PROFESSIONAL_VISIBLE_SECTIONS_SETTING_ID",
    "THEME_MODE_SETTING_ID",
    "builtin_setting_definitions",
]
