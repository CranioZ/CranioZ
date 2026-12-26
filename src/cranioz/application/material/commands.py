"""Commands for material definition and assignment mutations."""

from __future__ import annotations

from dataclasses import dataclass

from cranioz.application.commands.base import Command
from cranioz.domain.material.definition import MaterialDefinition


@dataclass(frozen=True, kw_only=True)
class CreateMaterialDefinitionCommand(Command):
    """Add a Project-owned material definition."""

    definition: MaterialDefinition


@dataclass(frozen=True, kw_only=True)
class UpdateMaterialDefinitionCommand(Command):
    """Replace a Project-owned definition using optimistic concurrency."""

    base_definition: MaterialDefinition
    definition: MaterialDefinition
    expected_revision: int

    def __post_init__(self) -> None:
        if self.expected_revision < 0:
            raise ValueError("expected_revision must not be negative")


@dataclass(frozen=True, kw_only=True)
class DeleteMaterialDefinitionCommand(Command):
    """Delete an unreferenced Project-owned material definition."""

    material_id: str

    def __post_init__(self) -> None:
        if not self.material_id:
            raise ValueError("material_id must not be empty")


@dataclass(frozen=True, kw_only=True)
class AssignMaterialCommand(Command):
    """Assign a material definition to an existing Domain Object."""

    object_id: str
    material_id: str
    material_version: int | None = None

    def __post_init__(self) -> None:
        if not self.object_id:
            raise ValueError("object_id must not be empty")
        if not self.material_id:
            raise ValueError("material_id must not be empty")
        if self.material_version is not None and self.material_version < 1:
            raise ValueError("material_version must be >= 1")


@dataclass(frozen=True, kw_only=True)
class RemoveMaterialAssignmentCommand(Command):
    """Remove the material assignment from an existing Domain Object."""

    object_id: str

    def __post_init__(self) -> None:
        if not self.object_id:
            raise ValueError("object_id must not be empty")
