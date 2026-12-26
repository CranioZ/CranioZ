"""Unit tests for ConfigurationView."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QComboBox,
    QLabel,
    QLineEdit,
    QPushButton,
    QSplitter,
    QToolButton,
    QWidget,
)
from tests.conftest import make_configuration_manager

from cranioz.settings.preferences import (
    PROFESSIONAL_LAST_SECTION_SETTING_ID,
    THEME_MODE_SETTING_ID,
)
from cranioz.ui.settings import (
    ConfigurationView,
    SettingField,
    SettingsNavigation,
    build_settings_catalog,
)
from cranioz.ui.widgets.advanced.search_field import SearchField
from cranioz.ui.widgets.lists import DragHandle
from cranioz.ui.widgets.sections import CollapsibleSection


def _make_view(
    qtbot,
    icon_provider,
    *,
    manager=None,
    context=None,
    groups=None,
) -> tuple[ConfigurationView, object, object]:
    if manager is None:
        manager, context, _ = make_configuration_manager()
    assert context is not None
    view = ConfigurationView(
        icon_provider=icon_provider,
        configuration_manager=manager,
        configuration_context=context,
        groups=groups,
    )
    qtbot.addWidget(view)
    return view, manager, context


def _fields_by_id(view: ConfigurationView) -> dict[str, SettingField]:
    return {field.setting_id: field for field in view.findChildren(SettingField)}


def test_default_view_selects_first_page_and_renders_fields(qtbot, icon_provider) -> None:
    view, _, _ = _make_view(qtbot, icon_provider)
    view.show()

    assert view.current_page_id() == "appearance"
    title = view.findChild(QLabel, "cranioz.settings.page_title")
    placeholder = view.findChild(QLabel, "cranioz.settings.page_placeholder")
    assert title is not None
    assert placeholder is not None
    assert title.text() == "Appearance"
    assert placeholder.isHidden() is True
    sections_host = view.findChild(QWidget, "cranioz.settings.sections")
    assert sections_host is not None
    assert sections_host.isHidden() is False

    fields = _fields_by_id(view)
    assert set(fields) == {THEME_MODE_SETTING_ID}
    assert fields[THEME_MODE_SETTING_ID].value() == "dark"


def test_sections_are_collapsible_cards_without_drag_or_menus(qtbot, icon_provider) -> None:
    view, _, _ = _make_view(qtbot, icon_provider)
    view.show()

    sections = view.findChildren(CollapsibleSection)
    assert [section.title for section in sections] == ["Theme"]
    assert sections[0].expanded is True
    assert sections[0].subtitle == "Color theme selection for the application interface."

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
    view, _, _ = _make_view(qtbot, icon_provider)
    changed: list[str] = []
    view.page_changed.connect(changed.append)

    view.select_page("module_settings")
    view.select_page("appearance")

    assert changed == ["module_settings", "appearance"]
    assert view.current_page_id() == "appearance"
    sections = view.findChildren(CollapsibleSection)
    assert [section.title for section in sections] == ["Theme"]


def test_module_settings_page_renders_all_professional_fields(qtbot, icon_provider) -> None:
    view, _, _ = _make_view(qtbot, icon_provider)
    view.show()
    view.select_page("module_settings")

    sections = view.findChildren(CollapsibleSection)
    assert [section.title for section in sections] == ["Professional Editor"]
    fields = _fields_by_id(view)
    assert set(fields) == {
        "professional.ui.last_section",
        "professional.ui.navigation_order",
        "professional.ui.collapsed_sections",
        "professional.ui.visible_sections",
    }


def test_splitter_navigation_constraints(qtbot, icon_provider) -> None:
    view, _, _ = _make_view(qtbot, icon_provider)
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
    manager, context, _ = make_configuration_manager()
    groups = build_settings_catalog(manager.list_definitions(), context=context)
    view, _, _ = _make_view(
        qtbot,
        icon_provider,
        manager=manager,
        context=context,
        groups=groups,
    )
    view.show()
    assert view.current_page_id() == "appearance"
    title = view.findChild(QLabel, "cranioz.settings.page_title")
    assert title is not None
    assert title.text() == "Appearance"

    view.set_catalog(())
    assert view.current_page_id() is None

    view.set_catalog(groups)
    assert view.current_page_id() == "appearance"
    assert title.text() == "Appearance"


def test_retranslate_preserves_page_and_section_expansion(qtbot, icon_provider) -> None:
    view, _, _ = _make_view(qtbot, icon_provider)
    view.show()
    view.select_page("module_settings")
    section = view.findChild(
        CollapsibleSection,
        "cranioz.settings.section.professional_editor",
    )
    assert section is not None
    section.toggle()
    assert section.expanded is False

    view.retranslate_ui()

    assert view.current_page_id() == "module_settings"
    updated = view.findChild(
        CollapsibleSection,
        "cranioz.settings.section.professional_editor",
    )
    assert updated is not None
    assert updated.expanded is False
    assert updated.title == "Professional Editor"


def test_preview_edit_marks_dirty_and_discard_reverts(qtbot, icon_provider) -> None:
    view, manager, context = _make_view(qtbot, icon_provider)
    view.show()
    field = _fields_by_id(view)[THEME_MODE_SETTING_ID]
    combo = field.editor.findChild(QComboBox)
    assert combo is not None
    pending_events: list[bool] = []
    view.pending_changed.connect(pending_events.append)

    combo.setCurrentIndex(combo.findData("light"))

    assert manager.resolve(THEME_MODE_SETTING_ID, context=context).value == "light"
    assert view.has_pending_changes() is True
    assert field.is_dirty is True
    assert pending_events[-1] is True
    section = view.findChild(CollapsibleSection, "cranioz.settings.section.theme")
    assert section is not None
    assert section.status == "1 modified"
    page_button = view.findChild(QPushButton, "cranioz.settings.nav_page.appearance")
    assert page_button is not None
    assert page_button.property("has_pending") is True

    manager.discard_pending(context)
    view.refresh_values()

    assert field.value() == "dark"
    assert field.is_dirty is False
    assert view.has_pending_changes() is False
    assert section.status == ""


def test_invalid_edit_shows_error_and_auto_expands_section(qtbot, icon_provider) -> None:
    view, _, _ = _make_view(qtbot, icon_provider)
    view.show()
    view.select_page("module_settings")
    section = view.findChild(
        CollapsibleSection,
        "cranioz.settings.section.professional_editor",
    )
    assert section is not None
    section.toggle()
    assert section.expanded is False

    field = _fields_by_id(view)[PROFESSIONAL_LAST_SECTION_SETTING_ID]
    line_edit = field.editor.findChild(QLineEdit)
    assert line_edit is not None
    line_edit.setText("")

    assert field.has_error() is True
    assert field.error_text == "must not be empty or whitespace"
    assert view.has_errors() is True
    assert field.is_dirty is True
    assert section.expanded is True
    assert section.status == "1 invalid"
    assert section.header_widget.findChild(QLabel, "CraniozCollapsibleSectionStatus") is not None
    page_button = view.findChild(QPushButton, "cranioz.settings.nav_page.module_settings")
    assert page_button is not None
    assert page_button.property("has_error") is True

    line_edit.setText("valid.section")

    assert field.has_error() is False
    assert view.has_errors() is False
    assert field.is_dirty is False
    assert section.status == ""


def test_immediate_edit_persists_without_pending_change(qtbot, icon_provider) -> None:
    view, manager, context = _make_view(qtbot, icon_provider)
    view.show()
    view.select_page("module_settings")
    field = _fields_by_id(view)[PROFESSIONAL_LAST_SECTION_SETTING_ID]
    line_edit = field.editor.findChild(QLineEdit)
    assert line_edit is not None

    line_edit.setText("navigation")

    assert manager.pending_changes(context) == ()
    assert manager.resolve(PROFESSIONAL_LAST_SECTION_SETTING_ID, context=context).value == (
        "navigation"
    )
    assert field.is_dirty is False


def test_search_auto_expands_matching_section(qtbot, icon_provider) -> None:
    view, _, _ = _make_view(qtbot, icon_provider)
    view.show()
    view.select_page("module_settings")
    section = view.findChild(
        CollapsibleSection,
        "cranioz.settings.section.professional_editor",
    )
    assert section is not None
    section.toggle()
    assert section.expanded is False
    search = view.findChild(SearchField)
    assert search is not None

    search.set_text("professional")

    assert section.expanded is True

    search.clear()

    assert section.expanded is False
