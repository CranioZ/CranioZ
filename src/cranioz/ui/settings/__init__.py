"""Shared settings view, presentation descriptors, and reusable controls."""

from cranioz.ui.settings.catalog import build_settings_catalog, editable_scope
from cranioz.ui.settings.configuration_view import ConfigurationView
from cranioz.ui.settings.controls import (
    BooleanSettingEditor,
    FloatSettingEditor,
    IntegerSettingEditor,
    SettingEditor,
    SettingField,
    StringListSettingEditor,
    StringSettingEditor,
    create_setting_editor,
    policy_label,
    scope_label,
)
from cranioz.ui.settings.descriptors import (
    SettingsGroupDescriptor,
    SettingsItemDescriptor,
    SettingsPageDescriptor,
    SettingsSectionDescriptor,
    resolve_setting_text,
)
from cranioz.ui.settings.navigation import SettingsNavigation

__all__ = [
    "BooleanSettingEditor",
    "ConfigurationView",
    "FloatSettingEditor",
    "IntegerSettingEditor",
    "SettingEditor",
    "SettingField",
    "SettingsGroupDescriptor",
    "SettingsItemDescriptor",
    "SettingsNavigation",
    "SettingsPageDescriptor",
    "SettingsSectionDescriptor",
    "StringListSettingEditor",
    "StringSettingEditor",
    "build_settings_catalog",
    "create_setting_editor",
    "editable_scope",
    "policy_label",
    "resolve_setting_text",
    "scope_label",
]
