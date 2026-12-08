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

import logging
from dataclasses import dataclass

from cranioz.application.scene.commands.scene_commands import (
    AddObjectToSceneCommand,
    AddRelationshipCommand,
    ImportObjectCommand,
    RemoveObjectFromSceneCommand,
    SetParentCommand,
    TransformObjectCommand,
)
from cranioz.domain.scene.domain_object_store import DomainObjectStore
from cranioz.domain.scene.scene import Scene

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

    def handle(self, command: SetParentCommand) -> None:
        self._scene.set_parent(command.child_id, command.parent_id)
        _logger.info(
            "Scene parent changed: scene_id=%s child_id=%s parent_id=%s",
            self._scene.scene_id,
            command.child_id,
            command.parent_id,
        )


class TransformObjectHandler:
    def __init__(self, scene: Scene) -> None:
        self._scene = scene

    def handle(self, command: TransformObjectCommand) -> None:
        self._scene.set_transform(command.object_id, command.transform)
        _logger.info(
            "Scene object transformed: scene_id=%s object_id=%s",
            self._scene.scene_id,
            command.object_id,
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
