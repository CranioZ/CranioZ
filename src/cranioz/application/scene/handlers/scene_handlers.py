"""Scene CommandHandlers.

Each Handler:
1. Validates the Command (delegated to the domain).
2. Mutates the Scene.
3. Publishes events (delegated to CommandExecutor, which publishes
   after commit).

For the first version, the Handlers receive the Scene directly. A
future version will use a SceneRepository (Project-scoped).

The legacy ``ImportDicomSeriesHandler`` was removed in Slice 4B.3.4.
DICOM imports now flow through the unified
``ImportApplicationService`` and the shared ``volume.dicom`` handler,
committing via ``ImportObjectHandler`` (import_objects.md §18).
"""

from __future__ import annotations

import contextlib
import logging
from dataclasses import dataclass

from cranioz.application.commands.base import CommandDispatchError, CommandResult
from cranioz.application.scene.commands.scene_commands import (
    AddObjectToSceneCommand,
    AddRelationshipCommand,
    ClearParentCommand,
    CreateGroupCommand,
    DeleteObjectCommand,
    DuplicateObjectCommand,
    ImportObjectCommand,
    ObjectDeleteSnapshot,
    RemoveObjectFromSceneCommand,
    RenameObjectCommand,
    RestoreObjectCommand,
    SetObjectColorCommand,
    SetObjectLockCommand,
    SetObjectOpacityCommand,
    SetObjectTagsCommand,
    SetObjectVisibilityCommand,
    SetParentCommand,
    TransformObjectCommand,
)
from cranioz.domain.scene.domain_object_store import (
    DomainObjectStore,
    ObjectAlreadyExists,
)
from cranioz.domain.scene.object_classification import ObjectClassification
from cranioz.domain.scene.object_group import ObjectGroup
from cranioz.domain.scene.scene import ObjectNotInScene, Scene
from cranioz.domain.scene.transform import Transform

_logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class SceneObjectAdded:
    """A new object has been added to the Scene.

    This event is published by the CommandExecutor *after* the
    transaction commits (ADR-0007 §2.4). The Handler does not
    publish directly.
    """

    scene_id: str
    object_id: str
    kind: str


class AddObjectToSceneHandler:
    def __init__(self, scene: Scene) -> None:
        self._scene = scene

    def handle(self, command: AddObjectToSceneCommand) -> None:
        self._scene.add_object(command.object_id)
        _logger.info(
            "Scene object added: scene_id=%s object_id=%s",
            self._scene.scene_id,
            command.object_id,
        )


class RemoveObjectFromSceneHandler:
    def __init__(self, scene: Scene) -> None:
        self._scene = scene

    def handle(self, command: RemoveObjectFromSceneCommand) -> None:
        self._scene.remove_object(command.object_id)
        _logger.info(
            "Scene object removed: scene_id=%s object_id=%s",
            self._scene.scene_id,
            command.object_id,
        )


class SetParentHandler:
    def __init__(self, scene: Scene) -> None:
        self._scene = scene

    def handle(self, command: SetParentCommand) -> CommandResult | None:
        old_parent_id = command.old_parent_id
        if old_parent_id is None:
            try:
                old_parent_id = self._scene.get_parent(command.child_id)
            except ObjectNotInScene:
                old_parent_id = None
        self._scene.set_parent(command.child_id, command.parent_id)
        _logger.info(
            "Scene parent changed: scene_id=%s child_id=%s parent_id=%s",
            self._scene.scene_id,
            command.child_id,
            command.parent_id,
        )
        if old_parent_id is None:
            return CommandResult(
                compensating=ClearParentCommand(
                    scene_id=command.scene_id, child_id=command.child_id
                )
            )
        return CommandResult(
            compensating=SetParentCommand(
                scene_id=command.scene_id,
                child_id=command.child_id,
                parent_id=old_parent_id,
            )
        )


