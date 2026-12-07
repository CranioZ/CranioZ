"""Filesystem-backed SceneProvider (ADR-0008, ADR-0009).

Reads the Scene for the active project from ``scene.json`` using the
same error vocabulary as ``FilesystemProjectRepository``. The provider
is intentionally stateful: the ``MainWindow`` configures it with
``set_project(project_id)`` when a project opens and clears it with
``clear()`` when the project closes. Between those calls, ``get_scene()``
returns the cached Scene without touching the filesystem again.

This class is the *read* side of Scene persistence. Writing ``scene.json``
belongs to ``scene_persistence.write_scene_file`` and is coordinated by
the ``MainWindow`` (see ``ScenePersistence`` in the Application layer).
Keeping read and write separate lets the provider remain a pure
``SceneProvider`` and avoids making the Application port aware of
persistence mechanics.

Design notes:

- ``get_scene()`` before ``set_project`` is a programming error: it
  means the caller is asking for a Scene without an active project.
  Raising ``RuntimeError`` surfaces the misuse immediately rather
  than returning an empty Scene that silently hides a bug.
- ``get_scene()`` on a project whose ``scene.json`` does not exist
  returns a fresh empty Scene with the canonical ``scene.default``
  identifier. This is the correct behavior for a newly created
  project: the Scene exists conceptually from the moment the project
  is opened, but has no persisted state yet.
- ``clear()`` is idempotent. It is called on project close and on
  any error path that abandons a project; a second call is a no-op.

See ADR-0008 §2.4 (ProjectManager ignorant of Scene) and
``project.md`` §17 (ProjectContext carries no services).
"""

from __future__ import annotations

import logging
from pathlib import Path

from cranioz.domain.project.project_id import ProjectId
from cranioz.domain.scene.scene import Scene
from cranioz.infrastructure.project.project_path_resolver import (
    ProjectPathResolver,
)
from cranioz.infrastructure.scene.scene_persistence import (
    read_scene_file,
    write_scene_file,
)

_logger = logging.getLogger(__name__)

_DEFAULT_SCENE_ID = "scene.default"


class FilesystemSceneProvider:
    """``SceneProvider`` that loads the Scene from ``scene.json``.

    The provider is configured for one project at a time. The
    ``MainWindow`` calls ``set_project`` when a project opens and
    ``clear`` when it closes. ``get_scene`` is safe to call multiple
    times; the Scene is cached after the first successful load.
    """

    def __init__(self, projects_root: Path) -> None:
        self._projects_root = Path(projects_root)
        self._current_project_id: ProjectId | None = None
        self._current_scene: Scene | None = None
        _logger.info("Scene provider initialized: projects_root=%s", self._projects_root)

    # ----- SceneProvider --------------------------------------------

    def get_scene(self) -> Scene:
        """Return the Scene for the active project.

        Loads ``scene.json`` from disk on the first call after
        ``set_project``. Returns a fresh empty Scene if the file does
        not exist (new project with no persisted state).

        Raises:
            RuntimeError: ``set_project`` was not called, or ``clear``
                was called and no new project was configured.
            ProjectNotFound: the file is missing unexpectedly (e.g. a
                race between ``set_project`` and disk removal). This
                is *not* treated as an empty Scene because the file
                existed when the project was opened; its disappearance
                is a real error.
            ProjectCorrupted: the file is not valid JSON or contains
                invalid Scene data.
            ProjectStorageError: I/O error reading the file.
        """
        if self._current_project_id is None:
            raise RuntimeError("FilesystemSceneProvider.get_scene() called before set_project()")

        if self._current_scene is not None:
            return self._current_scene

        resolver = ProjectPathResolver(
            projects_root=self._projects_root,
            project_id=self._current_project_id,
        )
        scene_path = resolver.scene_file

        # Missing scene.json on first load is not an error: it means the
        # project was created but never saved a Scene. Return the
        # canonical empty Scene so the Workspace has something to work
        # with. The write side will persist it on close.
        if not scene_path.is_file():
            _logger.debug(
                "scene.json missing for project %s; returning empty Scene",
                self._current_project_id.value,
            )
            self._current_scene = Scene(scene_id=_DEFAULT_SCENE_ID)
            _logger.info(
                "Empty Scene created: project_id=%s scene_id=%s",
                self._current_project_id.value,
                self._current_scene.scene_id,
            )
            return self._current_scene

        scene = read_scene_file(scene_path, project_id=self._current_project_id)
        self._current_scene = scene
        _logger.info(
            "Scene loaded: project_id=%s scene_id=%s objects=%d revision=%d",
            self._current_project_id.value,
            scene.scene_id,
            len(scene),
            scene.revision,
        )
        return scene

    # ----- ScenePersistence -----------------------------------------

    def save(self, scene: Scene) -> None:
        """Persist the supplied Scene for the configured project.

        The explicit ``scene`` argument is authoritative; the cached Scene
        is not used as implicit input. On success, the persisted Scene
        replaces the cache.

        Raises:
            RuntimeError: ``set_project`` was not called.
            ProjectStorageError: the Scene cannot be written.
        """
        if self._current_project_id is None:
            raise RuntimeError("FilesystemSceneProvider.save() called before set_project()")

        resolver = ProjectPathResolver(
            projects_root=self._projects_root,
            project_id=self._current_project_id,
        )
        write_scene_file(
            scene,
            resolver.scene_file,
            project_id=self._current_project_id,
        )
        self._current_scene = scene
        _logger.info(
            "Scene saved: project_id=%s scene_id=%s objects=%d revision=%d",
            self._current_project_id.value,
            scene.scene_id,
            len(scene),
            scene.revision,
        )

    # ----- Lifecycle -------------------------------------------------

    def set_project(self, project_id: ProjectId) -> None:
        """Configure the provider for the given project.

        Invalidates any Scene cached from a previous project. Calling
        ``set_project`` twice with the same ``project_id`` is a no-op
        that preserves the cache; calling it with a different
        ``project_id`` discards the cache so the next ``get_scene``
        reloads from disk.

        This method does not validate that the project exists on disk.
        Validation belongs to ``ProjectManager.open_project``; the
        provider is only configured once the project is known to be
        openable.
        """
        if self._current_project_id == project_id and self._current_scene is not None:
            return
        self._current_project_id = project_id
        self._current_scene = None
        _logger.info("Scene provider bound to project: project_id=%s", project_id.value)

    def clear(self) -> None:
        """Release the current project and invalidate the cache.

        Idempotent. After ``clear``, ``get_scene`` raises
        ``RuntimeError`` until ``set_project`` is called again.
        """
        self._current_project_id = None
        self._current_scene = None
        _logger.info("Scene provider cleared")

    # ----- Introspection (for tests and the MainWindow) -------------

    @property
    def current_project_id(self) -> ProjectId | None:
        """The ProjectId currently configured, or None."""
        return self._current_project_id

    def has_cached_scene(self) -> bool:
        """True if a Scene is cached and ready for ``get_scene``."""
        return self._current_scene is not None
