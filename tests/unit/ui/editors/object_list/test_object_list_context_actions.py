"""Focused tests for copy, paste, create group and show in explorer actions."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pytest
from PySide6.QtWidgets import QApplication, QMessageBox, QWidgetAction
from tests.conftest import make_icon_provider, make_theme_service

from cranioz.application.commands.executor import CommandExecutor
from cranioz.application.commands.in_memory_bus import InMemoryCommandBus
from cranioz.application.commands.stack import InMemoryCommandStack
from cranioz.application.commands.transaction import InMemoryTransactionManager
from cranioz.application.event_bus import EventBus
from cranioz.application.importing.contracts import ImportMetadata
from cranioz.application.scene.commands.scene_commands import (
    CreateGroupCommand,
    DeleteObjectCommand,
    DuplicateObjectCommand,
    SetParentCommand,
)
from cranioz.application.scene.handlers.scene_handlers import (
    CreateGroupHandler,
    DeleteObjectHandler,
    DuplicateObjectHandler,
    SetParentHandler,
)
from cranioz.domain.scene.domain_object_store import DomainObjectStore
from cranioz.domain.scene.scene import Scene
from cranioz.editors.builtin.object_list import ObjectListWidget
from cranioz.editors.builtin.object_list.model import _OBJECT_ID_ROLE
from cranioz.infrastructure.scene.scene_query_adapter import SceneQueryAdapter
from cranioz.ui.theme.tokens import ThemeMode


@dataclass(frozen=True)
class _NamedObject:
    name: str


@dataclass(frozen=True)
class _Provenance:
    source_reference: str


@dataclass(frozen=True)
class _VolumeLike:
    provenance: _Provenance


def _build_executor(scene: Scene, store: DomainObjectStore) -> CommandExecutor:
    bus = InMemoryCommandBus()
    bus.register(CreateGroupCommand, CreateGroupHandler(scene, store))
    bus.register(SetParentCommand, SetParentHandler(scene))
    bus.register(DuplicateObjectCommand, DuplicateObjectHandler(scene, store))
    bus.register(DeleteObjectCommand, DeleteObjectHandler(scene, store))
    return CommandExecutor(
        command_bus=bus,
        command_stack=InMemoryCommandStack(),
        event_bus=EventBus(),
        transaction_manager=InMemoryTransactionManager(),
    )


def _make_widget(
    qtbot,
    scene: Scene,
    store: DomainObjectStore,
    executor: CommandExecutor | None = None,
) -> ObjectListWidget:
    theme_service = make_theme_service(ThemeMode.DARK)
    widget = ObjectListWidget(
        scene_query=SceneQueryAdapter(scene),
        domain_object_store=store,
        icon_provider=make_icon_provider(theme_service),
        theme_service=theme_service,
        command_dispatcher=executor,
    )
    qtbot.addWidget(widget)
    return widget


def _select_action(widget: ObjectListWidget, action_id: str) -> QWidgetAction:
    menu = widget.context_menu()
    assert menu is not None
    menu.aboutToShow.emit()
    action = menu.findChild(QWidgetAction, f"menu.item.{action_id}")
    assert action is not None
    return action


@pytest.mark.qt
def test_copy_and_paste_duplicate_selected_object(qtbot) -> None:
    scene = Scene(scene_id="scene.test")
    store = DomainObjectStore()
    store.add("obj.1", _NamedObject("Object 1"), display_name="Object 1")
    scene.add_object("obj.1")
    widget = _make_widget(qtbot, scene, store, _build_executor(scene, store))
    tree = widget.tree_widget()
    tree.setCurrentItem(tree.topLevelItem(0).child(0))

    _select_action(widget, "object_list.object.copy").trigger()
    assert scene.contains("obj.1")
    assert len(store) == 1

    _select_action(widget, "object_list.object.paste").trigger()

    assert len(store) == 2
    assert len(scene) == 2
    names = {store.get_record(object_id).display_name for object_id in scene.list_objects()}
    assert names == {"Object 1", "Object 1 (copy)"}


@pytest.mark.qt
def test_paste_without_selected_object_duplicates_clipboard_object(qtbot) -> None:
    scene = Scene(scene_id="scene.test")
    store = DomainObjectStore()
    store.add("obj.1", _NamedObject("Object 1"), display_name="Object 1")
    scene.add_object("obj.1")
    widget = _make_widget(qtbot, scene, store, _build_executor(scene, store))
    tree = widget.tree_widget()
    tree.setCurrentItem(tree.topLevelItem(0).child(0))

    _select_action(widget, "object_list.object.copy").trigger()
    tree.setCurrentItem(None)
    assert widget.selected_object_id() is None

    _select_action(widget, "object_list.object.paste").trigger()

    assert len(store) == 2
    assert len(scene) == 2
    names = {store.get_record(object_id).display_name for object_id in scene.list_objects()}
    assert names == {"Object 1", "Object 1 (copy)"}


@pytest.mark.qt
def test_paste_without_copied_object_shows_information(
    qtbot,
    monkeypatch,
) -> None:
    scene = Scene(scene_id="scene.test")
    store = DomainObjectStore()
    store.add("obj.1", _NamedObject("Object 1"), display_name="Object 1")
    scene.add_object("obj.1")
    widget = _make_widget(qtbot, scene, store, _build_executor(scene, store))
    tree = widget.tree_widget()
    tree.setCurrentItem(tree.topLevelItem(0).child(0))
    QApplication.clipboard().clear()
    notices: list[tuple[object, str, str]] = []
    monkeypatch.setattr(
        QMessageBox,
        "information",
        lambda parent, title, text: notices.append((parent, title, text)),
    )

    _select_action(widget, "object_list.object.paste").trigger()

    assert notices == [
        (
            widget,
            "Paste",
            "The clipboard does not contain a CranioZ object.",
        )
    ]
    assert len(store) == 1
    assert len(scene) == 1


@pytest.mark.qt
def test_create_group_nests_selected_object_in_tree(qtbot) -> None:
    scene = Scene(scene_id="scene.test")
    store = DomainObjectStore()
    store.add("obj.1", _NamedObject("Object 1"), display_name="Object 1")
    scene.add_object("obj.1")
    widget = _make_widget(qtbot, scene, store, _build_executor(scene, store))
    tree = widget.tree_widget()
    tree.setCurrentItem(tree.topLevelItem(0).child(0))

    _select_action(widget, "object_list.object.create_group").trigger()

    group_id = next(object_id for object_id in scene.list_objects() if object_id != "obj.1")
    assert scene.get_parent("obj.1") == group_id
    group_record = store.get_record(group_id)
    assert group_record.display_name == "Group"

    assert tree.topLevelItemCount() == 1
    section = tree.topLevelItem(0)
    assert section.text(0) == "Groups"
    group_item = section.child(0)
    assert group_item.text(0) == "Group"
    assert group_item.childCount() == 1
    child_item = group_item.child(0)
    assert child_item.text(0) == "Object 1"
    assert child_item.data(0, _OBJECT_ID_ROLE) == "obj.1"
    assert widget.selected_object_id() == "obj.1"


@pytest.mark.qt
def test_show_in_explorer_reveals_payload_source_reference(
    qtbot,
    monkeypatch,
    tmp_path: Path,
) -> None:
    source_file = tmp_path / "scan.dcm"
    source_file.write_bytes(b"dicom")
    scene = Scene(scene_id="scene.test")
    store = DomainObjectStore()
    store.add(
        "obj.volume",
        _VolumeLike(_Provenance(str(source_file))),
        display_name="Scan",
    )
    scene.add_object("obj.volume")
    widget = _make_widget(qtbot, scene, store, _build_executor(scene, store))
    tree = widget.tree_widget()
    tree.setCurrentItem(tree.topLevelItem(0).child(0))
    revealed: list[Path] = []
    monkeypatch.setattr(
        "cranioz.editors.builtin.object_list.context_actions._reveal_in_file_explorer",
        revealed.append,
    )

    _select_action(widget, "object_list.object.show_in_explorer").trigger()

    assert revealed == [source_file]


@pytest.mark.qt
def test_show_in_explorer_without_source_reference_shows_information(
    qtbot,
    monkeypatch,
) -> None:
    scene = Scene(scene_id="scene.test")
    store = DomainObjectStore()
    store.add("obj.1", _NamedObject("Object 1"), display_name="Object 1")
    scene.add_object("obj.1")
    widget = _make_widget(qtbot, scene, store, _build_executor(scene, store))
    tree = widget.tree_widget()
    tree.setCurrentItem(tree.topLevelItem(0).child(0))
    notices: list[tuple[object, str, str]] = []
    monkeypatch.setattr(
        QMessageBox,
        "information",
        lambda parent, title, text: notices.append((parent, title, text)),
    )
    revealed: list[Path] = []
    monkeypatch.setattr(
        "cranioz.editors.builtin.object_list.context_actions._reveal_in_file_explorer",
        revealed.append,
    )

    _select_action(widget, "object_list.object.show_in_explorer").trigger()

    assert revealed == []
    assert notices == [
        (
            widget,
            "Show in Explorer",
            "The source location is not available for this object.",
        )
    ]


@pytest.mark.qt
def test_show_in_explorer_resolves_from_record_import_metadata(
    qtbot,
    monkeypatch,
    tmp_path: Path,
) -> None:
    source_file = tmp_path / "arch.stl"
    source_file.write_bytes(b"solid arch\nendsolid arch\n")
    scene = Scene(scene_id="scene.test")
    store = DomainObjectStore()
    store.add(
        "obj.mesh",
        _NamedObject("Arch"),
        display_name="Arch",
        import_metadata=ImportMetadata(
            source_name="arch.stl",
            source_format="stl",
            source_reference=str(source_file),
            imported_at=datetime(2026, 12, 7, tzinfo=UTC),
        ),
    )
    scene.add_object("obj.mesh")
    widget = _make_widget(qtbot, scene, store, _build_executor(scene, store))
    tree = widget.tree_widget()
    tree.setCurrentItem(tree.topLevelItem(0).child(0))
    revealed: list[Path] = []
    monkeypatch.setattr(
        "cranioz.editors.builtin.object_list.context_actions._reveal_in_file_explorer",
        revealed.append,
    )

    _select_action(widget, "object_list.object.show_in_explorer").trigger()

    assert revealed == [source_file]
