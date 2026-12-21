"""Multi-selection behavior in the object list widget."""

from __future__ import annotations

from dataclasses import dataclass

import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QLabel, QTreeWidget, QWidgetAction
from tests.conftest import make_icon_provider, make_theme_service

from cranioz.application.commands.executor import CommandExecutor
from cranioz.application.commands.in_memory_bus import InMemoryCommandBus
from cranioz.application.commands.stack import InMemoryCommandStack
from cranioz.application.commands.transaction import InMemoryTransactionManager
from cranioz.application.event_bus import EventBus
from cranioz.application.scene.commands.scene_commands import (
    CreateGroupCommand,
    DeleteObjectCommand,
    SetObjectLockCommand,
    SetObjectVisibilityCommand,
    SetParentCommand,
)
from cranioz.application.scene.handlers.scene_handlers import (
    CreateGroupHandler,
    DeleteObjectHandler,
    SetObjectLockHandler,
    SetObjectVisibilityHandler,
    SetParentHandler,
)
from cranioz.application.selection.service import WorkspaceSelectionService
from cranioz.domain.scene.domain_object_store import DomainObjectStore
from cranioz.domain.scene.scene import Scene
from cranioz.editors.builtin.object_list import ObjectListWidget, context_actions
from cranioz.editors.builtin.object_list.context_menu import CONTEXT_ACTIONS_BY_ID
from cranioz.editors.builtin.object_list.model import _VISIBILITY_COLUMN
from cranioz.infrastructure.scene.scene_query_adapter import SceneQueryAdapter
from cranioz.ui.theme.tokens import ThemeMode


@dataclass(frozen=True)
class _NamedObject:
    name: str


def _build_executor(scene: Scene, store: DomainObjectStore) -> CommandExecutor:
    bus = InMemoryCommandBus()
    bus.register(CreateGroupCommand, CreateGroupHandler(scene, store))
    bus.register(SetParentCommand, SetParentHandler(scene))
    bus.register(DeleteObjectCommand, DeleteObjectHandler(scene, store))
    bus.register(SetObjectVisibilityCommand, SetObjectVisibilityHandler(store))
    bus.register(SetObjectLockCommand, SetObjectLockHandler(store))
    return CommandExecutor(
        command_bus=bus,
        command_stack=InMemoryCommandStack(),
        event_bus=EventBus(),
        transaction_manager=InMemoryTransactionManager(),
    )


def _make_widget(
    qtbot,
    *,
    selection_service: WorkspaceSelectionService | None = None,
) -> tuple[ObjectListWidget, Scene, DomainObjectStore]:
    scene = Scene(scene_id="scene.test")
    store = DomainObjectStore()
    for object_id, name in (
        ("obj.alpha", "Alpha"),
        ("obj.beta", "Beta"),
        ("obj.gamma", "Gamma"),
    ):
        store.add(object_id, _NamedObject(name), display_name=name)
        scene.add_object(object_id)
    theme_service = make_theme_service(ThemeMode.DARK)
    widget = ObjectListWidget(
        scene_query=SceneQueryAdapter(scene),
        domain_object_store=store,
        icon_provider=make_icon_provider(theme_service),
        theme_service=theme_service,
        command_dispatcher=_build_executor(scene, store),
        selection_service=selection_service,
    )
    qtbot.addWidget(widget)
    return widget, scene, store


def _object_item(widget: ObjectListWidget, index: int):
    section = widget.tree_widget().topLevelItem(0)
    assert section is not None
    item = section.child(index)
    assert item is not None
    return item


def _select_two(widget: ObjectListWidget) -> None:
    tree = widget.tree_widget()
    tree.setCurrentItem(_object_item(widget, 0))
    _object_item(widget, 1).setSelected(True)


def _trigger_action(widget: ObjectListWidget, action_id: str) -> None:
    menu = widget.context_menu()
    assert menu is not None
    menu.aboutToShow.emit()
    action = menu.findChild(QWidgetAction, f"menu.item.{action_id}")
    assert action is not None
    action.trigger()


@pytest.mark.qt
def test_ctrl_click_selects_multiple_objects(qtbot) -> None:
    service = WorkspaceSelectionService()
    widget, _scene, _store = _make_widget(qtbot, selection_service=service)
    widget.resize(480, 320)
    widget.show()
    qtbot.waitExposed(widget)
    tree = widget.tree_widget()
    assert tree.selectionMode() == QTreeWidget.SelectionMode.ExtendedSelection
    first_point = tree.visualItemRect(_object_item(widget, 0)).center()
    second_point = tree.visualItemRect(_object_item(widget, 1)).center()

    QTest.mouseClick(tree.viewport(), Qt.MouseButton.LeftButton, pos=first_point)
    QTest.mouseClick(
        tree.viewport(),
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.ControlModifier,
        second_point,
    )

    assert widget.selected_object_ids() == ("obj.alpha", "obj.beta")
    assert widget.selected_object_id() in {"obj.alpha", "obj.beta"}
    assert service.selected_object_id == widget.selected_object_id()


@pytest.mark.qt
def test_refresh_preserves_multiple_selection(qtbot) -> None:
    widget, _scene, _store = _make_widget(qtbot)
    _select_two(widget)
    assert widget.selected_object_ids() == ("obj.alpha", "obj.beta")
    assert widget.selected_object_id() == "obj.alpha"

    widget.refresh()

    assert widget.selected_object_ids() == ("obj.alpha", "obj.beta")
    assert widget.selected_object_id() == "obj.alpha"


