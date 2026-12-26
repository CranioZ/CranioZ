"""Definition-driven presentation catalog for the Settings window.

The catalog is built from setting definitions registered in
``ConfigurationManager``. Each definition may carry optional presentation
hints under the ``"ui"`` metadata mapping; when absent, deterministic
fallbacks group the definition by owner type. This module owns no
configuration values, resolution rules, or persistence.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from cranioz.application.configuration.context import ConfigurationContext
from cranioz.config.schema import (
    ConfigurationScope,
    SettingDefinition,
    SettingOwnerType,
)
from cranioz.ui.settings.descriptors import (
    SettingsGroupDescriptor,
    SettingsItemDescriptor,
    SettingsPageDescriptor,
    SettingsSectionDescriptor,
)

_UI_METADATA_KEY = "ui"

_GROUP_ORDER = {
    "application": 10,
    "medical_visualization": 20,
    "library": 30,
    "performance": 40,
    "modules": 50,
    "external_resources": 60,
}

_FALLBACK_GROUP = {
    SettingOwnerType.CORE: ("application", "Application"),
    SettingOwnerType.MODULE: ("modules", "Modules"),
    SettingOwnerType.EXTENSION: ("external_resources", "External Resources"),
}

_FALLBACK_PAGE = {
    SettingOwnerType.CORE: "general",
    SettingOwnerType.MODULE: "module_settings",
    SettingOwnerType.EXTENSION: "extensions",
}

_FALLBACK_PAGE_TITLES = {
    "appearance": "Appearance",
    "general": "General",
    "module_settings": "Module Settings",
    "extensions": "Extensions",
}


def editable_scope(
    definition: SettingDefinition,
    context: ConfigurationContext,
) -> ConfigurationScope | None:
    """Return the UI-editable persistence scope for a definition.

    Machine-local definitions are restricted to ``MACHINE``. Other
    definitions select the most specific scope allowed by both the
    definition and the supplied context. Returns ``None`` when the
    definition cannot be edited in the supplied context.
    """
    if definition.machine_local:
        if ConfigurationScope.MACHINE in definition.allowed_scopes:
            return ConfigurationScope.MACHINE
        return None
    if (
        context.study_id is not None
        and context.project_id is not None
        and ConfigurationScope.STUDY in definition.allowed_scopes
    ):
        return ConfigurationScope.STUDY
    if context.project_id is not None and ConfigurationScope.PROJECT in definition.allowed_scopes:
        return ConfigurationScope.PROJECT
    if ConfigurationScope.APPLICATION in definition.allowed_scopes:
        return ConfigurationScope.APPLICATION
    return None


def build_settings_catalog(
    definitions: Iterable[SettingDefinition],
    *,
    context: ConfigurationContext,
) -> tuple[SettingsGroupDescriptor, ...]:
    """Derive the navigation catalog from registered definitions.

    Only definitions editable in ``context`` are included. Groups, pages,
    sections, and items are ordered deterministically by their declared
    order and then by identifier.
    """
    groups: dict[str, _GroupBuilder] = {}
    for definition in definitions:
        if editable_scope(definition, context) is None:
            continue
        ui = _ui_metadata(definition)
        group_id, group_title, group_order = _group_fields(definition, ui)
        page_id, page_title, page_order = _page_fields(definition, ui)
        section_id, section_title, section_order = _section_fields(definition, ui)
        item = _item_descriptor(definition, ui)
        group = groups.setdefault(
            group_id,
            _GroupBuilder(group_id, group_title, group_order),
        )
        page = group.pages.setdefault(
            page_id,
            _PageBuilder(page_id, page_title, page_order, ui),
        )
        section = page.sections.setdefault(
            section_id,
            _SectionBuilder(section_id, section_title, section_order, ui),
        )
        section.items.append(item)

    return tuple(
        group.build() for group in sorted(groups.values(), key=lambda item: (item.order, item.id))
    )


class _GroupBuilder:
    def __init__(self, group_id: str, title: str, order: int) -> None:
        self.id = group_id
        self.title = title
        self.order = order
        self.pages: dict[str, _PageBuilder] = {}

    def build(self) -> SettingsGroupDescriptor:
        return SettingsGroupDescriptor(
            group_id=self.id,
            title_key=f"settings.groups.{self.id}.title",
            title=self.title,
            order=self.order,
            pages=tuple(
                page.build()
                for page in sorted(
                    self.pages.values(),
                    key=lambda item: (item.order, item.id),
                )
            ),
        )


class _PageBuilder:
    def __init__(
        self,
        page_id: str,
        title: str,
        order: int,
        ui: Mapping[str, Any],
    ) -> None:
        self.id = page_id
        self.title = title
        self.order = order
        self.description = _text(ui.get("page_description"))
        self.sections: dict[str, _SectionBuilder] = {}

    def build(self) -> SettingsPageDescriptor:
        return SettingsPageDescriptor(
            page_id=self.id,
            title_key=f"settings.pages.{self.id}.title",
            title=self.title,
            description_key=(f"settings.pages.{self.id}.description" if self.description else None),
            description=self.description or None,
            order=self.order,
            sections=tuple(
                section.build()
                for section in sorted(
                    self.sections.values(),
                    key=lambda item: (item.order, item.id),
                )
            ),
        )


class _SectionBuilder:
    def __init__(
        self,
        section_id: str,
        title: str,
        order: int,
        ui: Mapping[str, Any],
    ) -> None:
        self.id = section_id
        self.title = title
        self.order = order
        self.subtitle = _text(ui.get("section_description"))
        self.items: list[SettingsItemDescriptor] = []

    def build(self) -> SettingsSectionDescriptor:
        return SettingsSectionDescriptor(
            section_id=self.id,
            title_key=f"settings.sections.{self.id}.title",
            title=self.title,
            subtitle_key=(f"settings.sections.{self.id}.description" if self.subtitle else None),
            subtitle=self.subtitle or None,
            order=self.order,
            items=tuple(sorted(self.items, key=lambda item: (item.order, item.setting_id))),
        )


def _ui_metadata(definition: SettingDefinition) -> Mapping[str, Any]:
    raw = definition.metadata.get(_UI_METADATA_KEY)
    if isinstance(raw, Mapping):
        return raw
    return {}


def _group_fields(
    definition: SettingDefinition,
    ui: Mapping[str, Any],
) -> tuple[str, str, int]:
    fallback_id, fallback_title = _FALLBACK_GROUP[definition.owner_type]
    group_id = _node_id(_text(ui.get("group_id")) or fallback_id)
    title = _text(ui.get("group_title")) or fallback_title
    order = _int_or(ui.get("group_order"), _GROUP_ORDER.get(group_id, 100))
    return group_id, title, order


def _page_fields(
    definition: SettingDefinition,
    ui: Mapping[str, Any],
) -> tuple[str, str, int]:
    fallback_id = _FALLBACK_PAGE[definition.owner_type]
    page_id = _node_id(_text(ui.get("page_id")) or fallback_id)
    title = _text(ui.get("page_title")) or _FALLBACK_PAGE_TITLES.get(page_id) or _humanize(page_id)
    order = _int_or(ui.get("page_order"), 100)
    return page_id, title, order


def _section_fields(
    definition: SettingDefinition,
    ui: Mapping[str, Any],
) -> tuple[str, str, int]:
    fallback_id = _node_id(definition.owner_id)
    section_id = _node_id(_text(ui.get("section_id")) or fallback_id)
    title = _text(ui.get("section_title")) or _humanize(section_id)
    order = _int_or(ui.get("section_order"), 100)
    return section_id, title, order


def _item_descriptor(
    definition: SettingDefinition,
    ui: Mapping[str, Any],
) -> SettingsItemDescriptor:
    setting_id = definition.id
    title = _text(ui.get("title")) or _humanize(setting_id.rsplit(".", 1)[-1])
    description = _text(ui.get("description"))
    keywords = ui.get("keywords")
    keyword_tuple = (
        tuple(str(keyword) for keyword in keywords if str(keyword).strip())
        if isinstance(keywords, (list, tuple))
        else ()
    )
    choices = ui.get("choices")
    choice_tuple = (
        tuple(str(choice) for choice in choices if str(choice).strip())
        if isinstance(choices, (list, tuple))
        else ()
    )
    return SettingsItemDescriptor(
        setting_id=setting_id,
        title_key=f"settings.items.{setting_id}.title",
        title=title,
        description_key=(f"settings.items.{setting_id}.description" if description else None),
        description=description or None,
        keywords=keyword_tuple,
        order=_int_or(ui.get("order"), 100),
        choices=choice_tuple,
        minimum=_float_or_none(ui.get("minimum")),
        maximum=_float_or_none(ui.get("maximum")),
        decimals=_int_or_none(ui.get("decimals")),
    )


def _node_id(value: str) -> str:
    cleaned = "".join(
        character if character.isalnum() or character in {"_", "-"} else "_"
        for character in value.strip()
    )
    return cleaned or "default"


def _text(value: object) -> str:
    return value.strip() if isinstance(value, str) else ""


def _humanize(identifier: str) -> str:
    words = identifier.replace("-", "_").split("_")
    return " ".join(word.capitalize() for word in words if word)


def _int_or(value: object, fallback: int) -> int:
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    return fallback


def _int_or_none(value: object) -> int | None:
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    return None


def _float_or_none(value: object) -> float | None:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    return None
