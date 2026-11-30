"""Tests for scene.json read/write (ADR-0009)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from cranioz.application.project.errors import (
    ProjectCorrupted,
    ProjectNotFound,
    ProjectStorageError,
)
from cranioz.domain.project.project_id import ProjectId
from cranioz.domain.scene.relationship import SpatialRelationship
from cranioz.domain.scene.scene import Scene
from cranioz.domain.scene.transform import Quaternion, Transform, Vector3
from cranioz.infrastructure.scene import scene_persistence as sp
from cranioz.infrastructure.scene.scene_persistence import (
    read_scene_file,
    write_scene_file,
)
from cranioz.infrastructure.scene.scene_serialization import (
    CURRENT_SCHEMA_VERSION,
    scene_to_dict,
)

# ----- Helpers ------------------------------------------------------

_PID = ProjectId("abc-123")


def _scene_with_content() -> Scene:
    scene = Scene(scene_id="scene.test")
    scene.add_object("o-1")
    scene.add_object("o-2")
    scene.set_parent("o-2", "o-1")
    scene.set_transform(
        "o-1",
        Transform(
            translation=Vector3(1.0, 2.0, 3.0),
            rotation=Quaternion(1.0, 0.0, 0.0, 0.0),
        ),
    )
    scene.add_relationship(
        SpatialRelationship(
            relationship_type="attached_to",
            source_id="o-1",
            target_id="o-2",
        )
    )
    return scene


def _write_json(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data), encoding="utf-8")


# ----- read_scene_file: happy path ----------------------------------


def test_read_scene_file_round_trips(tmp_path: Path) -> None:
    scene = _scene_with_content()
    path = tmp_path / "scene.json"
    write_scene_file(scene, path, project_id=_PID)

    loaded = read_scene_file(path, project_id=_PID)

    assert loaded.scene_id == scene.scene_id
    assert set(loaded.list_objects()) == {"o-1", "o-2"}
    assert loaded.get_parent("o-2") == "o-1"
    assert loaded.get_transform("o-1").translation == Vector3(1.0, 2.0, 3.0)
    assert len(loaded.list_relationships()) == 1


# ----- read_scene_file: error mapping -------------------------------


def test_read_scene_file_missing_raises_not_found(tmp_path: Path) -> None:
    path = tmp_path / "missing.json"
    with pytest.raises(ProjectNotFound) as exc_info:
        read_scene_file(path, project_id=_PID)
    assert exc_info.value.project_id == _PID


def test_read_scene_file_invalid_json_raises_corrupted(tmp_path: Path) -> None:
    path = tmp_path / "scene.json"
    path.write_text("{not valid json", encoding="utf-8")
    with pytest.raises(ProjectCorrupted):
        read_scene_file(path, project_id=_PID)


def test_read_scene_file_not_a_dict_raises_corrupted(tmp_path: Path) -> None:
    path = tmp_path / "scene.json"
    _write_json(path, [1, 2, 3])
    with pytest.raises(ProjectCorrupted, match="must be a JSON object"):
        read_scene_file(path, project_id=_PID)


def test_read_scene_file_unsupported_schema_raises_corrupted(tmp_path: Path) -> None:
    path = tmp_path / "scene.json"
    _write_json(
        path,
        {
            "schema_version": CURRENT_SCHEMA_VERSION + 1,
            "scene_id": "scene.test",
            "members": [],
            "relationships": [],
        },
    )
    with pytest.raises(ProjectCorrupted, match="schema_version"):
        read_scene_file(path, project_id=_PID)


def test_read_scene_file_missing_scene_id_raises_corrupted(tmp_path: Path) -> None:
    path = tmp_path / "scene.json"
    _write_json(
        path,
        {
            "schema_version": CURRENT_SCHEMA_VERSION,
            "members": [],
            "relationships": [],
        },
    )
    with pytest.raises(ProjectCorrupted, match="scene_id"):
        read_scene_file(path, project_id=_PID)


def test_read_scene_file_empty_scene_id_raises_corrupted(tmp_path: Path) -> None:
    path = tmp_path / "scene.json"
    _write_json(
        path,
        {
            "schema_version": CURRENT_SCHEMA_VERSION,
            "scene_id": "",
            "members": [],
            "relationships": [],
        },
    )
    with pytest.raises(ProjectCorrupted, match="scene_id"):
        read_scene_file(path, project_id=_PID)


def test_read_scene_file_invalid_parent_reference_raises_corrupted(
    tmp_path: Path,
) -> None:
    path = tmp_path / "scene.json"
    _write_json(
        path,
        {
            "schema_version": CURRENT_SCHEMA_VERSION,
            "scene_id": "scene.test",
            "members": [
                {
                    "object_id": "o-1",
                    "parent_id": "missing",
                    "transform": {
                        "translation": {"x": 0.0, "y": 0.0, "z": 0.0},
                        "rotation": {"w": 1.0, "x": 0.0, "y": 0.0, "z": 0.0},
                    },
                }
            ],
            "relationships": [],
        },
    )
    with pytest.raises(ProjectCorrupted):
        read_scene_file(path, project_id=_PID)


def test_read_scene_file_cycle_raises_corrupted(tmp_path: Path) -> None:
    path = tmp_path / "scene.json"
    _write_json(
        path,
        {
            "schema_version": CURRENT_SCHEMA_VERSION,
            "scene_id": "scene.test",
            "members": [
                {
                    "object_id": "o-1",
                    "parent_id": "o-2",
                    "transform": {
                        "translation": {"x": 0.0, "y": 0.0, "z": 0.0},
                        "rotation": {"w": 1.0, "x": 0.0, "y": 0.0, "z": 0.0},
                    },
                },
                {
                    "object_id": "o-2",
                    "parent_id": "o-1",
                    "transform": {
                        "translation": {"x": 0.0, "y": 0.0, "z": 0.0},
                        "rotation": {"w": 1.0, "x": 0.0, "y": 0.0, "z": 0.0},
                    },
                },
            ],
            "relationships": [],
        },
    )
    with pytest.raises(ProjectCorrupted):
        read_scene_file(path, project_id=_PID)


def test_read_scene_file_invalid_relationship_endpoint_raises_corrupted(
    tmp_path: Path,
) -> None:
    path = tmp_path / "scene.json"
    _write_json(
        path,
        {
            "schema_version": CURRENT_SCHEMA_VERSION,
            "scene_id": "scene.test",
            "members": [
                {
                    "object_id": "o-1",
                    "parent_id": None,
                    "transform": {
                        "translation": {"x": 0.0, "y": 0.0, "z": 0.0},
                        "rotation": {"w": 1.0, "x": 0.0, "y": 0.0, "z": 0.0},
                    },
                }
            ],
            "relationships": [
                {
                    "relationship_type": "attached_to",
                    "source_id": "o-1",
                    "target_id": "missing",
                    "directed": True,
                    "data": {},
                }
            ],
        },
    )
    with pytest.raises(ProjectCorrupted):
        read_scene_file(path, project_id=_PID)


# ----- write_scene_file: happy path ---------------------------------


def test_write_scene_file_creates_file(tmp_path: Path) -> None:
    scene = _scene_with_content()
    path = tmp_path / "scene.json"
    write_scene_file(scene, path, project_id=_PID)

    assert path.is_file()
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["schema_version"] == CURRENT_SCHEMA_VERSION
    assert data["scene_id"] == "scene.test"


def test_write_scene_file_matches_scene_to_dict(tmp_path: Path) -> None:
    scene = _scene_with_content()
    path = tmp_path / "scene.json"
    write_scene_file(scene, path, project_id=_PID)

    written = json.loads(path.read_text(encoding="utf-8"))
    assert written == scene_to_dict(scene)


def test_write_scene_file_leaves_no_tmp_after_success(tmp_path: Path) -> None:
    scene = _scene_with_content()
    path = tmp_path / "scene.json"
    write_scene_file(scene, path, project_id=_PID)

    assert not (tmp_path / "scene.json.tmp").exists()


def test_write_scene_file_overwrites_existing(tmp_path: Path) -> None:
    path = tmp_path / "scene.json"
    first = Scene(scene_id="scene.first")
    first.add_object("o-1")
    write_scene_file(first, path, project_id=_PID)

    second = Scene(scene_id="scene.second")
    second.add_object("o-2")
    write_scene_file(second, path, project_id=_PID)

    loaded = read_scene_file(path, project_id=_PID)
    assert loaded.scene_id == "scene.second"
    assert set(loaded.list_objects()) == {"o-2"}


# ----- write_scene_file: error handling -----------------------------


def test_write_scene_file_removes_tmp_on_failure(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = tmp_path / "scene.json"
    scene = _scene_with_content()

    def failing_dump(*_args: Any, **_kwargs: Any) -> None:
        raise OSError("simulated disk full")

    monkeypatch.setattr(sp.json, "dump", failing_dump)

    with pytest.raises(ProjectStorageError):
        write_scene_file(scene, path, project_id=_PID)

    assert not (tmp_path / "scene.json.tmp").exists()
    assert not path.exists()


def test_write_scene_file_atomic_does_not_overwrite_on_failure(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = tmp_path / "scene.json"
    path.write_text('{"original": true}', encoding="utf-8")
    scene = _scene_with_content()

    def failing_dump(*_args: Any, **_kwargs: Any) -> None:
        raise OSError("simulated disk full")

    monkeypatch.setattr(sp.json, "dump", failing_dump)

    with pytest.raises(ProjectStorageError):
        write_scene_file(scene, path, project_id=_PID)

    # Original file is untouched.
    assert path.read_text(encoding="utf-8") == '{"original": true}'
    assert not (tmp_path / "scene.json.tmp").exists()