@pytest.mark.qt
def test_service_selection_replaces_multiple_selection(qtbot) -> None:
    service = WorkspaceSelectionService()
    widget, _scene, _store = _make_widget(qtbot, selection_service=service)
    _select_two(widget)

    service.set_selected_object_id("obj.gamma")

    assert widget.selected_object_ids() == ("obj.gamma",)
    assert widget.selected_object_id() == "obj.gamma"


@pytest.mark.qt
def test_context_menu_state_with_multiple_selection(qtbot) -> None:
    widget, _scene, _store = _make_widget(qtbot)
    _select_two(widget)
    menu = widget.context_menu()
    assert menu is not None

    menu.aboutToShow.emit()

    actions = [action for action in menu.actions() if isinstance(action, QWidgetAction)]
    enabled = {action.data(): action.isEnabled() for action in actions}
    for action_id in (
        "object_list.object.delete",
        "object_list.object.create_group",
        "object_list.object.toggle_visibility",
        "object_list.object.toggle_lock",
        "object_list.object.paste",
    ):
        assert enabled[action_id] is True
    for action_id in (
        "object_list.object.copy",
        "object_list.object.duplicate",
        "object_list.object.rename",
        "object_list.object.export",
        "object_list.object.show_in_explorer",
        "object_list.object.boolean",
    ):
        assert enabled[action_id] is False
    visibility_label = menu.findChild(
        QLabel,
        "menu.item.object_list.object.toggle_visibility.label",
    )
    assert visibility_label is not None
    assert visibility_label.text() == "Show / Hide"


@pytest.mark.qt
def test_delete_removes_all_selected_objects(qtbot) -> None:
    widget, scene, store = _make_widget(qtbot)
    _select_two(widget)

    _trigger_action(widget, "object_list.object.delete")

    assert set(store.list_ids()) == {"obj.gamma"}
    assert set(scene.list_objects()) == {"obj.gamma"}


@pytest.mark.qt
def test_toggle_visibility_applies_to_all_selected_objects(qtbot) -> None:
    widget, _scene, store = _make_widget(qtbot)
    _select_two(widget)

    _trigger_action(widget, "object_list.object.toggle_visibility")

    assert store.get_record("obj.alpha").visible is False
    assert store.get_record("obj.beta").visible is False
    assert store.get_record("obj.gamma").visible is True


@pytest.mark.qt
def test_toggle_lock_applies_to_all_selected_objects(qtbot) -> None:
    widget, _scene, store = _make_widget(qtbot)
    _select_two(widget)

    _trigger_action(widget, "object_list.object.toggle_lock")

    assert store.get_record("obj.alpha").manipulation_locked is True
    assert store.get_record("obj.beta").manipulation_locked is True
    assert store.get_record("obj.gamma").manipulation_locked is False


@pytest.mark.qt
def test_create_group_nests_all_selected_objects(qtbot) -> None:
    widget, scene, _store = _make_widget(qtbot)
    _select_two(widget)

    _trigger_action(widget, "object_list.object.create_group")

    group_ids = [
        object_id
        for object_id in scene.list_objects()
        if object_id not in {"obj.alpha", "obj.beta", "obj.gamma"}
    ]
    assert len(group_ids) == 1
    group_id = group_ids[0]
    assert scene.get_parent("obj.alpha") == group_id
    assert scene.get_parent("obj.beta") == group_id
    assert scene.get_parent("obj.gamma") is None


@pytest.mark.qt
def test_single_object_action_is_noop_with_multiple_selection(
    qtbot,
    monkeypatch,
) -> None:
    widget, _scene, store = _make_widget(qtbot)
    _select_two(widget)
    dialog_calls: list[tuple[object, ...]] = []
    monkeypatch.setattr(
        context_actions.QInputDialog,
        "getText",
        lambda *args, **kwargs: dialog_calls.append(args) or ("Renamed", True),
    )

    widget.invoke_context_action(CONTEXT_ACTIONS_BY_ID["object_list.object.rename"])

    assert dialog_calls == []
    assert store.get_record("obj.alpha").display_name == "Alpha"
    assert store.get_record("obj.beta").display_name == "Beta"


@pytest.mark.qt
def test_property_cell_click_only_affects_clicked_row(qtbot) -> None:
    widget, _scene, store = _make_widget(qtbot)
    _select_two(widget)
    tree = widget.tree_widget()
    beta_item = _object_item(widget, 1)

    tree.itemClicked.emit(beta_item, _VISIBILITY_COLUMN)

    assert store.get_record("obj.beta").visible is False
    assert store.get_record("obj.alpha").visible is True


@pytest.mark.qt
def test_right_click_on_selected_item_preserves_multiple_selection(
    qtbot,
    monkeypatch,
) -> None:
    widget, _scene, _store = _make_widget(qtbot)
    widget.resize(480, 320)
    widget.show()
    qtbot.waitExposed(widget)
    _select_two(widget)
    tree = widget.tree_widget()
    beta_item = _object_item(widget, 1)
    point = tree.visualItemRect(beta_item).center()
    menu = widget.context_menu()
    assert menu is not None
    opened: list[object] = []
    monkeypatch.setattr(menu, "popup", opened.append)

    tree.customContextMenuRequested.emit(point)

    assert widget.selected_object_ids() == ("obj.alpha", "obj.beta")
    assert widget.selected_object_id() == "obj.beta"
    assert len(opened) == 1
