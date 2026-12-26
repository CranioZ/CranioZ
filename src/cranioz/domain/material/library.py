"""Project-owned collection of material definitions."""

from __future__ import annotations

from cranioz.domain.material.definition import MaterialDefinition
from cranioz.domain.material.errors import (
    MaterialDefinitionAlreadyExists,
    MaterialDefinitionNotFound,
    MaterialRevisionConflict,
)


class ProjectMaterialLibrary:
    """Mutable aggregate for the material definitions owned by one Project.

    The revision increments once per accepted library mutation and is used by
    project persistence to determine whether the library is dirty.
    """

    def __init__(self, definitions: tuple[MaterialDefinition, ...] = ()) -> None:
        self._definitions: dict[str, MaterialDefinition] = {}
        self._revision = 0
        for definition in definitions:
            if definition.id in self._definitions:
                raise MaterialDefinitionAlreadyExists(
                    f"material definition already exists: {definition.id!r}"
                )
            self._definitions[definition.id] = definition

    @property
    def revision(self) -> int:
        """Monotonic revision incremented by every accepted mutation."""
        return self._revision

    def add(self, definition: MaterialDefinition) -> None:
        """Add a project-owned definition."""
        if definition.id in self._definitions:
            raise MaterialDefinitionAlreadyExists(
                f"material definition already exists: {definition.id!r}"
            )
        self._definitions[definition.id] = definition
        self._revision += 1

    def update(
        self,
        definition: MaterialDefinition,
        *,
        expected_revision: int,
    ) -> MaterialDefinition:
        """Replace a definition using optimistic concurrency."""
        current = self.get(definition.id)
        if current.revision != expected_revision:
            raise MaterialRevisionConflict(
                f"material {definition.id!r} is at revision {current.revision}, "
                f"expected {expected_revision}"
            )
        if definition.version != current.version:
            raise ValueError("material definition version is immutable during edits")
        if definition.revision != expected_revision + 1:
            raise ValueError("updated material definition must increment revision by one")
        self._definitions[definition.id] = definition
        self._revision += 1
        return definition

    def remove(self, material_id: str) -> MaterialDefinition:
        """Remove and return a project-owned definition."""
        try:
            definition = self._definitions.pop(material_id)
        except KeyError as exc:
            raise MaterialDefinitionNotFound(
                f"material definition not found: {material_id!r}"
            ) from exc
        self._revision += 1
        return definition

    def get(self, material_id: str) -> MaterialDefinition:
        """Return a definition by identifier."""
        try:
            return self._definitions[material_id]
        except KeyError as exc:
            raise MaterialDefinitionNotFound(
                f"material definition not found: {material_id!r}"
            ) from exc

    def contains(self, material_id: str) -> bool:
        """Return whether the library contains an identifier."""
        return material_id in self._definitions

    def list_definitions(self) -> tuple[MaterialDefinition, ...]:
        """Return definitions in stable identifier order."""
        return tuple(self._definitions[key] for key in sorted(self._definitions))
