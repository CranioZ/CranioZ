"""Built-in application setting definitions.

These definitions describe the settings that originated in the legacy
flat ``settings.json`` document. ``infrastructure.settings.legacy_migration``
imports them once into owner-scoped configuration documents, and the
running application consumes them through ``ConfigurationManager``.

Each definition also carries presentation hints in its ``metadata["ui"]``
mapping (navigation group/page/section, labels, descriptions, keywords,
ordering, and control choices). The Settings view derives its catalog from
these hints; the hints contain no configuration values or rules.
"""

from __future__ import annotations

from collections.abc import Mapping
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


def _ui(**values: Any) -> Mapping[str, Any]:
    return {"ui": dict(values)}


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
            metadata=_ui(
                group_id="application",
                group_order=10,
                page_id="appearance",
                page_title="Appearance",
                page_description="Application appearance preferences.",
                page_order=10,
                section_id="theme",
                section_title="Theme",
                section_description="Color theme selection for the application interface.",
                section_order=10,
                title="Color Theme",
                description="Choose whether CranioZ uses the dark, light, or system theme.",
                keywords=("theme", "dark", "light", "system", "color", "appearance"),
                order=10,
                choices=("dark", "light", "system"),
            ),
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
            metadata=_ui(
                group_id="modules",
                group_order=50,
                page_id="module_settings",
                page_title="Module Settings",
                page_description="Settings owned by built-in and installed modules.",
                page_order=10,
                section_id="professional_editor",
                section_title="Professional Editor",
                section_description="Professional editor navigation and section layout.",
                section_order=10,
                title="Last Section",
                description="Section shown when the Professional editor opens.",
                keywords=("professional", "editor", "section", "navigation", "layout"),
                order=10,
            ),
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
            metadata=_ui(
                group_id="modules",
                group_order=50,
                page_id="module_settings",
                page_title="Module Settings",
                page_description="Settings owned by built-in and installed modules.",
                page_order=10,
                section_id="professional_editor",
                section_title="Professional Editor",
                section_description="Professional editor navigation and section layout.",
                section_order=10,
                title="Navigation Order",
                description="Order of sections in the Professional editor navigation.",
                keywords=("professional", "editor", "navigation", "order"),
                order=20,
            ),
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
            metadata=_ui(
                group_id="modules",
                group_order=50,
                page_id="module_settings",
                page_title="Module Settings",
                page_description="Settings owned by built-in and installed modules.",
                page_order=10,
                section_id="professional_editor",
                section_title="Professional Editor",
                section_description="Professional editor navigation and section layout.",
                section_order=10,
                title="Collapsed Sections",
                description="Sections collapsed by default in the Professional editor.",
                keywords=("professional", "editor", "collapsed", "sections"),
                order=30,
            ),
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
            metadata=_ui(
                group_id="modules",
                group_order=50,
                page_id="module_settings",
                page_title="Module Settings",
                page_description="Settings owned by built-in and installed modules.",
                page_order=10,
                section_id="professional_editor",
                section_title="Professional Editor",
                section_description="Professional editor navigation and section layout.",
                section_order=10,
                title="Visible Sections",
                description="Sections visible by default in the Professional editor.",
                keywords=("professional", "editor", "visible", "sections"),
                order=40,
            ),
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
