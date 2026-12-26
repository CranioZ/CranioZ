"""Tests for material commands, session lifecycle, and undo/redo."""

from dataclasses import replace
from uuid import UUID

import pytest

from cranioz.application.commands.base import CommandDispatchError
from cranioz.application.commands.executor import CommandExecutor
from cranioz.application.commands.in_memory_bus import InMemoryCommandBus
from cranioz.application.commands.stack import InMemoryCommandStack
from cranioz.application.commands.transaction import InMemoryTransactionManager
from cranioz.application.event_bus import EventBus
from cranioz.application.material.identity import new_project_material_id
from cranioz.application.material.persistence import MaterialPersistedState
from cranioz.application.material.session import ProjectMaterialSession
from cranioz.domain.material.assignment import MaterialAssignment
from cranioz.domain.material.classification import MaterialClassification
from cranioz.domain.material.definition import (
    MaterialDefinition,
    MaterialOrigin,
    MaterialProvenance,
    VisualProperties,
)
from cranioz.domain.material.errors import (
    BuiltInMaterialImmutable,
    MaterialRevisionConflict,
)
from cranioz.domain.project.project_id import ProjectId
from cranioz.domain.scene.domain_object_store import DomainObjectStore


class _InMemoryMaterialPersistence:
    def __init__(self) -> None:
        self._project_id: ProjectId | None = None
        self._data: dict[str, MaterialPersistedState] = {}
        self.save_library_calls = 0
        self.save_assignment_calls = 0
        self.write_log: list[tuple[str, tuple[str, ...]]] = []

    def set_project(self, project_id: ProjectId) -> None:
        self._project_id = project_id

    def load(self) -> MaterialPersistedState:
        assert self._project_id is not None
        return self._data.get(self._project_id.value, MaterialPersistedState())

    def save_library(self, definitions: tuple[MaterialDefinition, ...]) -> None:
        assert self._project_id is not None
        current = self.load()
        self._data[self._project_id.value] = replace(
            current,
            definitions=definitions,
        )
        self.save_library_calls += 1
        self.write_log.append(("library", tuple(definition.id for definition in definitions)))

    def save_assignments(
        self,
        assignments: tuple[MaterialAssignment, ...],
        recovery_snapshots: tuple[MaterialDefinition, ...],
    ) -> None:
        assert self._project_id is not None
        current = self.load()
        self._data[self._project_id.value] = replace(
            current,
            assignments=assignments,
            recovery_snapshots=recovery_snapshots,
        )
        self.save_assignment_calls += 1
        self.write_log.append(
            (
                "assignments",
                tuple(
                    assignment.material_id
                    for assignment in assignments
                    if assignment.material_id is not None
                ),
            )
        )

    def clear(self) -> None:
        self._project_id = None


def _definition(material_id: str = "material.custom") -> MaterialDefinition:
    return MaterialDefinition(
        id=material_id,
        name="Custom Material",
        description="Project-defined test material.",
        classification=MaterialClassification(("Polymer", "Custom")),
        visual_properties=VisualProperties(),
        provenance=MaterialProvenance(origin=MaterialOrigin.PROJECT),
    )


def _build_session(
    persistence: _InMemoryMaterialPersistence,
) -> tuple[
    ProjectMaterialSession,
    DomainObjectStore,
    CommandExecutor,
]:
    bus = InMemoryCommandBus()
    stack = InMemoryCommandStack()
    executor = CommandExecutor(
        command_bus=bus,
        command_stack=stack,
        event_bus=EventBus(),
        transaction_manager=InMemoryTransactionManager(),
    )
    store = DomainObjectStore()
    session = ProjectMaterialSession(
        object_store=store,
        dispatcher=executor,
        persistence=persistence,
        command_bus=bus,
    )
    session.open(ProjectId("project.material"))
    return session, store, executor


