"""Material Editor.

Manages Material Definitions through the Material System. Provides
creation, inspection, modification, organization, import, and export of
material definitions.

The Material Editor manages definitions; the Object Properties Editor
manages assignments.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from cranioz.application.material.contracts import MaterialApplicationService
    from cranioz.domain.material.definition import MaterialDefinition


class MaterialEditor:
    """Independent Editor for managing Material Definitions.

    May be placed in any compatible Workspace Area. Does not become a
    Project Manager and does not access Project Storage directly.
    """

    def __init__(
        self,
        editor_id: str,
        material_service: MaterialApplicationService,
    ) -> None:
        self._editor_id = editor_id
        self._material_service = material_service

    @property
    def editor_id(self) -> str:
        return self._editor_id

    def list_definitions(self) -> tuple[MaterialDefinition, ...]:
        """Return all material definitions in the active Project library."""
        return self._material_service.list_definitions()

    def list_built_in_definitions(self) -> tuple[MaterialDefinition, ...]:
        """Return built-in (immutable) material definitions."""
        return self._material_service.list_built_in_definitions()

    def get_definition(self, material_id: str) -> MaterialDefinition | None:
        """Return a material definition by id."""
        return self._material_service.get_definition(material_id)

    def create_definition(self, definition: MaterialDefinition) -> None:
        """Create a new Project-owned material definition."""
        self._material_service.create_definition(definition)

    def update_definition(self, definition: MaterialDefinition, expected_revision: int) -> None:
        """Update a definition with optimistic concurrency control."""
        self._material_service.update_definition(definition, expected_revision)

    def duplicate_definition(
        self, source_id: str, new_id: str, new_name: str
    ) -> MaterialDefinition:
        """Duplicate a definition as a Project-owned copy."""
        return self._material_service.duplicate_definition(source_id, new_id, new_name)

    def delete_definition(self, material_id: str) -> None:
        """Delete a Project-owned definition.

        Blocked while active Domain Objects reference the definition.
        """
        self._material_service.delete_definition(material_id)
