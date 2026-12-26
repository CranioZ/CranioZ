"""Command-backed Material Application Service for the active Project."""

from __future__ import annotations

from dataclasses import replace

from cranioz.application.commands.dispatcher import CommandDispatcher
from cranioz.application.material.catalog import BuiltinMaterialCatalog
from cranioz.application.material.commands import (
    AssignMaterialCommand,
    CreateMaterialDefinitionCommand,
    DeleteMaterialDefinitionCommand,
    RemoveMaterialAssignmentCommand,
    UpdateMaterialDefinitionCommand,
)
from cranioz.domain.material.assignment import MaterialAssignment
from cranioz.domain.material.definition import (
    MaterialDefinition,
    MaterialOrigin,
    MaterialProvenance,
)
from cranioz.domain.material.errors import (
    BuiltInMaterialImmutable,
    MaterialDefinitionAlreadyExists,
    MaterialDefinitionNotFound,
    MaterialRevisionConflict,
)
from cranioz.domain.material.library import ProjectMaterialLibrary
from cranioz.domain.scene.domain_object_store import DomainObjectStore


class ProjectMaterialService:
    """Authoritative runtime service for material queries and mutations.

    Mutations never touch domain state directly: they are dispatched as
    reversible Commands through the application CommandDispatcher.
    """

    def __init__(
        self,
        *,
        library: ProjectMaterialLibrary,
        catalog: BuiltinMaterialCatalog,
        object_store: DomainObjectStore,
        dispatcher: CommandDispatcher,
        recovery_snapshots: tuple[MaterialDefinition, ...] = (),
    ) -> None:
        self._library = library
        self._catalog = catalog
        self._object_store = object_store
        self._dispatcher = dispatcher
        if any(not definition.is_builtin for definition in recovery_snapshots):
            raise ValueError("material recovery snapshots must contain built-in definitions")
        self._recovery_snapshots = {
            (definition.id, definition.version): definition for definition in recovery_snapshots
        }

    def get_definition(
        self,
        material_id: str,
        version: int | None = None,
    ) -> MaterialDefinition | None:
        built_in = self._catalog.get(material_id)
        if built_in is not None and (version is None or built_in.version == version):
            return built_in
        if self._library.contains(material_id):
            project_definition = self._library.get(material_id)
            if version is None or project_definition.version == version:
                return project_definition
        if version is not None:
            return self._recovery_snapshots.get((material_id, version))
        if self._recovery_snapshots:
            candidates = [
                definition
                for (snapshot_id, _), definition in self._recovery_snapshots.items()
                if snapshot_id == material_id
            ]
            if candidates:
                return max(candidates, key=lambda item: item.version)
        return None

    def list_definitions(self) -> tuple[MaterialDefinition, ...]:
        return self._library.list_definitions()

    def list_built_in_definitions(self) -> tuple[MaterialDefinition, ...]:
        return self._catalog.list_definitions()

    def create_definition(self, definition: MaterialDefinition) -> MaterialDefinition:
        if self._catalog.contains(definition.id):
            raise BuiltInMaterialImmutable(f"cannot shadow built-in material {definition.id!r}")
        normalized = self._normalize_project_definition(definition)
        self._dispatcher.dispatch(CreateMaterialDefinitionCommand(definition=normalized))
        return normalized

    def update_definition(
        self,
        definition: MaterialDefinition,
        expected_revision: int,
    ) -> MaterialDefinition:
        current = self._resolve_project_definition(definition.id)
        if current.revision != expected_revision:
            raise MaterialRevisionConflict(
                f"material {definition.id!r} is at revision {current.revision}, "
                f"expected {expected_revision}"
            )
        normalized = self._normalize_project_definition(definition)
        replacement = replace(
            normalized,
            id=current.id,
            version=current.version,
            revision=current.revision + 1,
        )
        self._dispatcher.dispatch(
            UpdateMaterialDefinitionCommand(
                base_definition=current,
                definition=replacement,
                expected_revision=expected_revision,
            )
        )
        return replacement

    def duplicate_definition(
        self,
        source_id: str,
        new_id: str,
        new_name: str,
    ) -> MaterialDefinition:
        if self.get_definition(new_id) is not None:
            raise MaterialDefinitionAlreadyExists(f"material definition already exists: {new_id!r}")
        source = self.get_definition(source_id)
        if source is None:
            raise MaterialDefinitionNotFound(f"material definition not found: {source_id!r}")
        if source.provenance is None:
            provenance = MaterialProvenance(
                origin=MaterialOrigin.PROJECT,
                derived_from=f"{source.id}@{source.version}",
            )
        else:
            provenance = replace(
                source.provenance,
                origin=MaterialOrigin.PROJECT,
                derived_from=f"{source.id}@{source.version}",
            )
        duplicate = replace(
            source,
            id=new_id,
            name=new_name,
            provenance=provenance,
            version=1,
            revision=0,
        )
        self._dispatcher.dispatch(CreateMaterialDefinitionCommand(definition=duplicate))
        return duplicate

    def delete_definition(self, material_id: str) -> None:
        self._resolve_project_definition(material_id)
        self._dispatcher.dispatch(DeleteMaterialDefinitionCommand(material_id=material_id))

    def list_referencing_object_ids(self, material_id: str) -> tuple[str, ...]:
        """Return objects that currently reference ``material_id``."""
        return self._object_store.material_reference_ids(material_id)

    def get_assignment(self, object_id: str) -> MaterialAssignment | None:
        if not self._object_store.contains(object_id):
            return None
        record = self._object_store.get_record(object_id)
        if record.material_id is None:
            return None
        return MaterialAssignment(
            object_id=object_id,
            material_id=record.material_id,
            material_version=record.material_version,
        )

    def assign_material(self, object_id: str, material_id: str) -> None:
        definition = self.get_definition(material_id)
        if definition is None:
            raise MaterialDefinitionNotFound(f"material definition not found: {material_id!r}")
        self._dispatcher.dispatch(
            AssignMaterialCommand(
                object_id=object_id,
                material_id=material_id,
            )
        )

    def remove_assignment(self, object_id: str) -> None:
        if not self._object_store.contains(object_id):
            return
        if self._object_store.get_record(object_id).material_id is None:
            return
        self._dispatcher.dispatch(RemoveMaterialAssignmentCommand(object_id=object_id))

    def _resolve_project_definition(self, material_id: str) -> MaterialDefinition:
        if self._catalog.contains(material_id):
            raise BuiltInMaterialImmutable(f"built-in material {material_id!r} is immutable")
        return self._library.get(material_id)

    @staticmethod
    def _normalize_project_definition(
        definition: MaterialDefinition,
    ) -> MaterialDefinition:
        if definition.is_builtin:
            raise BuiltInMaterialImmutable(
                "a Project-owned definition cannot declare built-in provenance"
            )
        if definition.provenance is not None:
            return definition
        return replace(
            definition,
            provenance=MaterialProvenance(origin=MaterialOrigin.PROJECT),
        )
