"""Focused tests for the object context menu tags submenu."""

from __future__ import annotations

from dataclasses import dataclass

import pytest
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QInputDialog, QLabel, QMenu, QWidgetAction
from tests.conftest import make_icon_provider, make_theme_service

from cranioz.application.commands.executor import CommandExecutor
from cranioz.application.commands.in_memory_bus import InMemoryCommandBus
from cranioz.application.commands.stack import InMemoryCommandStack
from cranioz.application.commands.transaction import InMemoryTransactionManager
from cranioz.application.event_bus import EventBus
from cranioz.application.scene.commands.scene_commands import SetObjectTagsCommand
from cranioz.application.scene.handlers.scene_handlers import SetObjectTagsHandler
from cranioz.domain.scene.domain_object_store import DomainObjectStore
from cranioz.domain.scene.scene import Scene
from cranioz.editors.builtin.object_list import ObjectListWidget
from cranioz.infrastructure.scene.scene_query_adapter import SceneQueryAdapter
from cranioz.ui.theme.tokens import ThemeMode


@dataclass(frozen=True)
class _NamedObject:
    name: str


def _build_executor(store: DomainObjectStore) -> CommandExecutor:
    bus = InMemoryCommandBus()
    bus.register(SetObjectTagsCommand, SetObjectTagsHandler(store))
    return CommandExecutor(
        command_bus=bus,
        command_stack=InMemoryCommandStack(),
        event_bus=EventBus(),
        transaction_manager=InMemoryTransactionManager(),
    )


def _make_widget(qtbot, store: DomainObjectStore, scene: Scene) -> ObjectListWidget:
    theme_service = make_theme_service(ThemeMode.DARK)
    widget = ObjectListWidget(
        scene_query=SceneQueryAdapter(scene),
        domain_object_store=store,
        icon_provider=make_icon_provider(theme_service),
        theme_service=theme_service,
        command_dispatcher=_build_executor(store),
    )
    qtbot.addWidget(widget)
    return widget


def _setup(qtbot, *, tags: tuple[str, ...] = ("Ossos", "Mandíbula")):
    scene = Scene(scene_id="scene.test")
    store = DomainObjectStore()
    store.add(
        "obj.mandible",
        _NamedObject("Mandible"),
        display_name="Mandible",
        tags=tags,
    )
    scene.add_object("obj.mandible")
    widget = _make_widget(qtbot, store, scene)
    tree = widget.tree_widget()
    item = tree.topLevelItem(0).child(0)
    assert item is not None
    tree.setCurrentItem(item)
    item.setSelected(True)
    return widget, store


def _open_tags_submenu(widget: ObjectListWidget):
    menu = widget.context_menu()
    assert menu is not None
    menu.aboutToShow.emit()
    action = menu.findChild(QWidgetAction, "menu.item.object_list.object.tags")
    assert action is not None
    submenu = action.menu()
    assert submenu is not None
    submenu.aboutToShow.emit()
    return submenu


def _dynamic_tag_actions(submenu) -> list[QWidgetAction]:
    actions = []
    for action in submenu.actions():
        if not isinstance(action, QWidgetAction):
            continue
        if action.objectName().startswith("menu.item.object_list.object.tags.item."):
            actions.append(action)
    return actions


@pytest.mark.qt
def test_tags_submenu_contains_create_action_separator_and_object_tags(qtbot) -> None:
    widget, _store = _setup(qtbot)

    submenu = _open_tags_submenu(widget)

    create = submenu.findChild(QWidgetAction, "menu.item.object_list.object.tags.create")
    assert create is not None
    assert create.isEnabled() is True

    dynamic_actions = _dynamic_tag_actions(submenu)
    labels = []
    for action in dynamic_actions:
        label = action.defaultWidget().findChild(QLabel, f"{action.objectName()}.label")
        assert label is not None
        labels.append(label.text())
    assert labels == ["Mandíbula", "Ossos"]
    assert sum(not isinstance(action, QWidgetAction) for action in submenu.actions()) == 1


@pytest.mark.qt
def test_tags_submenu_is_disabled_without_single_selection(qtbot) -> None:
    scene = Scene(scene_id="scene.test")
    store = DomainObjectStore()
    store.add("obj.mandible", _NamedObject("Mandible"), display_name="Mandible")
    store.add("obj.maxilla", _NamedObject("Maxilla"), display_name="Maxilla")
    scene.add_object("obj.mandible")
    scene.add_object("obj.maxilla")
    widget = _make_widget(qtbot, store, scene)
    tree = widget.tree_widget()
    first = tree.topLevelItem(0).child(0)
    second = tree.topLevelItem(0).child(1)
    assert first is not None
    assert second is not None
    tree.setCurrentItem(first)
    first.setSelected(True)
    second.setSelected(True)
    assert len(widget.selected_object_ids()) == 2

    menu = widget.context_menu()
    assert menu is not None
    menu.aboutToShow.emit()
    action = menu.findChild(QWidgetAction, "menu.item.object_list.object.tags")
    assert action is not None
    assert action.isEnabled() is False

    tree.clearSelection()
    menu.aboutToShow.emit()
    assert action.isEnabled() is False

    tree.setCurrentItem(first)
    first.setSelected(True)
    menu.aboutToShow.emit()
    assert action.isEnabled() is True


@pytest.mark.qt
def test_fallback_context_menu_materializes_tags_submenu(qtbot) -> None:
    scene = Scene(scene_id="scene.test")
    store = DomainObjectStore()
    store.add(
        "obj.mandible",
        _NamedObject("Mandible"),
        display_name="Mandible",
        tags=("Ossos",),
    )
    scene.add_object("obj.mandible")
    widget = ObjectListWidget(
        scene_query=SceneQueryAdapter(scene),
        domain_object_store=store,
        command_dispatcher=_build_executor(store),
    )
    qtbot.addWidget(widget)
    tree = widget.tree_widget()
    item = tree.topLevelItem(0).child(0)
    assert item is not None
    tree.setCurrentItem(item)
    item.setSelected(True)

    menu = widget.context_menu()
    assert menu is not None
    menu.aboutToShow.emit()
    submenu_action = menu.findChild(QAction, "menu.item.object_list.object.tags")
    assert submenu_action is not None
    assert submenu_action.isEnabled() is True
    submenu = menu.findChild(QMenu, "menu.inline.object_list.object.tags")
    assert submenu is not None
    submenu.aboutToShow.emit()

    texts = [action.text() for action in submenu.actions()]
    assert "Create new tag" in texts
    assert "Ossos" in texts

    tree.clearSelection()
    menu.aboutToShow.emit()
    assert submenu_action.isEnabled() is False


@pytest.mark.qt
def test_creating_and_toggling_tags_updates_object_tags(qtbot, monkeypatch) -> None:
    widget, store = _setup(qtbot, tags=("Ossos",))

    submenu = _open_tags_submenu(widget)
    create = submenu.findChild(QWidgetAction, "menu.item.object_list.object.tags.create")
    assert create is not None

    monkeypatch.setattr(
        QInputDialog,
        "getText",
        lambda *args, **kwargs: ("Nova", True),
    )
    create.trigger()
    assert set(store.get_record("obj.mandible").tags) == {"Ossos", "Nova"}

    submenu = _open_tags_submenu(widget)
    toggle = submenu.findChild(QWidgetAction, "menu.item.object_list.object.tags.item.1")
    assert toggle is not None
    toggle.trigger()
    assert store.get_record("obj.mandible").tags == ("Ossos",)
