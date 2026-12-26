"""Unit tests for ConfigurationView."""

from __future__ import annotations

from PySide6.QtWidgets import QLabel, QSplitter, QToolButton, QWidget

from cranioz.ui.settings import (
    ConfigurationView,
    SettingsGroupDescriptor,
    SettingsNavigation,
    SettingsPageDescriptor,
    default_settings_catalog,
)
from cranioz.ui.widgets.lists import DragHandle
from cranioz.ui.widgets.sections import CollapsibleSection


def _make_view(qtbot, icon_provider, groups=None) -> ConfigurationView:
    view = ConfigurationView(icon_provider=icon_provider, groups=groups)
    qtbot.addWidget(view)
    return view


def test_default_view_selects_first_page_and_shows_placeholder(qtbot, icon_provider) -> None:
    view = _make_view(qtbot, icon_provider)
    view.show()

    assert view.current_page_id() == "general"
    title = view.findChild(QLabel, "cranioz.settings.page_title")
    placeholder = view.findChild(QLabel, "cranioz.settings.page_placeholder")
    assert title is not None
    assert placeholder is not None
    assert title.text() == "General"
    assert placeholder.isHidden() is False
    sections_host = view.findChild(QWidget, "cranioz.settings.sections")
    assert sections_host is not None
    assert sections_host.isHidden() is True


def test_processing_page_builds_collapsible_sections(qtbot, icon_provider) -> None:
    view = _make_view(qtbot, icon_provider)
    view.show()
    view.select_page("processing")

    assert view.current_page_id() == "processing"
    title = view.findChild(QLabel, "cranioz.settings.page_title")
    placeholder = view.findChild(QLabel, "cranioz.settings.page_placeholder")
    assert title is not None
    assert placeholder is not None
    assert title.text() == "Processing"
    assert placeholder.isHidden() is True

    sections = view.findChildren(CollapsibleSection)
    assert [section.title for section in sections] == [
        "CPU",
        "GPU",
        "Memory & Limits",
        "Cache",
        "Background Processing",
    ]
    assert sections[0].expanded is True
    assert all(section.expanded is False for section in sections[1:])
    assert all(section.subtitle for section in sections)
    assert sections[0].subtitle == "Multithreading, maximum threads, and processing parallelism."

    for section in sections:
        assert section.draggable is False
        handle = section.findChild(DragHandle)
        assert handle is None or handle.isHidden() is True
        other_buttons = [
            button
            for button in section.findChildren(QToolButton)
            if not isinstance(button, DragHandle)
        ]
        assert other_buttons == []


def test_switching_pages_emits_signal_and_clears_old_sections(qtbot, icon_provider) -> None:
    view = _make_view(qtbot, icon_provider)
    changed: list[str] = []
    view.page_changed.connect(changed.append)

    view.select_page("processing")
    view.select_page("general")

    assert changed == ["processing", "general"]
    assert view.current_page_id() == "general"
    assert view.findChildren(CollapsibleSection) == []
    placeholder = view.findChild(QLabel, "cranioz.settings.page_placeholder")
    assert placeholder is not None
    assert placeholder.isHidden() is False


def test_splitter_navigation_constraints(qtbot, icon_provider) -> None:
    view = _make_view(qtbot, icon_provider)
    view.resize(900, 600)
    view.show()
    navigation = view.findChild(SettingsNavigation)
    assert navigation is not None
    assert navigation.minimumWidth() == 180
    assert navigation.maximumWidth() == 320
    splitter = view.findChild(QSplitter, "cranioz.settings.splitter")
    assert splitter is not None
    assert splitter.count() == 2
    assert splitter.widget(0) is navigation
    qtbot.waitUntil(lambda: 180 <= splitter.sizes()[0] <= 320, timeout=1000)
    sizes = splitter.sizes()
    assert sizes[1] > sizes[0]


def test_set_catalog_replaces_navigation(qtbot, icon_provider) -> None:
    groups = (
        SettingsGroupDescriptor(
            group_id="only",
            title_key="",
            title="Only",
            pages=(
                SettingsPageDescriptor(
                    page_id="single",
                    title_key="",
                    title="Single",
                ),
            ),
        ),
    )
    view = _make_view(qtbot, icon_provider, groups=groups)
    view.show()
    assert view.current_page_id() == "single"
    title = view.findChild(QLabel, "cranioz.settings.page_title")
    assert title is not None
    assert title.text() == "Single"

    view.set_catalog(default_settings_catalog())
    assert view.current_page_id() == "general"
    assert title.text() == "General"


def test_retranslate_preserves_page_and_section_expansion(qtbot, icon_provider) -> None:
    view = _make_view(qtbot, icon_provider)
    view.show()
    view.select_page("processing")
    cpu = view.findChild(CollapsibleSection, "cranioz.settings.section.cpu")
    gpu = view.findChild(CollapsibleSection, "cranioz.settings.section.gpu")
    assert cpu is not None
    assert gpu is not None
    cpu.toggle()
    assert cpu.expanded is False

    view.retranslate_ui()

    assert view.current_page_id() == "processing"
    updated_cpu = view.findChild(CollapsibleSection, "cranioz.settings.section.cpu")
    updated_gpu = view.findChild(CollapsibleSection, "cranioz.settings.section.gpu")
    assert updated_cpu is not None
    assert updated_gpu is not None
    assert updated_cpu.expanded is False
    assert updated_gpu.expanded is False
    assert updated_cpu.title == "CPU"
