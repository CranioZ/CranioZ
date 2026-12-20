"""Command handlers for the Material System."""

from __future__ import annotations

import logging
from dataclasses import replace

from cranioz.application.commands.base import CommandResult
from cranioz.application.material.catalog import BuiltinMaterialCatalog
from cranioz.application.material.commands import (
    AssignMaterialCommand,
    CreateMaterialDefinitionCommand,
    DeleteMaterialDefinitionCommand,
    RemoveMaterialAssignmentCommand,
    UpdateMaterialDefinitionCommand,
)
from cranioz.domain.material.definition import MaterialDefinition
from cranioz.domain.material.errors import (
    BuiltInMaterialImmutable,
    InvalidMaterialAssignment,
    MaterialDefinitionInUse,
    MaterialDefinitionNotFound,
    MaterialRevisionConflict,
)
from cranioz.domain.material.library import ProjectMaterialLibrary
from cranioz.domain.scene.domain_object_store import DomainObjectStore

_logger = logging.getLogger(__name__)


def _same_content(left: MaterialDefinition, right: MaterialDefinition) -> bool:
    return replace(left, revision=0) == replace(right, revision=0)


def _resolve_material(
    catalog: BuiltinMaterialCatalog,
    library: ProjectMaterialLibrary,
    material_id: str,
) -> MaterialDefinition:
    built_in = catalog.get(material_id)
    if built_in is not None:
        return built_in
    if library.contains(material_id):
        return library.get(material_id)
    raise MaterialDefinitionNotFound(f"material definition not found: {material_id!r}")


class CreateMaterialDefinitionHandler:
    """Create a Project-owned material definition."""

    def __init__(
        self,
        library: ProjectMaterialLibrary,
        catalog: BuiltinMaterialCatalog,
    ) -> None:
        self._library = library
        self._catalog = catalog

    def handle(self, command: CreateMaterialDefinitionCommand) -> CommandResult:
        if self._catalog.contains(command.definition.id):
            raise BuiltInMaterialImmutable(
                f"cannot shadow built-in material {command.definition.id!r}"
            )
        self._library.add(command.definition)
        return CommandResult(
            compensating=DeleteMaterialDefinitionCommand(material_id=command.definition.id)
        )


class UpdateMaterialDefinitionHandler:
    """Update a Project-owned material definition with revision checking."""

    def __init__(
        self,
        library: ProjectMaterialLibrary,
        catalog: BuiltinMaterialCatalog,
    ) -> None:
        self._library = library
        self._catalog = catalog

    def handle(self, command: UpdateMaterialDefinitionCommand) -> CommandResult:
        material_id = command.definition.id
        if self._catalog.contains(material_id):
            raise BuiltInMaterialImmutable(f"built-in material {material_id!r} is immutable")
        if command.definition.is_builtin:
            raise BuiltInMaterialImmutable(
                "a Project-owned definition cannot declare built-in provenance"
            )
        previous = self._library.get(material_id)
        if previous.revision != command.expected_revision and not _same_content(
            previous, command.base_definition
        ):
            raise MaterialRevisionConflict(
                f"material {material_id!r} is at revision {previous.revision}, "
                f"expected {command.expected_revision}"
            )
        replacement = replace(
            command.definition,
            id=previous.id,
            version=previous.version,
            revision=previous.revision + 1,
        )
        updated = self._library.update(replacement, expected_revision=previous.revision)
        return CommandResult(
            compensating=UpdateMaterialDefinitionCommand(
                base_definition=updated,
                definition=previous,
                expected_revision=updated.revision,
            )
        )


class DeleteMaterialDefinitionHandler:
    """Delete a Project-owned definition when no objects reference it."""

    def __init__(
        self,
        library: ProjectMaterialLibrary,
        catalog: BuiltinMaterialCatalog,
        store: DomainObjectStore,
    ) -> None:
        self._library = library
        self._catalog = catalog
        self._store = store

    def handle(self, command: DeleteMaterialDefinitionCommand) -> CommandResult:
        if self._catalog.contains(command.material_id):
            raise BuiltInMaterialImmutable(
                f"built-in material {command.material_id!r} is immutable"
            )
        references = self._store.material_reference_ids(command.material_id)
        if references:
            raise MaterialDefinitionInUse(command.material_id, references)
        removed = self._library.remove(command.material_id)
        return CommandResult(compensating=CreateMaterialDefinitionCommand(definition=removed))


class AssignMaterialHandler:
    """Assign a resolvable material definition to an existing object."""

    def __init__(
        self,
        library: ProjectMaterialLibrary,
        catalog: BuiltinMaterialCatalog,
        store: DomainObjectStore,
    ) -> None:
        self._library = library
        self._catalog = catalog
        self._store = store

    def handle(self, command: AssignMaterialCommand) -> CommandResult:
        if not self._store.contains(command.object_id):
            raise InvalidMaterialAssignment(
                f"object not found for material assignment: {command.object_id!r}"
            )
        previous = self._store.get_record(command.object_id)
        material_version = command.material_version
        if material_version is None:
            material_version = _resolve_material(
                self._catalog,
                self._library,
                command.material_id,
            ).version
        self._store.set_material_assignment(
            command.object_id,
            command.material_id,
            material_version,
        )
        if previous.material_id is None:
            compensating: AssignMaterialCommand | RemoveMaterialAssignmentCommand = (
                RemoveMaterialAssignmentCommand(object_id=command.object_id)
            )
        else:
            compensating = AssignMaterialCommand(
                object_id=command.object_id,
                material_id=previous.material_id,
                material_version=previous.material_version,
            )
        _logger.info(
            "Material assigned: object_id=%s material_id=%s",
            command.object_id,
            command.material_id,
        )
        return CommandResult(compensating=compensating)


class RemoveMaterialAssignmentHandler:
    """Remove an object's current material assignment."""

    def __init__(self, store: DomainObjectStore) -> None:
        self._store = store

    def handle(self, command: RemoveMaterialAssignmentCommand) -> CommandResult | None:
        if not self._store.contains(command.object_id):
            raise InvalidMaterialAssignment(
                f"object not found for material removal: {command.object_id!r}"
            )
        previous = self._store.get_record(command.object_id)
        if previous.material_id is None:
            return None
        self._store.set_material_assignment(command.object_id, None)
        _logger.info("Material assignment removed: object_id=%s", command.object_id)
        return CommandResult(
            compensating=AssignMaterialCommand(
                object_id=command.object_id,
                material_id=previous.material_id,
                material_version=previous.material_version,
            )
        )
