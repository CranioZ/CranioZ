"""Unit tests for SettingsNavigation."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QLineEdit, QPushButton, QToolButton, QWidget

from cranioz.application.configuration.context import ConfigurationContext
from cranioz.settings.preferences import builtin_setting_definitions
from cranioz.ui.settings import (
    SettingsGroupDescriptor,
    SettingsItemDescriptor,
    SettingsNavigation,
    SettingsPageDescriptor,
    SettingsSectionDescriptor,
    build_settings_catalog,
)
from cranioz.ui.widgets.advanced.search_field import SearchField


def _catalog() -> tuple[SettingsGroupDescriptor, ...]:
    parallelism = SettingsItemDescriptor(
        setting_id="processing.parallelism",
        title_key="",
        title="Processing Parallelism",
        description_key="",
        description="Number of worker threads used by processing tasks.",
        keywords=("threads", "cpu"),
    )
    cpu = SettingsSectionDescriptor(
        section_id="cpu",
        title_key="",
        title="CPU",
        subtitle_key="",
        subtitle="Multithreading and processing parallelism.",
        items=(parallelism,),
    )
    gpu = SettingsSectionDescriptor(
        section_id="gpu",
        title_key="",
        title="GPU",
        subtitle_key="",
        subtitle="GPU selection and hardware acceleration.",
    )
    return (
        SettingsGroupDescriptor(
            group_id="application",
            title_key="",
            title="Application",
            pages=(
                SettingsPageDescriptor(
                    page_id="general",
                    title_key="",
                    title="General",
                ),
                SettingsPageDescriptor(
                    page_id="appearance",
                    title_key="",
                    title="Appearance",
                ),
            ),
        ),
        SettingsGroupDescriptor(
            group_id="performance",
            title_key="",
            title="Performance",
            pages=(
                SettingsPageDescriptor(
                    page_id="processing",
                    title_key="",
                    title="Processing",
                    sections=(cpu, gpu),
                ),
            ),
        ),
    )


def _make_nav(qtbot, icon_provider) -> SettingsNavigation:
    nav = SettingsNavigation(_catalog(), icon_provider=icon_provider)
    qtbot.addWidget(nav)
    return nav


def test_definition_derived_catalog_renders_in_navigation(qtbot, icon_provider) -> None:
    groups = build_settings_catalog(
        builtin_setting_definitions(),
        context=ConfigurationContext(application_id="cranioz"),
    )
    nav = SettingsNavigation(groups, icon_provider=icon_provider)
    qtbot.addWidget(nav)

    assert [group.title for group in groups] == ["Application", "Modules"]
    assert nav.current_page_id() == "appearance"
    appearance = nav.findChild(QPushButton, "cranioz.settings.nav_page.appearance")
    module_settings = nav.findChild(QPushButton, "cranioz.settings.nav_page.module_settings")
    assert appearance is not None
    assert module_settings is not None
    assert appearance.text() == "Appearance"
    assert module_settings.text() == "Module Settings"


def test_initial_page_and_selection_emit_signal(qtbot, icon_provider) -> None:
    nav = _make_nav(qtbot, icon_provider)
    assert nav.current_page_id() == "general"
    general = nav.findChild(QPushButton, "cranioz.settings.nav_page.general")
    processing = nav.findChild(QPushButton, "cranioz.settings.nav_page.processing")
    assert general is not None
    assert processing is not None
    assert general.isChecked() is True
    assert processing.isChecked() is False

    with qtbot.waitSignal(nav.page_selected, timeout=500) as blocker:
        processing.click()

    assert blocker.args == ["processing"]
    assert nav.current_page_id() == "processing"
    assert processing.isChecked() is True
    assert general.isChecked() is False

    with qtbot.assertNotEmitted(nav.page_selected):
        nav.select_page("processing")


def test_unknown_page_raises(qtbot, icon_provider) -> None:
    nav = _make_nav(qtbot, icon_provider)
    try:
        nav.select_page("missing")
    except KeyError:
        pass
    else:  # pragma: no cover - defensive
        raise AssertionError("expected KeyError for unknown page")


def test_group_collapse_keeps_active_page_visible(qtbot, icon_provider) -> None:
    nav = _make_nav(qtbot, icon_provider)
    nav.show()
    header = nav.findChild(QToolButton, "cranioz.settings.nav_group.application.header")
    general = nav.findChild(QPushButton, "cranioz.settings.nav_page.general")
    appearance = nav.findChild(QPushButton, "cranioz.settings.nav_page.appearance")
    assert header is not None
    assert general is not None
    assert appearance is not None
    assert header.accessibleDescription() == "Expanded"

    header.click()

    assert header.accessibleDescription() == "Collapsed"
    assert general.isHidden() is False
    assert appearance.isHidden() is True

    header.click()
    assert header.accessibleDescription() == "Expanded"
    assert appearance.isHidden() is False


def test_non_active_group_collapse_hides_all_pages(qtbot, icon_provider) -> None:
    nav = _make_nav(qtbot, icon_provider)
    nav.show()
    header = nav.findChild(QToolButton, "cranioz.settings.nav_group.performance.header")
    processing = nav.findChild(QPushButton, "cranioz.settings.nav_page.processing")
    assert header is not None
    assert processing is not None

    header.click()

    assert processing.isHidden() is True
    assert header.isHidden() is False


def test_keyboard_toggles_group_header(qtbot, icon_provider) -> None:
    nav = _make_nav(qtbot, icon_provider)
    nav.show()
    header = nav.findChild(QToolButton, "cranioz.settings.nav_group.application.header")
    assert header is not None

    qtbot.keyClick(header, Qt.Key.Key_Space)
    assert header.accessibleDescription() == "Collapsed"
    qtbot.keyClick(header, Qt.Key.Key_Return)
    assert header.accessibleDescription() == "Expanded"


def test_search_filters_pages_and_auto_expands_groups(qtbot, icon_provider) -> None:
    nav = _make_nav(qtbot, icon_provider)
    nav.show()
    performance_header = nav.findChild(QToolButton, "cranioz.settings.nav_group.performance.header")
    processing = nav.findChild(QPushButton, "cranioz.settings.nav_page.processing")
    application_group = nav.findChild(QWidget, "cranioz.settings.nav_group.application")
    assert performance_header is not None
    assert processing is not None
    assert application_group is not None

    performance_header.click()
    assert performance_header.accessibleDescription() == "Collapsed"

    search = nav.findChild(SearchField)
    assert search is not None
    search.set_text("parallelism")

    assert performance_header.accessibleDescription() == "Expanded"
    assert processing.isHidden() is False
    assert application_group.isHidden() is True

    search.set_text("no-such-setting")
    no_matches = nav.findChild(QLabel, "cranioz.settings.no_matches")
    assert no_matches is not None
    assert no_matches.isHidden() is False
    assert "No settings match" in no_matches.text()

    search.clear()
    assert no_matches.isHidden() is True
    assert application_group.isHidden() is False
    assert performance_header.accessibleDescription() == "Collapsed"
    assert processing.isHidden() is True


def test_search_matches_item_keywords_and_emits_signal(qtbot, icon_provider) -> None:
    nav = _make_nav(qtbot, icon_provider)
    nav.show()
    processing = nav.findChild(QPushButton, "cranioz.settings.nav_page.processing")
    assert processing is not None
    search = nav.findChild(SearchField)
    assert search is not None
    seen: list[str] = []
    nav.search_changed.connect(seen.append)

    search.set_text("worker threads")

    assert processing.isHidden() is False
    assert seen == ["worker threads"]


def test_set_page_state_marks_page_indicators(qtbot, icon_provider) -> None:
    nav = _make_nav(qtbot, icon_provider)
    processing = nav.findChild(QPushButton, "cranioz.settings.nav_page.processing")
    assert processing is not None

    nav.set_page_state("processing", has_error=True, has_pending=False)

    assert processing.property("has_error") is True
    assert processing.property("has_pending") is False
    assert "invalid" in processing.accessibleDescription().casefold()


def test_search_esc_clears_query_before_dialog(qtbot, icon_provider) -> None:
    nav = _make_nav(qtbot, icon_provider)
    nav.show()
    search = nav.findChild(SearchField)
    assert search is not None
    search.set_text("cpu")
    input_field = search.findChild(QLineEdit)
    assert input_field is not None

    qtbot.keyClick(input_field, Qt.Key.Key_Escape)

    assert search.text() == ""
    no_matches = nav.findChild(QLabel, "cranioz.settings.no_matches")
    assert no_matches is not None
    assert no_matches.isHidden() is True


def test_retranslate_preserves_active_page(qtbot, icon_provider) -> None:
    nav = _make_nav(qtbot, icon_provider)
    nav.select_page("processing")
    nav.retranslate_ui()
    assert nav.current_page_id() == "processing"
    processing = nav.findChild(QPushButton, "cranioz.settings.nav_page.processing")
    assert processing is not None
    assert processing.text() == "Processing"
