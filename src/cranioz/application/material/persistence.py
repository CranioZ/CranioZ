"""Application contract for project-scoped material persistence."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable

from cranioz.domain.material.assignment import MaterialAssignment
from cranioz.domain.material.definition import MaterialDefinition
from cranioz.domain.project.project_id import ProjectId


@dataclass(frozen=True)
class MaterialPersistedState:
    """Persisted material state loaded for an active Project."""

    definitions: tuple[MaterialDefinition, ...] = ()
    assignments: tuple[MaterialAssignment, ...] = ()
    recovery_snapshots: tuple[MaterialDefinition, ...] = ()


@runtime_checkable
class MaterialPersistence(Protocol):
    """Persistence boundary for the active Project's Material System."""

    def set_project(self, project_id: ProjectId) -> None:
        """Bind the persistence target to one Project."""
        ...

    def load(self) -> MaterialPersistedState:
        """Load the Project Material Library and material references."""
        ...

    def save_library(self, definitions: tuple[MaterialDefinition, ...]) -> None:
        """Persist all Project-owned material definitions."""
        ...

    def save_assignments(
        self,
        assignments: tuple[MaterialAssignment, ...],
        recovery_snapshots: tuple[MaterialDefinition, ...],
    ) -> None:
        """Persist material references owned by Domain Object metadata."""
        ...

    def clear(self) -> None:
        """Release the active Project binding and cached state."""
        ...