class TransformObjectHandler:
    def __init__(self, scene: Scene, store: DomainObjectStore) -> None:
        self._scene = scene
        self._store = store

    def handle(self, command: TransformObjectCommand) -> CommandResult:
        # Transformability constraint (transform_editor.md §13): a locked
        # object must not be transformed.
        if self._store.contains(command.object_id):
            record = self._store.get_record(command.object_id)
            if record.manipulation_locked:
                raise CommandDispatchError(
                    f"Transform rejected for object {command.object_id}: "
                    "the object is locked for manipulation.",
                    command_id=command.command_id,
                    command_type=command.__class__.__name__,
                )

        # Optimistic concurrency: reject if the current transform no
        # longer matches the expected base state (transform_editor.md §9.2).
        current = self._scene.get_transform(command.object_id)
        if current != command.expected_transform:
            raise CommandDispatchError(
                f"Transform conflict for object {command.object_id}: "
                "the base state has changed since the operation was prepared.",
                command_id=command.command_id,
                command_type=command.__class__.__name__,
            )

        previous = self._scene.get_transform(command.object_id)
        self._scene.set_transform(command.object_id, command.transform)
        _logger.info(
            "Scene object transformed: scene_id=%s object_id=%s",
            self._scene.scene_id,
            command.object_id,
        )
        return CommandResult(
            compensating=TransformObjectCommand(
                scene_id=command.scene_id,
                object_id=command.object_id,
                transform=previous,
                expected_transform=command.transform,
            )
        )


class AddRelationshipHandler:
    def __init__(self, scene: Scene) -> None:
        self._scene = scene

    def handle(self, command: AddRelationshipCommand) -> None:
        self._scene.add_relationship(command.relationship)
        _logger.info(
            "Scene relationship added: scene_id=%s source_id=%s target_id=%s",
            self._scene.scene_id,
            command.relationship.source_id,
            command.relationship.target_id,
        )


class ImportObjectHandler:
    """Commit a prepared import into the store and the Scene.

    The store insertion happens first. If the Scene incorporation
    raises, the store insertion is compensated and the error is
    re-raised. This keeps store and Scene consistent even though the
    Transaction contract does not expose cross-aggregate compensation.

    The command's ``import_metadata`` is propagated to
    ``DomainObjectStore.add()`` so the provenance (source reference,
    timestamp, hash, ...) is retained on ``StoredObject``.

    See import_objects.md §26, §29.
    """

    def __init__(self, scene: Scene, store: DomainObjectStore) -> None:
        self._scene = scene
        self._store = store

    def handle(self, command: ImportObjectCommand) -> None:
        self._store.add(
            command.object_id,
            command.payload,
            display_name=command.display_name,
            classification=command.classification,
            import_metadata=command.import_metadata,
            tags=command.tags,
        )
        try:
            self._scene.add_object(command.object_id)
        except Exception:
            self._store.remove(command.object_id)
            raise
        _logger.info(
            "Imported object committed: scene_id=%s object_id=%s",
            self._scene.scene_id,
            command.object_id,
        )


class CreateGroupHandler:
    """Create an organizational group object in the store and Scene.

    Reversible: the compensating command deletes the group (children
    are detached by ``Scene.remove_object``).
    """

    def __init__(self, scene: Scene, store: DomainObjectStore) -> None:
        self._scene = scene
        self._store = store

    def handle(self, command: CreateGroupCommand) -> CommandResult:
        classification = ObjectClassification(category="group", subcategory="group")
        self._store.add(
            command.group_id,
            ObjectGroup(),
            display_name=command.display_name,
            classification=classification,
        )
        try:
            self._scene.add_object(command.group_id)
        except Exception:
            self._store.remove(command.group_id)
            raise
        _logger.info(
            "Object group created: scene_id=%s group_id=%s",
            self._scene.scene_id,
            command.group_id,
        )
        return CommandResult(compensating=DeleteObjectCommand(object_id=command.group_id))


class RenameObjectHandler:
    """Renomeia um objeto armazenado (apenas campo de apresentação)."""

    def __init__(self, store: DomainObjectStore) -> None:
        self._store = store

    def handle(self, command: RenameObjectCommand) -> CommandResult:
        record = self._store.get_record(command.object_id)
        self._store.update_record(command.object_id, display_name=command.new_display_name)
        _logger.info(
            "Object renamed: object_id=%s name=%s -> %s",
            command.object_id,
            record.display_name,
            command.new_display_name,
        )
        return CommandResult(
            compensating=RenameObjectCommand(
                object_id=command.object_id,
                old_display_name=command.new_display_name,
                new_display_name=record.display_name,
            )
        )


