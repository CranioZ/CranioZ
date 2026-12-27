"""Filesystem adapter for Project material definitions and assignments."""

from __future__ import annotations

import json
import logging
from collections.abc import Callable
from pathlib import Path
from typing import Any, TypeVar

from cranioz.application.material.persistence import MaterialPersistedState
from cranioz.application.project.errors import ProjectCorrupted, ProjectStorageError
from cranioz.domain.material.assignment import MaterialAssignment
from cranioz.domain.material.definition import MaterialDefinition
from cranioz.domain.project.project_id import ProjectId
from cranioz.infrastructure.material.serialization import (
    MaterialSerializationError,
    material_assignments_from_dict,
    material_assignments_to_dict,
    material_library_from_dict,
    material_library_to_dict,
)
from cranioz.infrastructure.project.project_path_resolver import ProjectPathResolver

_logger = logging.getLogger(__name__)
_T = TypeVar("_T")


class FilesystemMaterialPersistence:
    """Persist Project materials through files owned by their respective layers."""

    def __init__(self, projects_root: Path) -> None:
        self._projects_root = Path(projects_root)
        self._current_project_id: ProjectId | None = None

    def set_project(self, project_id: ProjectId) -> None:
        self._current_project_id = project_id

    def load(self) -> MaterialPersistedState:
        resolver = self._resolver()
        definitions: tuple[MaterialDefinition, ...] = self._read_optional(
            resolver.material_library_file,
            material_library_from_dict,
            default=(),
        )
        empty_assignments: tuple[MaterialAssignment, ...] = ()
        empty_definitions: tuple[MaterialDefinition, ...] = ()
        state: tuple[tuple[MaterialAssignment, ...], tuple[MaterialDefinition, ...]] = (
            self._read_optional(
                resolver.material_assignments_file,
                material_assignments_from_dict,
                default=(empty_assignments, empty_definitions),
            )
        )
        assignments, recovery_snapshots = state
        return MaterialPersistedState(
            definitions=definitions,
            assignments=assignments,
            recovery_snapshots=recovery_snapshots,
        )

    def save_library(self, definitions: tuple[MaterialDefinition, ...]) -> None:
        path = self._resolver().material_library_file
        self._write_json(path, material_library_to_dict(definitions))

    def save_assignments(
        self,
        assignments: tuple[MaterialAssignment, ...],
        recovery_snapshots: tuple[MaterialDefinition, ...],
    ) -> None:
        path = self._resolver().material_assignments_file
        self._write_json(
            path,
            material_assignments_to_dict(assignments, recovery_snapshots),
        )

    def clear(self) -> None:
        self._current_project_id = None

    def _resolver(self) -> ProjectPathResolver:
        if self._current_project_id is None:
            raise RuntimeError("material persistence used before set_project()")
        return ProjectPathResolver(
            projects_root=self._projects_root,
            project_id=self._current_project_id,
        )

    def _read_optional(
        self,
        path: Path,
        decoder: Callable[[dict[str, Any]], _T],
        *,
        default: _T,
    ) -> _T:
        if not path.is_file():
            return default
        try:
            with path.open("r", encoding="utf-8") as stream:
                data = json.load(stream)
        except json.JSONDecodeError as exc:
            raise ProjectCorrupted(
                f"invalid JSON in {path}: {exc}",
                project_id=self._current_project_id,
            ) from exc
        except OSError as exc:
            raise ProjectStorageError(
                f"cannot read {path}: {exc}",
                project_id=self._current_project_id,
            ) from exc
        if not isinstance(data, dict):
            raise ProjectCorrupted(
                f"material file must be a JSON object: {path}",
                project_id=self._current_project_id,
            )
        try:
            return decoder(data)
        except MaterialSerializationError as exc:
            raise ProjectCorrupted(
                f"invalid material data in {path}: {exc}",
                project_id=self._current_project_id,
            ) from exc

    def _write_json(self, path: Path, data: dict[str, Any]) -> None:
        tmp = path.with_suffix(path.suffix + ".tmp")
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            with tmp.open("w", encoding="utf-8") as stream:
                json.dump(data, stream, indent=2, ensure_ascii=False)
                stream.write("\n")
            tmp.replace(path)
        except OSError as exc:
            try:
                if tmp.exists():
                    tmp.unlink()
            except OSError:
                _logger.exception("could not remove temporary material file: %s", tmp)
            raise ProjectStorageError(
                f"cannot write {path}: {exc}",
                project_id=self._current_project_id,
            ) from exc
