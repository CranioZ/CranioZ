"""Unit tests for the Professional Editor profile flow."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from PySide6.QtWidgets import QApplication, QStackedWidget, QToolButton
from pytestqt.qtbot import QtBot
from tests.conftest import (
    make_configuration_manager,
    make_icon_provider,
    make_theme_service,
)

from cranioz.application.commands.executor import CommandExecutor
from cranioz.application.commands.in_memory_bus import InMemoryCommandBus
from cranioz.application.commands.stack import InMemoryCommandStack
from cranioz.application.commands.transaction import InMemoryTransactionManager
from cranioz.application.event_bus import EventBus
from cranioz.application.professional import (
    InMemoryProfessionalRepository,
    ProfessionalService,
    UpdateProfessionalProfileCommand,
    UpdateProfessionalProfileHandler,
)
from cranioz.domain.professional import (
    Address,
    ProfessionalProfile,
)
from cranioz.editors.builtin.professional import (
    PROFESSIONAL_QUERIES_EXTRA,
    PROFESSIONAL_SETTINGS_EXTRA,
    ProfessionalEditor,
    ProfessionalEditorSettings,
)
from cranioz.editors.core.editor.editor_context import EditorContext
from cranioz.ui.theme.tokens import ThemeMode
from cranioz.ui.widgets.forms import FormField
from cranioz.ui.widgets.lists import DragHandle
from cranioz.ui.widgets.navigation import IconSidebar
from cranioz.ui.widgets.sections import CollapsibleSection


@pytest.fixture
def professional_services() -> tuple[
    InMemoryProfessionalRepository,
    ProfessionalService,
    CommandExecutor,
    ProfessionalEditorSettings,
]:
    repository = InMemoryProfessionalRepository()
    service = ProfessionalService(repository)
    command_bus = InMemoryCommandBus()
    command_bus.register(
        UpdateProfessionalProfileCommand,
        UpdateProfessionalProfileHandler(service),
    )
    dispatcher = CommandExecutor(
        command_bus=command_bus,
        command_stack=InMemoryCommandStack(),
        event_bus=EventBus(),
        transaction_manager=InMemoryTransactionManager(),
    )
    manager, context, _ = make_configuration_manager()
    settings = ProfessionalEditorSettings(
        configuration_manager=manager,
        configuration_context=context,
    )
    return repository, service, dispatcher, settings


@pytest.fixture
def editor(
    qtbot: QtBot,
    professional_services: tuple[
        InMemoryProfessionalRepository,
        ProfessionalService,
        CommandExecutor,
        ProfessionalEditorSettings,
    ],
) -> Iterator[tuple[ProfessionalEditor, ProfessionalService, ProfessionalEditorSettings]]:
    _, service, dispatcher, settings = professional_services
    app = QApplication.instance()
    prev_stylesheet = app.styleSheet() if app is not None else ""
    prev_palette = app.palette() if app is not None else None

    theme = make_theme_service(ThemeMode.DARK)
    icon_provider = make_icon_provider(theme)
    editor_widget = ProfessionalEditor()
    editor_widget.initialize(
        EditorContext(
            editor_id=editor_widget.editor_id,
            command_dispatcher=dispatcher,
            theme_service=theme,
            icon_provider=icon_provider,
            extras={
                PROFESSIONAL_QUERIES_EXTRA: service,
                PROFESSIONAL_SETTINGS_EXTRA: settings,
            },
        )
    )
    content = editor_widget.content_widget()
    qtbot.addWidget(content)
    try:
        yield editor_widget, service, settings
    finally:
        editor_widget.dispose()
        icon_provider.invalidate_cache()
        content.deleteLater()
        qtbot.wait(0)
        if app is not None:
            if app.styleSheet() != prev_stylesheet:
                app.setStyleSheet(prev_stylesheet)
            if prev_palette is not None:
                app.setPalette(prev_palette)


def test_editor_loads_existing_profile_into_form(
    editor: tuple[ProfessionalEditor, ProfessionalService, ProfessionalEditorSettings],
) -> None:
    editor_widget, service, _ = editor
    service.update_profile(
        ProfessionalProfile(
            full_name="Dra. Ana Silva",
            salutation="Dra.",
            email="ana@example.com",
            address=Address(city="Sao Paulo", state="SP", country="BR"),
        )
    )
    editor_widget.cancel_changes()

    content = editor_widget.content_widget()
    full_name = content.findChild(FormField, "professional.profile.full_name")
    email = content.findChild(FormField, "professional.profile.email")

    assert full_name is not None
    assert email is not None
    assert full_name.text == "Dra. Ana Silva"
    assert email.text == "ana@example.com"
    assert "Dra. Ana Silva" in editor_widget.preview_text


def test_save_dispatches_profile_command_and_updates_service(
    editor: tuple[ProfessionalEditor, ProfessionalService, ProfessionalEditorSettings],
) -> None:
    editor_widget, service, _ = editor
    content = editor_widget.content_widget()
    full_name = content.findChild(FormField, "professional.profile.full_name")
    authority = content.findChild(FormField, "professional.profile.authority")
    number = content.findChild(FormField, "professional.profile.registration_number")
    state = content.findChild(FormField, "professional.profile.state")

    assert full_name is not None
    assert authority is not None
    assert number is not None
    assert state is not None
    full_name.text = "Dr. Bruno Souza"
    authority.text = "CRM"
    number.text = "123456"
    state.text = "SP"

    saved = editor_widget.save_profile()

    assert saved is not None
    assert saved.registrations[0].region_code == "BR-SP"
    assert service.get_profile() == saved
    assert editor_widget.loaded_profile == saved


def test_cancel_restores_last_persisted_values(
    editor: tuple[ProfessionalEditor, ProfessionalService, ProfessionalEditorSettings],
) -> None:
    editor_widget, service, _ = editor
    saved = ProfessionalProfile(full_name="Dra. Ana Silva")
    service.update_profile(saved)
    editor_widget.cancel_changes()
    content = editor_widget.content_widget()
    full_name = content.findChild(FormField, "professional.profile.full_name")
    assert full_name is not None

    full_name.text = "Unsaved name"
    editor_widget.cancel_changes()

    assert full_name.text == "Dra. Ana Silva"
    assert service.get_profile() == saved


def test_activate_integrates_professional_settings_namespace(
    editor: tuple[ProfessionalEditor, ProfessionalService, ProfessionalEditorSettings],
) -> None:
    editor_widget, _, settings = editor
    settings.set_last_section("budgets")

    editor_widget.activate()

    assert editor_widget.active_section == "budgets"


def test_sidebar_navigates_and_persists_active_section(
    editor: tuple[ProfessionalEditor, ProfessionalService, ProfessionalEditorSettings],
) -> None:
    editor_widget, _, settings = editor
    content = editor_widget.content_widget()
    sidebar = content.findChild(IconSidebar, "professional_editor.navigation")
    pages = content.findChild(QStackedWidget, "professional_editor.pages")
    assert sidebar is not None
    assert pages is not None
    assert sidebar.active_key() == "professional"

    buttons = sidebar.findChildren(QToolButton)
    assert [button.toolTip() for button in buttons] == [
        "Professional",
        "Document templates",
        "Budgets",
        "Schedule",
        "Procedures",
        "Config",
    ]

    buttons[2].click()

    assert editor_widget.active_section == "budgets"
    assert sidebar.active_key() == "budgets"
    assert settings.last_section() == "budgets"
    current_page = pages.currentWidget()
    assert current_page is not None
    assert current_page.objectName() == "professional_editor.page.budgets"


def test_sidebar_restores_last_active_section(
    qtbot: QtBot,
    editor: tuple[ProfessionalEditor, ProfessionalService, ProfessionalEditorSettings],
) -> None:
    editor_widget, _, settings = editor
    settings.set_last_section("schedule")
    context = editor_widget._context  # noqa: SLF001
    assert context is not None
    editor_widget.dispose()

    restored_editor = ProfessionalEditor()
    restored_editor.initialize(context)
    restored_content = restored_editor.content_widget()
    qtbot.addWidget(restored_content)
    try:
        sidebar = restored_content.findChild(
            IconSidebar,
            "professional_editor.navigation",
        )
        pages = restored_content.findChild(
            QStackedWidget,
            "professional_editor.pages",
        )

        assert restored_editor.active_section == "schedule"
        assert sidebar is not None
        assert sidebar.active_key() == "schedule"
        assert pages is not None
        current_page = pages.currentWidget()
        assert current_page is not None
        assert current_page.objectName() == "professional_editor.page.schedule"
    finally:
        restored_editor.dispose()
        restored_content.deleteLater()
        qtbot.wait(0)


def test_theme_change_refreshes_sidebar_icons(
    qtbot: QtBot,
    editor: tuple[ProfessionalEditor, ProfessionalService, ProfessionalEditorSettings],
) -> None:
    editor_widget, _, _ = editor
    context = editor_widget._context  # noqa: SLF001
    assert context is not None
    theme_service = context.theme_service
    assert theme_service is not None
    content = editor_widget.content_widget()
    sidebar = content.findChild(IconSidebar, "professional_editor.navigation")
    assert sidebar is not None
    button = sidebar.findChildren(QToolButton)[0]
    dark = button.icon().pixmap(20, 20).toImage()

    try:
        theme_service.set_mode(ThemeMode.LIGHT)
        qtbot.wait(0)
        light = button.icon().pixmap(20, 20).toImage()
    finally:
        theme_service.set_mode(ThemeMode.DARK)
        qtbot.wait(0)

    assert light != dark


def test_section_expansion_state_is_persisted_and_restored(
    qtbot: QtBot,
    editor: tuple[ProfessionalEditor, ProfessionalService, ProfessionalEditorSettings],
) -> None:
    editor_widget, _, settings = editor
    content = editor_widget.content_widget()
    address = content.findChild(
        CollapsibleSection,
        "professional.profile.section.address",
    )
    assert address is not None
    assert address.expanded is True

    address.toggle()

    assert address.expanded is False
    assert settings.collapsed_sections() == ("address",)

    context = editor_widget._context  # noqa: SLF001
    assert context is not None
    editor_widget.dispose()

    restored_editor = ProfessionalEditor()
    restored_editor.initialize(context)
    restored_content = restored_editor.content_widget()
    qtbot.addWidget(restored_content)
    try:
        restored_address = restored_content.findChild(
            CollapsibleSection,
            "professional.profile.section.address",
        )

        assert restored_address is not None
        assert restored_address.expanded is False
    finally:
        restored_editor.dispose()
        restored_content.deleteLater()
        qtbot.wait(0)


def test_profile_sections_use_svg_drag_icon(
    editor: tuple[ProfessionalEditor, ProfessionalService, ProfessionalEditorSettings],
) -> None:
    editor_widget, _, _ = editor
    content = editor_widget.content_widget()
    handles = content.findChildren(DragHandle)

    assert len(handles) == 4
    assert all(handle.icon().isNull() is False for handle in handles)
    assert all(handle.text() == "" for handle in handles)
    assert all(handle.property("class") == "compact-icon" for handle in handles)


def test_blank_full_name_reports_validation_error(
    qtbot: QtBot,
    editor: tuple[ProfessionalEditor, ProfessionalService, ProfessionalEditorSettings],
) -> None:
    editor_widget, service, _ = editor

    with qtbot.waitSignal(editor_widget.save_failed) as blocker:
        result = editor_widget.save_profile()

    assert result is None
    assert "required" in blocker.args[0].lower()
    assert service.get_profile() is None