class SetObjectVisibilityHandler:
    """Altera a visibilidade de um objeto armazenado."""

    def __init__(self, store: DomainObjectStore) -> None:
        self._store = store

    def handle(self, command: SetObjectVisibilityCommand) -> CommandResult:
        record = self._store.get_record(command.object_id)
        self._store.update_record(command.object_id, visible=command.new_visible)
        _logger.info(
            "Object visibility changed: object_id=%s visible=%s",
            command.object_id,
            command.new_visible,
        )
        return CommandResult(
            compensating=SetObjectVisibilityCommand(
                object_id=command.object_id,
                old_visible=command.new_visible,
                new_visible=record.visible,
            )
        )


class SetObjectLockHandler:
    """Altera o bloqueio de manipulação de um objeto armazenado."""

    def __init__(self, store: DomainObjectStore) -> None:
        self._store = store

    def handle(self, command: SetObjectLockCommand) -> CommandResult:
        record = self._store.get_record(command.object_id)
        self._store.update_record(command.object_id, manipulation_locked=command.new_locked)
        _logger.info(
            "Object lock changed: object_id=%s locked=%s",
            command.object_id,
            command.new_locked,
        )
        return CommandResult(
            compensating=SetObjectLockCommand(
                object_id=command.object_id,
                old_locked=command.new_locked,
                new_locked=record.manipulation_locked,
            )
        )


class SetObjectOpacityHandler:
    """Change the presentation opacity of a stored object."""

    def __init__(self, store: DomainObjectStore) -> None:
        self._store = store

    def handle(self, command: SetObjectOpacityCommand) -> CommandResult:
        record = self._store.get_record(command.object_id)
        self._store.update_record(command.object_id, opacity=command.new_opacity)
        _logger.info(
            "Object opacity changed: object_id=%s opacity=%s",
            command.object_id,
            command.new_opacity,
        )
        return CommandResult(
            compensating=SetObjectOpacityCommand(
                object_id=command.object_id,
                old_opacity=command.new_opacity,
                new_opacity=record.opacity,
            )
        )


class SetObjectColorHandler:
    """Change the display color override of a stored object."""

    def __init__(self, store: DomainObjectStore) -> None:
        self._store = store

    def handle(self, command: SetObjectColorCommand) -> CommandResult:
        record = self._store.get_record(command.object_id)
        self._store.update_record(command.object_id, color=command.new_color)
        _logger.info(
            "Object color changed: object_id=%s color=%s",
            command.object_id,
            command.new_color,
        )
        return CommandResult(
            compensating=SetObjectColorCommand(
                object_id=command.object_id,
                old_color=command.new_color,
                new_color=record.color,
            )
        )


class SetObjectTagsHandler:
    """Change the organizational tags of a stored object."""

    def __init__(self, store: DomainObjectStore) -> None:
        self._store = store

    def handle(self, command: SetObjectTagsCommand) -> CommandResult:
        record = self._store.get_record(command.object_id)
        self._store.update_record(command.object_id, tags=command.new_tags)
        _logger.info(
            "Object tags changed: object_id=%s tags=%s",
            command.object_id,
            command.new_tags,
        )
        return CommandResult(
            compensating=SetObjectTagsCommand(
                object_id=command.object_id,
                old_tags=command.new_tags,
                new_tags=record.tags,
            )
        )


class DeleteObjectHandler:
    """Remove um objeto da Scene e do DomainObjectStore.

    Captura o snapshot do estado atual antes da remoção para que a
    operação seja reversível via ``RestoreObjectCommand``.
    """

    def __init__(self, scene: Scene, store: DomainObjectStore) -> None:
        self._scene = scene
        self._store = store

    def handle(self, command: DeleteObjectCommand) -> CommandResult:
        record = self._store.get_record(command.object_id)

        parent_id: str | None = None
        transform = Transform.identity()
        try:
            parent_id = self._scene.get_parent(command.object_id)
        except ObjectNotInScene:
            parent_id = None
        try:
            transform = self._scene.get_transform(command.object_id)
        except ObjectNotInScene:
            transform = Transform.identity()

        relationships = tuple(
            rel
            for rel in self._scene.list_relationships()
            if command.object_id in (rel.source_id, rel.target_id)
        )
        child_parents = tuple(
            (child_id, self._scene.get_parent(child_id))
            for child_id in self._scene.iter_children(command.object_id)
        )

        snapshot = ObjectDeleteSnapshot(
            object_id=command.object_id,
            record=record,
            parent_id=parent_id,
            transform=transform,
            relationships=relationships,
            child_parents=child_parents,
        )

        with contextlib.suppress(ObjectNotInScene):
            self._scene.remove_object(command.object_id)
        self._store.remove(command.object_id)

        _logger.info(
            "Object deleted: object_id=%s",
            command.object_id,
        )
        return CommandResult(compensating=RestoreObjectCommand(snapshot=snapshot))


