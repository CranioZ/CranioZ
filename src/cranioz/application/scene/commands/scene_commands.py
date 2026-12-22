"""Scene Commands — state mutations for the Scene.

Every persistent mutation of the Scene goes through a Command
(ADR-0007). The handlers are in `scene_handlers.py`.

The legacy ``ImportDicomSeriesCommand`` (Volume → DICOM via the
command bus) was removed in Slice 4B.3.4. DICOM imports now flow
through the unified ``ImportApplicationService`` and the shared
``volume.dicom`` handler, committing via ``ImportObjectCommand``
(import_objects.md §18).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from cranioz.application.commands.base import Command
from cranioz.application.importing.contracts import ImportMetadata, ObjectId
from cranioz.domain.scene.domain_object_store import StoredObject
from cranioz.domain.scene.object_classification import ObjectClassification
from cranioz.domain.scene.relationship import SpatialRelationship
from cranioz.domain.scene.transform import Transform


@dataclass(frozen=True, kw_only=True)
class AddObjectToSceneCommand(Command):
    scene_id: str
    object_id: str

    def __post_init__(self) -> None:
        if not self.scene_id:
            raise ValueError("scene_id must not be empty")
        if not self.object_id:
            raise ValueError("object_id must not be empty")


@dataclass(frozen=True, kw_only=True)
class RemoveObjectFromSceneCommand(Command):
    scene_id: str
    object_id: str


@dataclass(frozen=True, kw_only=True)
class SetParentCommand(Command):
    scene_id: str
    child_id: str
    parent_id: str
    old_parent_id: str | None = None


@dataclass(frozen=True, kw_only=True)
class TransformObjectCommand(Command):
    """Transforms an object in the Scene.

    Carries ``expected_transform`` for optimistic concurrency: if the
    current transform no longer matches the expected base state, the
    Command must be rejected as a conflict rather than silently
    overwriting an external change (transform_editor.md §9.2).
    """

    scene_id: str
    object_id: str
    transform: Transform
    expected_transform: Transform = field(default_factory=Transform.identity)

    def __post_init__(self) -> None:
        if not self.scene_id:
            raise ValueError("scene_id must not be empty")
        if not self.object_id:
            raise ValueError("object_id must not be empty")


@dataclass(frozen=True, kw_only=True)
class AddRelationshipCommand(Command):
    scene_id: str
    relationship: SpatialRelationship


@dataclass(frozen=True, kw_only=True)
class CreateGroupCommand(Command):
    """Create an organizational group object in the Scene.

    The group is an empty grouping node. The caller (UI) may separately
    set the parent of the selected object through ``SetParentCommand``.
    """

    scene_id: str
    group_id: str
    display_name: str

    def __post_init__(self) -> None:
        if not self.scene_id:
            raise ValueError("scene_id must not be empty")
        if not self.group_id:
            raise ValueError("group_id must not be empty")
        if not self.display_name:
            raise ValueError("display_name must not be empty")


@dataclass(frozen=True, kw_only=True)
class ImportObjectCommand(Command):
    """Commit a prepared import into the DomainObjectStore and Scene.

    The service builds this command after the handler has produced a
    PreparedImportObject. The handler for this command performs the
    store insertion and the Scene incorporation as one compensated
    operation.

    Imports are not reversible in this slice (no undo of imports).
    """

    scene_id: str
    object_id: ObjectId
    display_name: str
    payload: Any
    classification: ObjectClassification
    import_metadata: ImportMetadata
    tags: tuple[str, ...] = ()
    is_reversible: bool = False

    def __post_init__(self) -> None:
        if not self.scene_id:
            raise ValueError("scene_id must not be empty")
        if not self.object_id:
            raise ValueError("object_id must not be empty")
        if not self.display_name:
            raise ValueError("display_name must not be empty")


@dataclass(frozen=True, kw_only=True)
class ObjectDeleteSnapshot:
    """Snapshot completo do estado de um objeto antes da exclusão.

    Permite restaurar registro, hierarquia, transform e
    relacionamentos ao desfazer a exclusão.
    """

    object_id: str
    record: StoredObject
    parent_id: str | None = None
    transform: Transform = field(default_factory=Transform.identity)
    relationships: tuple[SpatialRelationship, ...] = ()
    child_parents: tuple[tuple[str, str | None], ...] = ()


@dataclass(frozen=True, kw_only=True)
class RenameObjectCommand(Command):
    """Renomeia um objeto armazenado (apenas campo de apresentação)."""

    object_id: str
    old_display_name: str
    new_display_name: str

    def __post_init__(self) -> None:
        if not self.object_id:
            raise ValueError("object_id must not be empty")
        if not self.new_display_name:
            raise ValueError("new_display_name must not be empty")


@dataclass(frozen=True, kw_only=True)
class SetObjectVisibilityCommand(Command):
    """Altera a visibilidade de um objeto armazenado."""

    object_id: str
    old_visible: bool
    new_visible: bool


@dataclass(frozen=True, kw_only=True)
class SetObjectLockCommand(Command):
    """Altera o bloqueio de manipulação de um objeto armazenado."""

    object_id: str
    old_locked: bool
    new_locked: bool


@dataclass(frozen=True, kw_only=True)
class SetObjectOpacityCommand(Command):
    """Change the presentation opacity of a stored object."""

    object_id: str
    old_opacity: float
    new_opacity: float

    def __post_init__(self) -> None:
        if not self.object_id:
            raise ValueError("object_id must not be empty")
        if not (0.0 <= self.new_opacity <= 1.0):
            raise ValueError("new_opacity must be between 0.0 and 1.0")


@dataclass(frozen=True, kw_only=True)
class SetObjectColorCommand(Command):
    """Change the display color override of a stored object."""

    object_id: str
    old_color: str | None
    new_color: str | None

    def __post_init__(self) -> None:
        if not self.object_id:
            raise ValueError("object_id must not be empty")


@dataclass(frozen=True, kw_only=True)
class SetObjectTagsCommand(Command):
    """Change the organizational tags of a stored object."""

    object_id: str
    old_tags: tuple[str, ...]
    new_tags: tuple[str, ...]

    def __post_init__(self) -> None:
        if not self.object_id:
            raise ValueError("object_id must not be empty")


@dataclass(frozen=True, kw_only=True)
class DeleteObjectCommand(Command):
    """Remove um objeto da Scene e do DomainObjectStore.

    O handler captura o snapshot do estado atual e retorna um
    ``RestoreObjectCommand`` como compensação, permitindo desfazer.
    """

    object_id: str

    def __post_init__(self) -> None:
        if not self.object_id:
            raise ValueError("object_id must not be empty")


@dataclass(frozen=True, kw_only=True)
class RestoreObjectCommand(Command):
    """Restaura um objeto previamente excluído a partir de um snapshot.

    Usado exclusivamente como compensação de ``DeleteObjectCommand``.
    """

    snapshot: ObjectDeleteSnapshot


@dataclass(frozen=True, kw_only=True)
class ClearParentCommand(Command):
    """Remove o pai de um objeto (ele passa a ser raiz)."""

    scene_id: str
    child_id: str
    old_parent_id: str | None = None

    def __post_init__(self) -> None:
        if not self.scene_id:
            raise ValueError("scene_id must not be empty")
        if not self.child_id:
            raise ValueError("child_id must not be empty")


@dataclass(frozen=True, kw_only=True)
class DuplicateObjectCommand(Command):
    """Duplica um objeto armazenado, criando novo registro e membro na Scene."""

    source_object_id: str
    new_object_id: str
    new_display_name: str

    def __post_init__(self) -> None:
        if not self.source_object_id:
            raise ValueError("source_object_id must not be empty")
        if not self.new_object_id:
            raise ValueError("new_object_id must not be empty")
        if not self.new_display_name:
            raise ValueError("new_display_name must not be empty")
