"""Persistence port for the active project's Scene.

The port separates Scene writes from the read-only ``SceneProvider``.
``MainWindow`` coordinates both ports; in production they are backed by
the same ``FilesystemSceneProvider`` instance.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from cranioz.domain.project.project_id import ProjectId
from cranioz.domain.scene.scene import Scene


@runtime_checkable
class ScenePersistence(Protocol):
    """Persists the Scene for the currently configured project."""

    def set_project(self, project_id: ProjectId) -> None:
        """Configure the persistence target for a project."""
        ...

    def save(self, scene: Scene) -> None:
        """Persist the supplied Scene for the configured project."""
        ...

    def clear(self) -> None:
        """Release the current project and any cached state."""
        ...
