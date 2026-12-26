"""Tests for definition-driven settings presentation catalog."""

from __future__ import annotations

from cranioz.application.configuration.context import ConfigurationContext
from cranioz.config.schema import (
    ApplicationPolicy,
    ConfigurationScope,
    SettingDataType,
    SettingDefinition,
    SettingOwnerType,
)
from cranioz.settings.preferences import (
    PROFESSIONAL_LAST_SECTION_SETTING_ID,
    THEME_MODE_SETTING_ID,
    builtin_setting_definitions,
)
from cranioz.ui.settings.catalog import build_settings_catalog, editable_scope


def _context(
    *,
    project_id: str | None = None,
    study_id: str | None = None,
) -> ConfigurationContext:
    return ConfigurationContext(
        application_id="cranioz",
        project_id=project_id,
        study_id=study_id,
    )


def _definition(
    setting_id: str,
    *,
    scopes: frozenset[ConfigurationScope],
    machine_local: bool = False,
    owner_type: SettingOwnerType = SettingOwnerType.CORE,
    metadata: dict[str, object] | None = None,
) -> SettingDefinition:
    return SettingDefinition(
        id=setting_id,
        owner_id="test.owner",
        owner_type=owner_type,
        data_type=SettingDataType.STRING,
        default="value",
        allowed_scopes=scopes,
        application_policy=ApplicationPolicy.DEFERRED,
        machine_local=machine_local,
        metadata=metadata or {},
    )


def test_builtin_catalog_derives_groups_pages_sections_and_items() -> None:
    groups = build_settings_catalog(
        builtin_setting_definitions(),
        context=_context(),
    )

    assert [group.group_id for group in groups] == ["application", "modules"]
    assert [group.title for group in groups] == ["Application", "Modules"]

    appearance = groups[0].pages[0]
    assert appearance.page_id == "appearance"
    assert appearance.title == "Appearance"
    assert appearance.description == "Application appearance preferences."
    assert [section.title for section in appearance.sections] == ["Theme"]
    theme_item = appearance.sections[0].items[0]
    assert theme_item.setting_id == THEME_MODE_SETTING_ID
    assert theme_item.title == "Color Theme"
    assert "dark" in theme_item.keywords
    assert theme_item.choices == ("dark", "light", "system")

    module_page = groups[1].pages[0]
    assert module_page.page_id == "module_settings"
    section = module_page.sections[0]
    assert section.section_id == "professional_editor"
    assert next(item.setting_id for item in section.items) == (PROFESSIONAL_LAST_SECTION_SETTING_ID)
    assert [item.title for item in section.items] == [
        "Last Section",
        "Navigation Order",
        "Collapsed Sections",
        "Visible Sections",
    ]


def test_definitions_without_ui_metadata_use_owner_type_fallbacks() -> None:
    definition = _definition(
        "core.sample",
        scopes=frozenset({ConfigurationScope.APPLICATION}),
        metadata={"ui": {"section_id": "sample_section"}},
    )

    groups = build_settings_catalog((definition,), context=_context())

    assert [group.group_id for group in groups] == ["application"]
    page = groups[0].pages[0]
    assert page.page_id == "general"
    assert page.title == "General"
    section = page.sections[0]
    assert section.section_id == "sample_section"
    assert section.title == "Sample Section"
    assert section.items[0].title == "Sample"


def test_editable_scope_prefers_most_specific_context() -> None:
    definition = _definition(
        "core.scoped",
        scopes=frozenset(
            {
                ConfigurationScope.APPLICATION,
                ConfigurationScope.PROJECT,
                ConfigurationScope.STUDY,
            }
        ),
    )

    assert editable_scope(definition, _context()) is ConfigurationScope.APPLICATION
    assert editable_scope(definition, _context(project_id="p1")) is ConfigurationScope.PROJECT
    assert (
        editable_scope(definition, _context(project_id="p1", study_id="s1"))
        is ConfigurationScope.STUDY
    )


def test_machine_local_scope_always_selects_machine() -> None:
    definition = _definition(
        "core.machine",
        scopes=frozenset({ConfigurationScope.MACHINE}),
        machine_local=True,
    )

    assert editable_scope(definition, _context()) is ConfigurationScope.MACHINE
    assert (
        editable_scope(definition, _context(project_id="p1", study_id="s1"))
        is ConfigurationScope.MACHINE
    )


def test_context_without_required_ids_excludes_definition() -> None:
    definition = _definition(
        "core.project_only",
        scopes=frozenset({ConfigurationScope.PROJECT}),
    )

    assert editable_scope(definition, _context()) is None
    groups = build_settings_catalog((definition,), context=_context())
    assert groups == ()


def test_catalog_groups_and_pages_are_sorted_by_order_then_id() -> None:
    first = _definition(
        "core.second",
        scopes=frozenset({ConfigurationScope.APPLICATION}),
        metadata={
            "ui": {
                "group_id": "beta",
                "group_order": 20,
                "page_id": "page_b",
                "page_order": 10,
                "section_id": "section_a",
                "section_title": "Section A",
                "title": "Second",
                "order": 20,
            }
        },
    )
    second = _definition(
        "core.first",
        scopes=frozenset({ConfigurationScope.APPLICATION}),
        metadata={
            "ui": {
                "group_id": "alpha",
                "group_order": 10,
                "page_id": "page_a",
                "page_order": 10,
                "section_id": "section_b",
                "section_title": "Section B",
                "title": "First",
                "order": 10,
            }
        },
    )

    groups = build_settings_catalog((first, second), context=_context())

    assert [group.group_id for group in groups] == ["alpha", "beta"]
    assert groups[0].pages[0].sections[0].items[0].setting_id == "core.first"
