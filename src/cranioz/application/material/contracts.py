"""Material Application Service contracts.

Defines the application-level interface for material-specific operations.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from cranioz.domain.material.assignment import MaterialAssignment
from cranioz.domain.material.definition import MaterialDefinition


@runtime_checkable
class MaterialApplicationService(Protocol):
    """Application service for material operations.

    Coordinates material operations and mediates access to material
    definitions and assignments through the Project persistence boundary.
    """

    def get_definition(self, material_id: str) -> MaterialDefinition | None:
        """Return a material definition by id, or None if not found."""

    def list_definitions(self) -> tuple[MaterialDefinition, ...]:
        """Return all material definitions in the active Project library."""

    def list_built_in_definitions(self) -> tuple[MaterialDefinition, ...]:
        """Return built-in (immutable) material definitions."""

    def create_definition(self, definition: MaterialDefinition) -> None:
        """Create a new Project-owned material definition."""

    def update_definition(self, definition: MaterialDefinition, expected_revision: int) -> None:
        """Update a Project-owned definition with optimistic concurrency.

        Raises if the current revision does not match expected_revision.
        """

    def duplicate_definition(
        self, source_id: str, new_id: str, new_name: str
    ) -> MaterialDefinition:
        """Duplicate a definition (built-in or Project-owned) as Project-owned."""

    def delete_definition(self, material_id: str) -> None:
        """Delete a Project-owned definition.

        Rises if active Domain Objects reference the definition.
        """

    def get_assignment(self, object_id: str) -> MaterialAssignment | None:
        """Return the material assignment for a Domain Object."""

    def assign_material(self, object_id: str, material_id: str) -> None:
        """Assign a material to a Domain Object."""

    def remove_assignment(self, object_id: str) -> None:
        """Remove the material assignment from a Domain Object."""

    def validate_package(self, package_data: bytes) -> bool:
        """Validate a material import package without modifying state."""

    def import_package(self, package_data: bytes) -> tuple[MaterialDefinition, ...]:
        """Import material definitions from a validated package."""
