"""Tests for Object Manager mutation commands and handlers (Slice 4B.4.2)."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from cranioz.application.commands.base import CommandDispatchError, CommandResult
from cranioz.application.commands.executor import CommandExecutor
from cranioz.application.commands.in_memory_bus import InMemoryCommandBus
from cranioz.application.commands.stack import InMemoryCommandStack
from cranioz.application.commands.transaction import InMemoryTransactionManager
from cranioz.application.event_bus import EventBus
from cranioz.application.importing.contracts import ImportMetadata
from cranioz.application.scene.commands.scene_commands import (
    ClearParentCommand,
    CreateGroupCommand,
    DeleteObjectCommand,
    DuplicateObjectCommand,
    RenameObjectCommand,
    RestoreObjectCommand,
    SetObjectLockCommand,
    SetObjectVisibilityCommand,
    SetParentCommand,
    TransformObjectCommand,
)
from cranioz.application.scene.handlers.scene_handlers import (
    ClearParentHandler,
    CreateGroupHandler,
    DeleteObjectHandler,
    DuplicateObjectHandler,
    RenameObjectHandler,
    RestoreObjectHandler,
    SetObjectLockHandler,
    SetObjectVisibilityHandler,
    SetParentHandler,
    TransformObjectHandler,
)
from cranioz.domain.scene.domain_object_store import (
    DomainObjectStore,
    ObjectNotFound,
)
from cranioz.domain.scene.object_classification import ObjectClassification
from cranioz.domain.scene.object_group import ObjectGroup
from cranioz.domain.scene.scene import Scene
from cranioz.domain.scene.transform import Transform, Vector3


def _classification() -> ObjectClassification:
    return ObjectClassification(category="scans", subcategory="arches")


def _make_store_with_object(
    object_id: str = "obj.1", display_name: str = "Object 1"
) -> DomainObjectStore:
    store = DomainObjectStore()
    store.add(object_id, object(), display_name=display_name, classification=_classification())
    return store


def _make_scene_with_object(object_id: str = "obj.1") -> Scene:
    scene = Scene()
    scene.add_object(object_id)
    return scene


# ----- Rename -----


def test_rename_handler_success_and_compensation() -> None:
    store = _make_store_with_object("obj.1", "Object 1")
    handler = RenameObjectHandler(store)

    result = handler.handle(
        RenameObjectCommand(
            object_id="obj.1",
            old_display_name="Object 1",
            new_display_name="Renamed",
        )
    )
    assert isinstance(result, CommandResult)
    assert store.get_record("obj.1").display_name == "Renamed"

    compensating = result.compensating
    assert compensating is not None
    handler2 = RenameObjectHandler(store)
    handler2.handle(compensating)
    assert store.get_record("obj.1").display_name == "Object 1"


def test_rename_handler_object_not_found() -> None:
    store = DomainObjectStore()
    handler = RenameObjectHandler(store)
    with pytest.raises(ObjectNotFound):
        handler.handle(
            RenameObjectCommand(
                object_id="missing",
                old_display_name="x",
                new_display_name="y",
            )
        )


# ----- Visibility -----


def test_set_visibility_handler_success_and_compensation() -> None:
    store = _make_store_with_object("obj.1")
    handler = SetObjectVisibilityHandler(store)

    result = handler.handle(
        SetObjectVisibilityCommand(object_id="obj.1", old_visible=True, new_visible=False)
    )
    assert store.get_record("obj.1").visible is False

    compensating = result.compensating
    assert compensating is not None
    handler2 = SetObjectVisibilityHandler(store)
    handler2.handle(compensating)
    assert store.get_record("obj.1").visible is True


# ----- Lock -----


def test_set_lock_handler_success_and_compensation() -> None:
    store = _make_store_with_object("obj.1")
    handler = SetObjectLockHandler(store)

    result = handler.handle(
        SetObjectLockCommand(object_id="obj.1", old_locked=False, new_locked=True)
    )
    assert store.get_record("obj.1").manipulation_locked is True

    compensating = result.compensating
    assert compensating is not None
    handler2 = SetObjectLockHandler(store)
    handler2.handle(compensating)
    assert store.get_record("obj.1").manipulation_locked is False


# ----- Delete / Restore -----


def test_delete_handler_removes_from_store_and_scene() -> None:
    store = _make_store_with_object("obj.1")
    scene = _make_scene_with_object("obj.1")
    handler = DeleteObjectHandler(scene, store)

    result = handler.handle(DeleteObjectCommand(object_id="obj.1"))
    assert not store.contains("obj.1")
    assert not scene.contains("obj.1")

    compensating = result.compensating
    assert compensating is not None
    assert isinstance(compensating, RestoreObjectCommand)
    assert compensating.snapshot.object_id == "obj.1"


def test_delete_handler_compensation_restores() -> None:
    store = _make_store_with_object("obj.1", "Object 1")
    scene = _make_scene_with_object("obj.1")
    handler = DeleteObjectHandler(scene, store)

    result = handler.handle(DeleteObjectCommand(object_id="obj.1"))
    restore_handler = RestoreObjectHandler(scene, store)
    restore_handler.handle(result.compensating)

    assert store.contains("obj.1")
    assert scene.contains("obj.1")
    assert store.get_record("obj.1").display_name == "Object 1"


def test_delete_handler_compensation_restores_hierarchy_and_relationships() -> None:
    store = _make_store_with_object("parent", "Parent")
    store.add("child", object(), display_name="Child")
    scene = Scene()
    scene.add_object("parent")
    scene.add_object("child")
    scene.set_parent("child", "parent")
    scene.set_transform("child", Transform.identity())

    handler = DeleteObjectHandler(scene, store)
    result = handler.handle(DeleteObjectCommand(object_id="parent"))
    restore_handler = RestoreObjectHandler(scene, store)
    restore_handler.handle(result.compensating)

    assert store.contains("parent")
    assert store.contains("child")
    assert scene.contains("parent")
    assert scene.contains("child")
    assert scene.get_parent("child") == "parent"


def test_delete_handler_object_not_found() -> None:
    store = DomainObjectStore()
    scene = Scene()
    handler = DeleteObjectHandler(scene, store)
    with pytest.raises(ObjectNotFound):
        handler.handle(DeleteObjectCommand(object_id="missing"))


# ----- Duplicate -----


def test_duplicate_handler_creates_new_record_and_member() -> None:
    store = _make_store_with_object("src", "Source")
    scene = _make_scene_with_object("src")
    handler = DuplicateObjectHandler(scene, store)

    new_id = "dup.1"
    result = handler.handle(
        DuplicateObjectCommand(
            source_object_id="src",
            new_object_id=new_id,
            new_display_name="Source (copy)",
        )
    )
    assert store.contains(new_id)
    assert scene.contains(new_id)
    assert store.get_record(new_id).display_name == "Source (copy)"
    assert store.get_record(new_id).classification == _classification()

    compensating = result.compensating
    assert compensating is not None
    assert isinstance(compensating, DeleteObjectCommand)
    assert compensating.object_id == new_id


def test_duplicate_handler_compensation_removes_duplicate() -> None:
    store = _make_store_with_object("src", "Source")
    scene = _make_scene_with_object("src")
    handler = DuplicateObjectHandler(scene, store)

    result = handler.handle(
        DuplicateObjectCommand(
            source_object_id="src",
            new_object_id="dup.1",
            new_display_name="Source (copy)",
        )
    )
    delete_handler = DeleteObjectHandler(scene, store)
    delete_handler.handle(result.compensating)

    assert not store.contains("dup.1")
    assert not scene.contains("dup.1")
    assert store.contains("src")
    assert scene.contains("src")


def test_duplicate_handler_source_missing() -> None:
    store = DomainObjectStore()
    scene = Scene()
    handler = DuplicateObjectHandler(scene, store)
    with pytest.raises(ObjectNotFound):
        handler.handle(
            DuplicateObjectCommand(
                source_object_id="missing",
                new_object_id="dup.1",
                new_display_name="Dup",
            )
        )


# ----- Import metadata preservation -----


def _provenance_metadata() -> ImportMetadata:
    return ImportMetadata(
        source_name="arch.stl",
        source_format="stl",
        source_reference="/data/scans/arch.stl",
        imported_at=datetime(2026, 12, 7, tzinfo=UTC),
    )


def test_restore_handler_preserves_import_metadata() -> None:
    store = DomainObjectStore()
    scene = Scene()
    store.add(
        "obj.1",
        object(),
        display_name="Object 1",
        classification=_classification(),
        import_metadata=_provenance_metadata(),
    )
    scene.add_object("obj.1")
    handler = DeleteObjectHandler(scene, store)
    result = handler.handle(DeleteObjectCommand(object_id="obj.1"))

    restore_handler = RestoreObjectHandler(scene, store)
    restore_handler.handle(result.compensating)

    assert store.contains("obj.1")
    assert scene.contains("obj.1")
    record = store.get_record("obj.1")
    assert record.import_metadata is not None
    assert record.import_metadata.source_reference == "/data/scans/arch.stl"
    assert record.import_metadata.source_name == "arch.stl"


def test_duplicate_handler_preserves_import_metadata() -> None:
    store = DomainObjectStore()
    scene = Scene()
    store.add(
        "src",
        object(),
        display_name="Source",
        classification=_classification(),
        import_metadata=_provenance_metadata(),
    )
    scene.add_object("src")
    handler = DuplicateObjectHandler(scene, store)

    result = handler.handle(
        DuplicateObjectCommand(
            source_object_id="src",
            new_object_id="dup.1",
            new_display_name="Source (copy)",
        )
    )
    assert store.contains("dup.1")
    assert scene.contains("dup.1")
    record = store.get_record("dup.1")
    assert record.import_metadata is not None
    assert record.import_metadata.source_reference == "/data/scans/arch.stl"
    assert record.import_metadata.source_name == "arch.stl"

    compensating = result.compensating
    assert compensating is not None
    assert isinstance(compensating, DeleteObjectCommand)
    assert compensating.object_id == "dup.1"


# ----- Create group -----


def test_create_group_handler_adds_group_to_store_and_scene() -> None:
    store = DomainObjectStore()
    scene = Scene()
    handler = CreateGroupHandler(scene, store)

    result = handler.handle(
        CreateGroupCommand(scene_id="scene", group_id="group.1", display_name="Group")
    )

    assert scene.contains("group.1")
    assert store.contains("group.1")
    record = store.get_record("group.1")
    assert record.display_name == "Group"
    assert record.classification == ObjectClassification(category="group", subcategory="group")
    assert isinstance(record.payload, ObjectGroup)
    assert result.compensating is not None
    assert isinstance(result.compensating, DeleteObjectCommand)

    DeleteObjectHandler(scene, store).handle(result.compensating)
    assert not scene.contains("group.1")
    assert not store.contains("group.1")


def test_create_group_handler_rolls_back_store_when_scene_add_fails() -> None:
    class _FailingScene(Scene):
        def add_object(self, object_id: str) -> None:
            raise RuntimeError("scene failure")

    store = DomainObjectStore()
    scene = _FailingScene()
    handler = CreateGroupHandler(scene, store)

    with pytest.raises(RuntimeError, match="scene failure"):
        handler.handle(
            CreateGroupCommand(scene_id="scene", group_id="group.1", display_name="Group")
        )

    assert not store.contains("group.1")


# ----- Clear parent -----


def test_clear_parent_handler_success_and_compensation() -> None:
    store = _make_store_with_object("parent", "Parent")
    store.add("child", object(), display_name="Child")
    scene = Scene()
    scene.add_object("parent")
    scene.add_object("child")
    scene.set_parent("child", "parent")
    handler = ClearParentHandler(scene)

    result = handler.handle(ClearParentCommand(scene_id="scene", child_id="child"))
    assert scene.get_parent("child") is None

    compensating = result.compensating
    assert compensating is not None
    handler2 = SetParentHandler(scene)
    handler2.handle(compensating)
    assert scene.get_parent("child") == "parent"


def test_clear_parent_handler_already_root() -> None:
    scene = Scene()
    scene.add_object("root")
    handler = ClearParentHandler(scene)
    result = handler.handle(ClearParentCommand(scene_id="scene", child_id="root"))
    assert result is None or result.compensating is None


# ----- Set parent compensation -----


def test_set_parent_handler_compensation() -> None:
    store = _make_store_with_object("a", "A")
    store.add("b", object(), display_name="B")
    scene = Scene()
    scene.add_object("a")
    scene.add_object("b")
    handler = SetParentHandler(scene)

    result = handler.handle(SetParentCommand(scene_id="scene", child_id="b", parent_id="a"))
    assert scene.get_parent("b") == "a"

    compensating = result.compensating
    assert compensating is not None
    assert isinstance(compensating, ClearParentCommand)
    handler2 = ClearParentHandler(scene)
    handler2.handle(compensating)
    assert scene.get_parent("b") is None


# ----- Transform lock enforcement -----


def test_transform_handler_rejects_locked_object() -> None:
    store = _make_store_with_object("obj.1")
    store.update_record("obj.1", manipulation_locked=True)
    scene = _make_scene_with_object("obj.1")
    handler = TransformObjectHandler(scene, store)

    with pytest.raises(CommandDispatchError):
        handler.handle(
            TransformObjectCommand(
                scene_id=scene.scene_id,
                object_id="obj.1",
                transform=Transform(translation=Vector3(x=5.0)),
            )
        )

    assert scene.get_transform("obj.1").is_identity()


def test_transform_handler_allows_unlocked_object() -> None:
    store = _make_store_with_object("obj.1")
    scene = _make_scene_with_object("obj.1")
    handler = TransformObjectHandler(scene, store)
    target = Transform(translation=Vector3(x=5.0))

    handler.handle(
        TransformObjectCommand(
            scene_id=scene.scene_id,
            object_id="obj.1",
            transform=target,
        )
    )

    assert scene.get_transform("obj.1") == target


# ----- Integration: executor + bus + stack -----


def _build_executor() -> tuple[CommandExecutor, InMemoryCommandBus]:
    bus = InMemoryCommandBus()
    stack = InMemoryCommandStack()
    executor = CommandExecutor(
        command_bus=bus,
        command_stack=stack,
        event_bus=EventBus(),
        transaction_manager=InMemoryTransactionManager(),
    )
    return executor, bus


def test_integration_rename_via_executor_undo_redo() -> None:
    executor, bus = _build_executor()
    store = _make_store_with_object("obj.1", "Object 1")
    bus.register(RenameObjectCommand, RenameObjectHandler(store))

    executor.dispatch(
        RenameObjectCommand(
            object_id="obj.1",
            old_display_name="Object 1",
            new_display_name="Renamed",
        )
    )
    assert store.get_record("obj.1").display_name == "Renamed"
    assert executor.can_undo() is True

    executor.undo()
    assert store.get_record("obj.1").display_name == "Object 1"
    assert executor.can_redo() is True

    executor.redo()
    assert store.get_record("obj.1").display_name == "Renamed"
    assert executor.can_undo() is True