def test_update_undo_and_redo_keep_revision_chronology() -> None:
    persistence = _InMemoryMaterialPersistence()
    session, _store, executor = _build_session(persistence)
    service = session.service
    created = service.create_definition(_definition())

    updated = service.update_definition(
        replace(created, name="Updated Material"),
        expected_revision=0,
    )
    assert updated.revision == 1
    current = service.get_definition(updated.id)
    assert current is not None
    assert current.name == "Updated Material"

    executor.undo()
    restored = service.get_definition(updated.id)
    assert restored is not None
    assert restored.name == "Custom Material"
    assert restored.revision == 2

    executor.redo()
    redone = service.get_definition(updated.id)
    assert redone is not None
    assert redone.name == "Updated Material"
    assert redone.revision == 3


def test_stale_update_is_rejected_without_overwriting() -> None:
    persistence = _InMemoryMaterialPersistence()
    session, _store, _executor = _build_session(persistence)
    service = session.service
    created = service.create_definition(_definition())
    service.update_definition(replace(created, name="First"), expected_revision=0)

    with pytest.raises(MaterialRevisionConflict):
        service.update_definition(
            replace(created, name="Stale"),
            expected_revision=0,
        )

    current = service.get_definition(created.id)
    assert current is not None
    assert current.name == "First"
    assert current.revision == 1


def test_builtin_is_immutable_and_can_be_duplicated() -> None:
    persistence = _InMemoryMaterialPersistence()
    session, _store, _executor = _build_session(persistence)
    service = session.service

    bone = service.get_definition("builtin.material.bone")
    assert bone is not None
    with pytest.raises(BuiltInMaterialImmutable):
        service.update_definition(replace(bone, name="Changed"), expected_revision=0)
    with pytest.raises(BuiltInMaterialImmutable):
        service.delete_definition(bone.id)

    duplicate = service.duplicate_definition(
        bone.id,
        "project.material.bone",
        "Project Bone",
    )
    assert duplicate.id == "project.material.bone"
    assert duplicate.provenance is not None
    assert duplicate.provenance.origin is MaterialOrigin.PROJECT
    assert duplicate.provenance.derived_from == f"{bone.id}@{bone.version}"


def test_delete_is_blocked_until_assignment_is_removed() -> None:
    persistence = _InMemoryMaterialPersistence()
    session, store, _executor = _build_session(persistence)
    store.add("object.mandible", object())
    service = session.service
    created = service.create_definition(_definition())
    service.assign_material("object.mandible", created.id)

    with pytest.raises(CommandDispatchError) as error:
        service.delete_definition(created.id)
    assert error.value.__cause__ is not None

    service.remove_assignment("object.mandible")
    service.delete_definition(created.id)
    assert service.get_definition(created.id) is None


def test_assignment_and_delete_commands_are_undoable() -> None:
    persistence = _InMemoryMaterialPersistence()
    session, store, executor = _build_session(persistence)
    store.add("object.mandible", object())
    service = session.service
    created = service.create_definition(_definition())

    service.assign_material("object.mandible", created.id)
    assert store.get_record("object.mandible").material_id == created.id
    executor.undo()
    assert store.get_record("object.mandible").material_id is None
    executor.redo()
    assert store.get_record("object.mandible").material_id == created.id

    service.remove_assignment("object.mandible")
    service.delete_definition(created.id)
    assert service.get_definition(created.id) is None

    executor.undo()
    assert service.get_definition(created.id) is not None
    executor.redo()
    assert service.get_definition(created.id) is None


def test_session_persists_and_restores_definitions_and_assignments() -> None:
    persistence = _InMemoryMaterialPersistence()
    session, store, _executor = _build_session(persistence)
    store.add("object.plate", object())
    created = session.service.create_definition(_definition())
    session.service.assign_material("object.plate", created.id)

    session.close()
    assert persistence.write_log[:2] == [
        ("library", (created.id,)),
        ("assignments", (created.id,)),
    ]
    reopened, reopened_store, _reopened_executor = _build_session(persistence)
    reopened_store.add("object.plate", object())

    assert reopened.service.get_definition(created.id) == created
    assignment = reopened.service.get_assignment("object.plate")
    assert assignment is not None
    assert assignment.material_id == created.id
    assert assignment.material_version == created.version
    assert reopened_store.get_record("object.plate").material_id == created.id
    assert reopened_store.get_record("object.plate").material_version == created.version
    assert persistence.save_library_calls == 1
    assert persistence.save_assignment_calls == 1
    reopened.close()


