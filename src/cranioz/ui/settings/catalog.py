"""Temporary presentation catalog for the Settings window.

The structure mirrors ``configs_and_settings.md`` §6 so the navigation layout
can be validated before the configuration system exists. This catalog owns no
configuration definitions or values and must be replaced by definitions
provided through ``ConfigurationManager`` when that infrastructure is
implemented.
"""

from __future__ import annotations

from cranioz.ui.settings.descriptors import (
    SettingsGroupDescriptor,
    SettingsPageDescriptor,
    SettingsSectionDescriptor,
)


def _section(section_id: str, title: str, description: str) -> SettingsSectionDescriptor:
    return SettingsSectionDescriptor(
        section_id=section_id,
        title_key=f"settings.sections.{section_id}.title",
        title=title,
        subtitle_key=f"settings.sections.{section_id}.description",
        subtitle=description,
    )


def _page(
    page_id: str,
    title: str,
    sections: tuple[SettingsSectionDescriptor, ...] = (),
) -> SettingsPageDescriptor:
    return SettingsPageDescriptor(
        page_id=page_id,
        title_key=f"settings.pages.{page_id}.title",
        title=title,
        sections=sections,
    )


def _processing_page() -> SettingsPageDescriptor:
    return _page(
        "processing",
        "Processing",
        (
            _section(
                "cpu",
                "CPU",
                "Multithreading, maximum threads, and processing parallelism.",
            ),
            _section(
                "gpu",
                "GPU",
                "GPU selection, hardware acceleration, and GPU memory.",
            ),
            _section(
                "memory_limits",
                "Memory & Limits",
                "Memory limits and memory management.",
            ),
            _section(
                "cache",
                "Cache",
                "Cache location, maximum size, and cache management.",
            ),
            _section(
                "background_processing",
                "Background Processing",
                "Concurrent background tasks and task priorities.",
            ),
        ),
    )


def default_settings_catalog() -> tuple[SettingsGroupDescriptor, ...]:
    """Return the English presentation tree for the Settings window."""
    return (
        SettingsGroupDescriptor(
            group_id="application",
            title_key="settings.groups.application.title",
            title="Application",
            pages=(
                _page("general", "General"),
                _page("appearance", "Appearance"),
                _page("interface", "Interface"),
                _page("workspace", "Workspace"),
                _page("accessibility", "Accessibility"),
                _page("language_region", "Language & Region"),
                _page("shortcuts", "Shortcuts"),
                _page("artificial_intelligence", "Artificial Intelligence"),
            ),
        ),
        SettingsGroupDescriptor(
            group_id="medical_visualization",
            title_key="settings.groups.medical_visualization.title",
            title="Medical Data Visualization",
            pages=(
                _page("annotations", "Annotations"),
                _page("dicom_2d", "DICOM 2D"),
                _page("volume_rendering", "Volume Rendering"),
                _page("models_3d", "3D Models"),
                _page("measurements", "Measurements"),
                _page("cephalometric_points", "Cephalometric Points"),
            ),
        ),
        SettingsGroupDescriptor(
            group_id="library",
            title_key="settings.groups.library.title",
            title="Library",
            pages=(
                _page("asset_libraries", "Asset Libraries"),
                _page("installed_packages", "Installed Packages"),
            ),
        ),
        SettingsGroupDescriptor(
            group_id="performance",
            title_key="settings.groups.performance.title",
            title="Performance",
            pages=(_processing_page(),),
        ),
        SettingsGroupDescriptor(
            group_id="modules",
            title_key="settings.groups.modules.title",
            title="Modules",
            pages=(
                _page("module_management", "Module Management"),
                _page("module_settings", "Module Settings"),
            ),
        ),
        SettingsGroupDescriptor(
            group_id="external_resources",
            title_key="settings.groups.external_resources.title",
            title="External Resources",
            pages=(
                _page("extensions", "Extensions"),
                _page("integrations", "Integrations"),
            ),
        ),
    )
