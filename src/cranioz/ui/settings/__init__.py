"""Shared settings view and presentation descriptors."""

from cranioz.ui.settings.catalog import default_settings_catalog
from cranioz.ui.settings.configuration_view import ConfigurationView
from cranioz.ui.settings.descriptors import (
    SettingsGroupDescriptor,
    SettingsPageDescriptor,
    SettingsSectionDescriptor,
)
from cranioz.ui.settings.navigation import SettingsNavigation

__all__ = [
    "ConfigurationView",
    "SettingsGroupDescriptor",
    "SettingsNavigation",
    "SettingsPageDescriptor",
    "SettingsSectionDescriptor",
    "default_settings_catalog",
]
