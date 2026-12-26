"""Unit tests for the Workspace Settings Editor."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QComboBox, QPushButton
from tests.conftest import make_configuration_manager

from cranioz.application.importing.contracts import ProjectId
from cranioz.editors.builtin.settings import (
    CONFIGURATION_CONTEXT_EXTRA,
    CONFIGURATION_MANAGER_EXTRA,
    SETTINGS_EDITOR_ID,
    SettingsEditor,
)
from cranioz.editors.core.editor.editor_catalog import EditorCatalog
from cranioz.editors.core.editor.editor_context import EditorContext
from cranioz.editors.core.editor.editor_registry import EditorRegistry
from cranioz.settings.preferences import THEME_MODE_SETTING_ID
from cranioz.ui.settings import ConfigurationView, SettingField
from cranioz.ui.workspace.areas.area import Area
from cranioz.ui.workspace.areas.placement import Placement
from cranioz.ui.workspace.workspace_spec import SETTINGS


def _make_editor(
    qtbot,
    icon_provider,
    *,
    manager=None,
    base_context=None,
) -> SettingsEditor:
    if manager is None or base_context is None:
        manager, base_context, _ = make_configuration_manager()
    editor = SettingsEditor()
    editor.initialize(
        EditorContext(
            editor_id=SETTINGS_EDITOR_ID,
            project_id=ProjectId("project-1"),
            icon_provider=icon_provider,
            extras={
                CONFIGURATION_MANAGER_EXTRA: manager,
                CONFIGURATION_CONTEXT_EXTRA: base_context,
            },
        )
    )
    widget = editor.content_widget()
    qtbot.addWidget(widget)
    return editor


def _theme_combo(editor: SettingsEditor) -> QComboBox:
    view = editor.content_widget().findChild(ConfigurationView)
    assert view is not None
    view.select_page("appearance")
    for field in view.findChildren(SettingField):
        if field.setting_id == THEME_MODE_SETTING_ID:
            combo = field.editor.findChild(QComboBox)
            assert combo is not None
            return combo
    raise AssertionError("theme setting field not found")


def test_registration_and_catalog_metadata() -> None:
    registry = EditorRegistry()
    registry.register(SETTINGS_EDITOR_ID, SettingsEditor)
    catalog = EditorCatalog(
        registry,
        compatibility={SETTINGS_EDITOR_ID: frozenset({Placement.RIGHT})},
        titles={SETTINGS_EDITOR_ID: "Settings"},
    )

    assert registry.resolve(SETTINGS_EDITOR_ID) is SettingsEditor
    descriptor = catalog.descriptor(SETTINGS_EDITOR_ID)
    assert descriptor.editor_id == SETTINGS_EDITOR_ID
    assert descriptor.title == "Settings"
    area = Area("area.central", "Central", Placement.CENTRAL)
    assert catalog.is_compatible(SETTINGS_EDITOR_ID, area) is False
    right_area = Area("area.right", "Right", Placement.RIGHT)
    assert catalog.is_compatible(SETTINGS_EDITOR_ID, right_area) is True


def test_editor_reuses_configuration_view(qtbot, icon_provider) -> None:
    editor = _make_editor(qtbot, icon_provider)

    assert editor.content_widget().findChild(ConfigurationView) is not None
    assert isinstance(editor.content_widget().findChild(QPushButton), QPushButton)
    assert editor.editor_id == SETTINGS_EDITOR_ID


def test_settings_spec_hosts_editor_in_right_area() -> None:
    right_areas = [
        area
        for area in SETTINGS.areas
        if area.placement is Placement.RIGHT
    ]

    assert len(right_areas) == 1
    assert right_areas[0].editor_layout.editor_id == SETTINGS_EDITOR_ID


def test_apply_commits_without_closing(qtbot, icon_provider) -> None:
    manager, base_context, _ = make_configuration_manager()
    editor = _make_editor(
        qtbot,
        icon_provider,
        manager=manager,
        base_context=base_context,
    )
    combo = _theme_combo(editor)
    index = combo.findData("light")
    assert index >= 0
    combo.setCurrentIndex(index)
    editor.content_widget().show()

    context = editor._configuration_context
    assert context is not None
    assert manager.pending_changes(context)
    QTest.mouseClick(editor._apply_button, Qt.MouseButton.LeftButton)

    assert manager.pending_changes(context) == ()
    assert manager.resolve(THEME_MODE_SETTING_ID, context=context).value == "light"
    assert editor.content_widget().isVisible() is True


def test_revert_discards_pending(qtbot, icon_provider) -> None:
    manager, base_context, _ = make_configuration_manager()
    editor = _make_editor(
        qtbot,
        icon_provider,
        manager=manager,
        base_context=base_context,
    )
    combo = _theme_combo(editor)
    index = combo.findData("light")
    assert index >= 0
    combo.setCurrentIndex(index)

    context = editor._configuration_context
    assert context is not None
    assert manager.pending_changes(context)
    QTest.mouseClick(editor._revert_button, Qt.MouseButton.LeftButton)

    assert manager.pending_changes(context) == ()
    assert manager.resolve(THEME_MODE_SETTING_ID, context=context).value == "dark"


def test_dispose_discards_pending(qtbot, icon_provider) -> None:
    manager, base_context, _ = make_configuration_manager()
    editor = _make_editor(
        qtbot,
        icon_provider,
        manager=manager,
        base_context=base_context,
    )
    combo = _theme_combo(editor)
    index = combo.findData("light")
    assert index >= 0
    combo.setCurrentIndex(index)

    context = editor._configuration_context
    assert context is not None
    assert manager.pending_changes(context)
    editor.dispose()

    assert manager.pending_changes(context) == ()
