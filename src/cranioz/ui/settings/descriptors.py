"""Presentation-only descriptors for the Settings window.

Descriptors describe navigation structure and display metadata only. They do
not carry configuration values, scopes, validation rules, or persistence
policy; those belong to the configuration infrastructure and are retrieved
through ``ConfigurationManager``.
"""

from __future__ import annotations

from dataclasses import dataclass

from cranioz.infrastructure.i18n import tr


def resolve_setting_text(key: str | None, source: str | None) -> str:
    """Resolve a descriptor text field through the translation service."""
    if not source:
        return ""
    if not key:
        return source
    return tr(key, source)


@dataclass(frozen=True)
class SettingsItemDescriptor:
    """Display metadata for one editable setting inside a section."""

    setting_id: str
    title_key: str
    title: str
    description_key: str | None = None
    description: str | None = None
    keywords: tuple[str, ...] = ()
    order: int = 0
    choices: tuple[str, ...] = ()
    minimum: float | None = None
    maximum: float | None = None
    decimals: int | None = None


@dataclass(frozen=True)
class SettingsSectionDescriptor:
    """Display metadata for one expandable settings section card."""

    section_id: str
    title_key: str
    title: str
    subtitle_key: str | None = None
    subtitle: str | None = None
    items: tuple[SettingsItemDescriptor, ...] = ()
    order: int = 0


@dataclass(frozen=True)
class SettingsPageDescriptor:
    """Display metadata for one settings page."""

    page_id: str
    title_key: str
    title: str
    sections: tuple[SettingsSectionDescriptor, ...] = ()
    description_key: str | None = None
    description: str | None = None
    order: int = 0


@dataclass(frozen=True)
class SettingsGroupDescriptor:
    """Display metadata for one collapsible navigation group."""

    group_id: str
    title_key: str
    title: str
    pages: tuple[SettingsPageDescriptor, ...]
    order: int = 0