def test_pending_assignment_is_attached_when_object_is_rehydrated() -> None:
    persistence = _InMemoryMaterialPersistence()
    persistence.set_project(ProjectId("project.material"))
    definition = _definition()
    persistence._data["project.material"] = MaterialPersistedState(
        definitions=(definition,),
        assignments=(
            MaterialAssignment(
                "object.plate",
                definition.id,
                material_version=definition.version,
            ),
        ),
    )
    persistence.clear()
    session, store, _executor = _build_session(persistence)

    store.add("object.plate", object())

    assert store.get_record("object.plate").material_id == definition.id
    assert store.get_record("object.plate").material_version == definition.version
    session.close()


def test_builtin_recovery_snapshot_survives_catalog_removal() -> None:
    persistence = _InMemoryMaterialPersistence()
    persistence.set_project(ProjectId("project.material"))
    removed_builtin = replace(
        _definition("builtin.material.removed"),
        provenance=MaterialProvenance(origin=MaterialOrigin.BUILT_IN),
        version=4,
    )
    persistence._data["project.material"] = MaterialPersistedState(
        assignments=(
            MaterialAssignment(
                "object.plate",
                removed_builtin.id,
                material_version=removed_builtin.version,
            ),
        ),
        recovery_snapshots=(removed_builtin,),
    )
    persistence.clear()
    session, _store, _executor = _build_session(persistence)

    recovered = session.service.get_definition(
        removed_builtin.id,
        version=removed_builtin.version,
    )

    assert recovered == removed_builtin
    session.close()


def test_session_saves_builtin_recovery_snapshot_with_assignment() -> None:
    persistence = _InMemoryMaterialPersistence()
    session, store, _executor = _build_session(persistence)
    store.add("object.plate", object())
    bone = session.service.get_definition("builtin.material.bone")
    assert bone is not None

    session.service.assign_material("object.plate", bone.id)
    session.close()
    persistence.set_project(ProjectId("project.material"))
    state = persistence.load()

    assert state.assignments == (
        MaterialAssignment(
            "object.plate",
            bone.id,
            material_version=bone.version,
        ),
    )
    assert state.recovery_snapshots == (bone,)


def test_session_preserves_referential_integrity_across_two_files() -> None:
    persistence = _InMemoryMaterialPersistence()
    session, store, _executor = _build_session(persistence)
    store.add("object.plate", object())
    created = session.service.create_definition(_definition())
    session.service.assign_material("object.plate", created.id)
    session.close()
    persistence.write_log.clear()

    reopened, reopened_store, _reopened_executor = _build_session(persistence)
    reopened_store.add("object.plate", object())
    reopened.service.remove_assignment("object.plate")
    reopened.service.delete_definition(created.id)
    reopened.close()

    assert persistence.write_log == [
        ("library", (created.id,)),
        ("assignments", ()),
        ("library", ()),
    ]


def test_service_reports_objects_referencing_a_material() -> None:
    persistence = _InMemoryMaterialPersistence()
    session, store, _executor = _build_session(persistence)
    store.add("object.mandible", object())
    store.add("object.plate", object())
    service = session.service
    created = service.create_definition(_definition())

    service.assign_material("object.mandible", created.id)
    service.assign_material("object.plate", created.id)

    assert service.list_referencing_object_ids(created.id) == (
        "object.mandible",
        "object.plate",
    )

    service.remove_assignment("object.plate")
    assert service.list_referencing_object_ids(created.id) == ("object.mandible",)


def test_project_material_ids_retry_after_collision(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    first = UUID(int=1)
    second = UUID(int=2)
    values = iter((first, second))
    monkeypatch.setattr(
        "cranioz.application.material.identity.uuid.uuid4",
        lambda: next(values),
    )

    generated = new_project_material_id({f"material.{first.hex}"})

    assert generated == f"material.{second.hex}"
