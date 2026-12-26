"""Application-level contract for material operations."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from cranioz.domain.material.assignment import MaterialAssignment
from cranioz.domain.material.definition import MaterialDefinition


@runtime_checkable
class MaterialApplicationService(Protocol):
    """Queries and command-backed mutations for the active Project."""

    def get_definition(
        self,
        material_id: str,
        version: int | None = None,
    ) -> MaterialDefinition | None:
        """Return a Project or built-in definition, or None if unknown."""
        ...

    def list_definitions(self) -> tuple[MaterialDefinition, ...]:
        """Return Project-owned material definitions."""
        ...

    def list_built_in_definitions(self) -> tuple[MaterialDefinition, ...]:
        """Return immutable application-owned material definitions."""
        ...

    def create_definition(self, definition: MaterialDefinition) -> MaterialDefinition:
        """Create a Project-owned material definition."""
        ...

    def update_definition(
        self,
        definition: MaterialDefinition,
        expected_revision: int,
    ) -> MaterialDefinition:
        """Update a Project-owned definition with optimistic concurrency."""
        ...

    def duplicate_definition(
        self,
        source_id: str,
        new_id: str,
        new_name: str,
    ) -> MaterialDefinition:
        """Duplicate a definition into the Project Material Library."""
        ...

    def delete_definition(self, material_id: str) -> None:
        """Delete an unreferenced Project-owned material definition."""
        ...

    def list_referencing_object_ids(self, material_id: str) -> tuple[str, ...]:
        """Return identifiers of objects referencing a material definition."""
        ...

    def get_assignment(self, object_id: str) -> MaterialAssignment | None:
        """Return the material assignment of an active Domain Object."""
        ...

    def assign_material(self, object_id: str, material_id: str) -> None:
        """Assign a material definition to an active Domain Object."""
        ...

    def remove_assignment(self, object_id: str) -> None:
        """Remove the material assignment from an active Domain Object."""
        ...