class RestoreObjectHandler:
    """Restaura um objeto previamente excluído a partir de um snapshot.

    Reinsere o registro no store e o membro na Scene, restaurando
    hierarquia, transform e relacionamentos capturados no snapshot.
    """

    def __init__(self, scene: Scene, store: DomainObjectStore) -> None:
        self._scene = scene
        self._store = store

    def handle(self, command: RestoreObjectCommand) -> None:
        snapshot = command.snapshot
        object_id = snapshot.object_id
        record = snapshot.record

        if self._store.contains(object_id):
            raise ObjectAlreadyExists(f"object already exists: {object_id!r}")
        self._store.add(
            object_id,
            record.payload,
            display_name=record.display_name,
            classification=record.classification,
            visible=record.visible,
            color=record.color,
            manipulation_locked=record.manipulation_locked,
            opacity=record.opacity,
            tags=record.tags,
            material_id=record.material_id,
            material_version=record.material_version,
            import_metadata=record.import_metadata,
        )
        try:
            self._scene.add_object(object_id)
        except Exception:
            self._store.remove(object_id)
            raise
        if snapshot.parent_id is not None:
            self._scene.set_parent(object_id, snapshot.parent_id)
        self._scene.set_transform(object_id, snapshot.transform)
        for rel in snapshot.relationships:
            self._scene.add_relationship(rel)
        for child_id, parent_id in snapshot.child_parents:
            if parent_id is not None:
                self._scene.set_parent(child_id, parent_id)
        _logger.info(
            "Object restored: object_id=%s",
            object_id,
        )


class ClearParentHandler:
    """Remove o pai de um objeto (ele passa a ser raiz)."""

    def __init__(self, scene: Scene) -> None:
        self._scene = scene

    def handle(self, command: ClearParentCommand) -> CommandResult | None:
        old_parent_id = command.old_parent_id
        if old_parent_id is None:
            try:
                old_parent_id = self._scene.get_parent(command.child_id)
            except ObjectNotInScene:
                old_parent_id = None
        self._scene.clear_parent(command.child_id)
        _logger.info(
            "Object parent cleared: scene_id=%s child_id=%s",
            self._scene.scene_id,
            command.child_id,
        )
        if old_parent_id is None:
            return None
        return CommandResult(
            compensating=SetParentCommand(
                scene_id=command.scene_id,
                child_id=command.child_id,
                parent_id=old_parent_id,
            )
        )


class DuplicateObjectHandler:
    """Duplica um objeto armazenado, criando novo registro e membro na Scene."""

    def __init__(self, scene: Scene, store: DomainObjectStore) -> None:
        self._scene = scene
        self._store = store

    def handle(self, command: DuplicateObjectCommand) -> CommandResult:
        source_record = self._store.get_record(command.source_object_id)
        self._store.add(
            command.new_object_id,
            source_record.payload,
            display_name=command.new_display_name,
            classification=source_record.classification,
            visible=source_record.visible,
            color=source_record.color,
            manipulation_locked=source_record.manipulation_locked,
            opacity=source_record.opacity,
            tags=source_record.tags,
            material_id=source_record.material_id,
            material_version=source_record.material_version,
            import_metadata=source_record.import_metadata,
        )
        try:
            self._scene.add_object(command.new_object_id)
        except Exception:
            self._store.remove(command.new_object_id)
            raise
        try:
            transform = self._scene.get_transform(command.source_object_id)
        except ObjectNotInScene:
            transform = Transform.identity()
        self._scene.set_transform(command.new_object_id, transform)
        _logger.info(
            "Object duplicated: source=%s target=%s",
            command.source_object_id,
            command.new_object_id,
        )
        return CommandResult(compensating=DeleteObjectCommand(object_id=command.new_object_id))
