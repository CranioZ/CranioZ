"""Read and write scene.json for a CranioZ project (ADR-0009).

Pure I/O around ``scene_to_dict`` / ``scene_from_dict``. The writer
uses the same atomic pattern as
``FilesystemProjectRepository._write_project_json``: write to
``<file>.tmp``, then rename. Errors are translated into the
``ProjectRepositoryError`` family so callers never see ``OSError`` or
``JSONDecodeError``.

This module is infrastructure. It does not open transactions, does
not publish events, and does not decide when a Scene should be
persisted. The Application layer (via ``ScenePersistence``) and the
``MainWindow`` coordinate that.

See ADR-0009 §2.1 (``scene.json`` is owned by Scene persistence),
§2.2 (JSON format), §2.3 (``schema_version``), §2.4 (atomic writes),
and §2.7 (error contracts).
"""

from __future__ import annotations

import json
import logging
from pathlib import Path

from cranioz.application.project.errors import (
    ProjectCorrupted,
    ProjectNotFound,
    ProjectStorageError,
)
from cranioz.domain.project.project_id import ProjectId
from cranioz.domain.scene.scene import (
    HierarchyCycle,
    ObjectNotInScene,
    Scene,
)
from cranioz.infrastructure.scene.scene_serialization import (
    SceneSerializationError,
    scene_from_dict,
    scene_to_dict,
)

_logger = logging.getLogger(__name__)


def read_scene_file(
    path: Path,
    *,
    project_id: ProjectId | None = None,
) -> Scene:
    """Read a Scene from a ``scene.json`` file.

    Raises:
        ProjectNotFound: the file does not exist.
        ProjectCorrupted: the file is unreadable, not JSON, not a dict,
            has an unsupported ``schema_version``, or contains invalid
            membership / hierarchy / relationship references.
        ProjectStorageError: I/O error reading the file.
    """
    try:
        with path.open("r", encoding="utf-8") as fh:
            data = json.load(fh)
    except FileNotFoundError as exc:
        raise ProjectNotFound(
            f"scene file not found: {path}",
            project_id=project_id,
        ) from exc
    except json.JSONDecodeError as exc:
        raise ProjectCorrupted(
            f"invalid JSON in {path}: {exc}",
            project_id=project_id,
        ) from exc
    except OSError as exc:
        raise ProjectStorageError(
            f"cannot read {path}: {exc}",
            project_id=project_id,
        ) from exc

    if not isinstance(data, dict):
        raise ProjectCorrupted(
            f"scene file must be a JSON object: {path}",
            project_id=project_id,
        )

    try:
        return scene_from_dict(data)
    except SceneSerializationError as exc:
        raise ProjectCorrupted(
            f"invalid scene data in {path}: {exc}",
            project_id=project_id,
        ) from exc
    except (ObjectNotInScene, HierarchyCycle) as exc:
        raise ProjectCorrupted(
            f"invalid scene references in {path}: {exc}",
            project_id=project_id,
        ) from exc


def write_scene_file(
    scene: Scene,
    path: Path,
    *,
    project_id: ProjectId | None = None,
) -> None:
    """Write a Scene to ``scene.json`` atomically.

    Writes to ``<path>.tmp``, then renames. A crash mid-write leaves
    the original file intact. An orphan ``.tmp`` is removed on failure.

    Raises:
        ProjectStorageError: I/O error writing or renaming the file.
    """
    data = scene_to_dict(scene)
    tmp = path.with_suffix(path.suffix + ".tmp")
    try:
        with tmp.open("w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2, ensure_ascii=False)
            fh.write("\n")
        tmp.replace(path)
    except OSError as exc:
        try:
            if tmp.exists():
                tmp.unlink()
        except OSError:
            _logger.exception("could not remove temporary file: %s", tmp)
        raise ProjectStorageError(
            f"cannot write {path}: {exc}",
            project_id=project_id,
        ) from exc
