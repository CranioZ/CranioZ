"""Project-scoped lifecycle coordination for Material System runtime state."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from cranioz.application.commands.base import Command, CommandHandler
from cranioz.application.material.catalog import (
    BuiltinMaterialCatalog,
    builtin_material_catalog,
)
from cranioz.application.material.commands import (
    AssignMaterialCommand,
    CreateMaterialDefinitionCommand,
    DeleteMaterialDefinitionCommand,
    RemoveMaterialAssignmentCommand,
    UpdateMaterialDefinitionCommand,
)
from cranioz.application.material.handlers import (
    AssignMaterialHandler,
    CreateMaterialDefinitionHandler,
    DeleteMaterialDefinitionHandler,
    RemoveMaterialAssignmentHandler,
    UpdateMaterialDefinitionHandler,
)
from cranioz.application.material.persistence import MaterialPersistence
from cranioz.application.material.service import ProjectMaterialService
from cranioz.domain.material.assignment import MaterialAssignment
from cranioz.domain.material.definition import MaterialDefinition
from cranioz.domain.material.library import ProjectMaterialLibrary
from cranioz.domain.project.project_id import ProjectId
from cranioz.domain.scene.domain_object_store import DomainObjectStore

if TYPE_CHECKING:
    from cranioz.application.commands.bus import CommandBus
    from cranioz.application.commands.dispatcher import CommandDispatcher

_MATERIAL_COMMANDS: tuple[type[Command], ...] = (
    CreateMaterialDefinitionCommand,
    UpdateMaterialDefinitionCommand,
    DeleteMaterialDefinitionCommand,
    AssignMaterialCommand,
    RemoveMaterialAssignmentCommand,
)


class ProjectMaterialSession:
    """Load, expose, persist, and release material state for one open Project."""

    def __init__(
        self,
        *,
        object_store: DomainObjectStore,
        dispatcher: CommandDispatcher,
        persistence: MaterialPersistence,
        command_bus: CommandBus | None = None,
        catalog: BuiltinMaterialCatalog | None = None,
    ) -> None:
        self._object_store = object_store
        self._dispatcher = dispatcher
        self._persistence = persistence
        self._command_bus = command_bus
        self._catalog = catalog or builtin_material_catalog()
        self._library: ProjectMaterialLibrary | None = None
        self._service: ProjectMaterialService | None = None
        self._saved_definitions: dict[str, MaterialDefinition] = {}
        self._recovery_snapshots: dict[
            tuple[str, int],
            MaterialDefinition,
        ] = {}
        self._saved_library_revision: int | None = None
        self._saved_assignment_revision: int | None = None

    @property
    def service(self) -> ProjectMaterialService:
        """Return the active service, or raise if no Project is open."""
        if self._service is None:
            raise RuntimeError("material session is not open")
        return self._service

    @property
    def is_open(self) -> bool:
        """Return whether project material state is currently active."""
        return self._service is not None

    def open(self, project_id: ProjectId) -> None:
        """Load material state and expose handlers for one Project."""
        if self.is_open:
            raise RuntimeError("material session is already open")

        try:
            self._persistence.set_project(project_id)
            persisted = self._persistence.load()
            library = ProjectMaterialLibrary(persisted.definitions)
            recovery_snapshots = {
                (definition.id, definition.version): definition
                for definition in persisted.recovery_snapshots
            }
            self._object_store.replace_material_assignments(persisted.assignments)
            service = ProjectMaterialService(
                library=library,
                catalog=self._catalog,
                object_store=self._object_store,
                dispatcher=self._dispatcher,
                recovery_snapshots=persisted.recovery_snapshots,
            )
            self._library = library
            self._service = service
            self._saved_definitions = {
                definition.id: definition for definition in persisted.definitions
            }
            self._recovery_snapshots = recovery_snapshots
            self._register_handlers()
            self._saved_library_revision = library.revision
            self._saved_assignment_revision = self._object_store.material_assignment_revision
        except Exception:
            self._release_runtime_state()
            raise

    def save_if_dirty(self) -> bool:
        """Persist independently dirty definition and assignment state."""
        if (
            not self.is_open
            or self._library is None
            or self._saved_library_revision is None
            or self._saved_assignment_revision is None
        ):
            return False

        library_dirty = self._library.revision != self._saved_library_revision
        assignments_dirty = (
            self._object_store.material_assignment_revision != self._saved_assignment_revision
        )
        if not library_dirty and not assignments_dirty:
            return False

        definitions = self._library.list_definitions()
        if library_dirty and assignments_dirty:
            assignments = self._object_store.material_assignments()
            snapshots = self._collect_recovery_snapshots(assignments)
            current_definitions = {definition.id: definition for definition in definitions}
            transitional_definitions = {
                **self._saved_definitions,
                **current_definitions,
            }
            requires_transition = transitional_definitions != current_definitions
            if requires_transition:
                self._persistence.save_library(
                    tuple(transitional_definitions[key] for key in sorted(transitional_definitions))
                )
            else:
                self._persistence.save_library(definitions)
            self._persistence.save_assignments(assignments, snapshots)
            if requires_transition:
                self._persistence.save_library(definitions)
            self._recovery_snapshots = {
                (definition.id, definition.version): definition for definition in snapshots
            }
        elif library_dirty:
            self._persistence.save_library(definitions)
        else:
            assignments = self._object_store.material_assignments()
            snapshots = self._collect_recovery_snapshots(assignments)
            self._persistence.save_assignments(
                assignments,
                snapshots,
            )
            self._recovery_snapshots = {
                (definition.id, definition.version): definition for definition in snapshots
            }

        self._saved_definitions = {definition.id: definition for definition in definitions}
        self._saved_library_revision = self._library.revision
        self._saved_assignment_revision = self._object_store.material_assignment_revision
        return True

    def close(self) -> None:
        """Persist dirty state, unregister handlers, and release project state."""
        if not self.is_open:
            return
        try:
            self.save_if_dirty()
        finally:
            self._release_runtime_state()

    def _register_handlers(self) -> None:
        if self._command_bus is None or self._library is None:
            return
        handlers: list[tuple[type[Command], CommandHandler[Any, Any]]] = [
            (
                CreateMaterialDefinitionCommand,
                CreateMaterialDefinitionHandler(self._library, self._catalog),
            ),
            (
                UpdateMaterialDefinitionCommand,
                UpdateMaterialDefinitionHandler(self._library, self._catalog),
            ),
            (
                DeleteMaterialDefinitionCommand,
                DeleteMaterialDefinitionHandler(
                    self._library,
                    self._catalog,
                    self._object_store,
                ),
            ),
            (
                AssignMaterialCommand,
                AssignMaterialHandler(
                    self._library,
                    self._catalog,
                    self._object_store,
                ),
            ),
            (
                RemoveMaterialAssignmentCommand,
                RemoveMaterialAssignmentHandler(self._object_store),
            ),
        ]
        registered: list[type[Command]] = []
        try:
            for command_type, handler in handlers:
                self._command_bus.register(command_type, handler)
                registered.append(command_type)
        except Exception:
            for command_type in registered:
                self._command_bus.unregister(command_type)
            raise

    def _unregister_handlers(self) -> None:
        if self._command_bus is None:
            return
        for command_type in _MATERIAL_COMMANDS:
            self._command_bus.unregister(command_type)

    def _release_runtime_state(self) -> None:
        self._unregister_handlers()
        self._object_store.replace_material_assignments(())
        self._persistence.clear()
        self._library = None
        self._service = None
        self._saved_definitions = {}
        self._recovery_snapshots = {}
        self._saved_library_revision = None
        self._saved_assignment_revision = None

    def _collect_recovery_snapshots(
        self,
        assignments: tuple[MaterialAssignment, ...],
    ) -> tuple[MaterialDefinition, ...]:
        snapshots: dict[tuple[str, int], MaterialDefinition] = {}
        for assignment in assignments:
            material_id = assignment.material_id
            material_version = assignment.material_version
            if material_id is None or material_version is None:
                continue
            key = (material_id, material_version)
            built_in = self._catalog.get(material_id)
            if built_in is not None and built_in.version == material_version:
                snapshots[key] = built_in
            elif key in self._recovery_snapshots:
                snapshots[key] = self._recovery_snapshots[key]
        return tuple(snapshots[key] for key in sorted(snapshots))
