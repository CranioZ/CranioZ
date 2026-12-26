"""Property-cell interactions in ObjectListWidget: visibility, color, lock."""

from __future__ import annotations

from dataclasses import dataclass

import pytest
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QTreeWidgetItem
from tests.conftest import make_icon_provider, make_theme_service

from cranioz.application.commands.executor import CommandExecutor
from cranioz.application.commands.in_memory_bus import InMemoryCommandBus
from cranioz.application.commands.stack import InMemoryCommandStack
from cranioz.application.commands.transaction import InMemoryTransactionManager
from cranioz.application.event_bus import EventBus
from cranioz.application.scene.commands.scene_commands import (
    SetObjectColorCommand,
    SetObjectLockCommand,
    SetObjectVisibilityCommand,
)
from cranioz.application.scene.handlers.scene_handlers import (
    SetObjectColorHandler,
    SetObjectLockHandler,
    SetObjectVisibilityHandler,
)
from cranioz.domain.scene.domain_object_store import DomainObjectStore
from cranioz.domain.scene.scene import Scene
from cranioz.editors.builtin.object_list import ObjectListWidget, context_actions
from cranioz.editors.builtin.object_list.model import (
    _COLOR_COLUMN,
    _COLOR_ROLE,
    _LOCK_COLUMN,
    _VISIBILITY_COLUMN,
)
from cranioz.infrastructure.scene.scene_query_adapter import SceneQueryAdapter
from cranioz.ui.theme.tokens import ThemeMode


@dataclass(frozen=True)
class _NamedObject:
    name: str


def _build_executor(store: DomainObjectStore) -> CommandExecutor:
    bus = InMemoryCommandBus()
    bus.register(SetObjectVisibilityCommand, SetObjectVisibilityHandler(store))
    bus.register(SetObjectLockCommand, SetObjectLockHandler(store))
    bus.register(SetObjectColorCommand, SetObjectColorHandler(store))
    return CommandExecutor(
        command_bus=bus,
        command_stack=InMemoryCommandStack(),
        event_bus=EventBus(),
        transaction_manager=InMemoryTransactionManager(),
    )


def _make_widget(
    qtbot,
    store: DomainObjectStore,
    *,
    with_executor: bool = True,
) -> ObjectListWidget:
    scene = Scene(scene_id="scene.test")
    store.add("obj.1", _NamedObject("Object 1"), display_name="Object 1")
    scene.add_object("obj.1")
    theme_service = make_theme_service(ThemeMode.DARK)
    widget = ObjectListWidget(
        scene_query=SceneQueryAdapter(scene),
        domain_object_store=store,
        icon_provider=make_icon_provider(theme_service),
        theme_service=theme_service,
        command_dispatcher=_build_executor(store) if with_executor else None,
    )
    qtbot.addWidget(widget)
    return widget


def _group_item(widget: ObjectListWidget) -> QTreeWidgetItem:
    item = widget.tree_widget().topLevelItem(0)
    assert item is not None
    return item


def _object_item(widget: ObjectListWidget) -> QTreeWidgetItem:
    item = _group_item(widget).child(0)
    assert item is not None
    return item


@pytest.mark.qt
def test_clicking_visibility_cell_toggles_visibility_and_icon(qtbot) -> None:
    store = DomainObjectStore()
    widget = _make_widget(qtbot, store)
    mutated: list[bool] = []
    widget.object_mutated.connect(lambda: mutated.append(True))
    item = _object_item(widget)
    assert item.toolTip(_VISIBILITY_COLUMN) == "Visible"

    widget.tree_widget().itemClicked.emit(item, _VISIBILITY_COLUMN)

    assert store.get_record("obj.1").visible is False
    assert mutated == [True]
    assert _object_item(widget).toolTip(_VISIBILITY_COLUMN) == "Hidden"

    widget.tree_widget().itemClicked.emit(_object_item(widget), _VISIBILITY_COLUMN)

    assert store.get_record("obj.1").visible is True
    assert _object_item(widget).toolTip(_VISIBILITY_COLUMN) == "Visible"


@pytest.mark.qt
def test_clicking_lock_cell_toggles_manipulation_lock_and_icon(qtbot) -> None:
    store = DomainObjectStore()
    widget = _make_widget(qtbot, store)
    mutated: list[bool] = []
    widget.object_mutated.connect(lambda: mutated.append(True))
    item = _object_item(widget)
    assert item.toolTip(_LOCK_COLUMN) == "Unlocked"

    widget.tree_widget().itemClicked.emit(item, _LOCK_COLUMN)

    assert store.get_record("obj.1").manipulation_locked is True
    assert mutated == [True]
    assert _object_item(widget).toolTip(_LOCK_COLUMN) == "Locked"

    widget.tree_widget().itemClicked.emit(_object_item(widget), _LOCK_COLUMN)

    assert store.get_record("obj.1").manipulation_locked is False
    assert _object_item(widget).toolTip(_LOCK_COLUMN) == "Unlocked"


@pytest.mark.qt
def test_clicking_color_cell_opens_picker_and_persists_color(
    qtbot,
    monkeypatch,
) -> None:
    store = DomainObjectStore()
    widget = _make_widget(qtbot, store)
    mutated: list[bool] = []
    widget.object_mutated.connect(lambda: mutated.append(True))
    calls: list[tuple[object, ...]] = []

    def _get_color(*args: object) -> QColor:
        calls.append(args)
        return QColor("#123456")

    monkeypatch.setattr(context_actions.QColorDialog, "getColor", _get_color)
    item = _object_item(widget)

    widget.tree_widget().itemClicked.emit(item, _COLOR_COLUMN)

    assert len(calls) == 1
    assert calls[0][1] is widget
    assert store.get_record("obj.1").color == "#123456"
    assert mutated == [True]
    assert _object_item(widget).data(_COLOR_COLUMN, _COLOR_ROLE).upper() == "#123456"


@pytest.mark.qt
def test_cancelled_color_picker_does_not_mutate(qtbot, monkeypatch) -> None:
    store = DomainObjectStore()
    widget = _make_widget(qtbot, store)
    mutated: list[bool] = []
    widget.object_mutated.connect(lambda: mutated.append(True))
    monkeypatch.setattr(
        context_actions.QColorDialog,
        "getColor",
        lambda *_args: QColor(),
    )

    widget.tree_widget().itemClicked.emit(_object_item(widget), _COLOR_COLUMN)

    assert store.get_record("obj.1").color is None
    assert mutated == []


@pytest.mark.qt
def test_clicking_group_row_does_not_mutate(qtbot) -> None:
    store = DomainObjectStore()
    widget = _make_widget(qtbot, store)

    widget.tree_widget().itemClicked.emit(_group_item(widget), _VISIBILITY_COLUMN)

    assert store.get_record("obj.1").visible is True


@pytest.mark.qt
def test_property_click_without_dispatcher_is_noop(qtbot) -> None:
    store = DomainObjectStore()
    widget = _make_widget(qtbot, store, with_executor=False)

    widget.tree_widget().itemClicked.emit(_object_item(widget), _VISIBILITY_COLUMN)
    widget.tree_widget().itemClicked.emit(_object_item(widget), _LOCK_COLUMN)

    assert store.get_record("obj.1").visible is True
    assert store.get_record("obj.1").manipulation_locked is False
