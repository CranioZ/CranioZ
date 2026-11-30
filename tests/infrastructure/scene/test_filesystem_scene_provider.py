"""Tests for FilesystemSceneProvider (ADR-0008, ADR-0009)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from cranioz.application.project.errors import (
    ProjectCorrupted,
    ProjectStorageError,
)
from cranioz.application.scene.scene_persistence import ScenePersistence
from cranioz.application.scene.scene_provider import SceneProvider
from cranioz.domain.project.project_id import ProjectId
from cranioz.domain.scene.scene import Scene
from cranioz.infrastructure.scene.filesystem_scene_provider import (
    FilesystemSceneProvider,
)
from cranioz.infrastructure.scene.scene_persistence import (
    read_scene_file,
    write_scene_file,
)
from cranioz.infrastructure.scene.scene_serialization import (
    CURRENT_SCHEMA_VERSION,
)

# ----- Helpers ------------------------------------------------------

_PID = ProjectId("abc-123")


def _project_dir(projects_root: Path, project_id: str = "abc-123") -> Path:
    project_dir = projects_root / project_id
    project_dir.mkdir(parents=True, exist_ok=True)
    return project_dir


def _write_valid_scene_json(projects_root: Path, scene_id: str = "scene.test") -> None:
    _project_dir(projects_root)
    scene = Scene(scene_id=scene_id)
    scene.add_object("o-1")
    write_scene_file(scene, projects_root / "abc-123" / "scene.json")


# ----- Protocol conformance -----------------------------------------


def test_satisfies_scene_provider_protocol(tmp_path: Path) -> None:
    provider = FilesystemSceneProvider(projects_root=tmp_path)
    assert isinstance(provider, SceneProvider)


def test_satisfies_scene_persistence_protocol(tmp_path: Path) -> None:
    provider = FilesystemSceneProvider(projects_root=tmp_path)
    assert isinstance(provider, ScenePersistence)


# ----- get_scene before set_project ---------------------------------


def test_get_scene_before_set_project_raises(tmp_path: Path) -> None:
    provider = FilesystemSceneProvider(projects_root=tmp_path)
    with pytest.raises(RuntimeError, match="before set_project"):
        provider.get_scene()


# ----- set_project / get_scene happy path ---------------------------


def test_get_scene_returns_fresh_scene_when_file_missing(tmp_path: Path) -> None:
    _project_dir(tmp_path)
    provider = FilesystemSceneProvider(projects_root=tmp_path)
    provider.set_project(_PID)

    scene = provider.get_scene()

    assert scene.scene_id == "scene.default"
    assert scene.list_objects() == ()


def test_get_scene_loads_valid_scene_json(tmp_path: Path) -> None:
    _write_valid_scene_json(tmp_path)
    provider = FilesystemSceneProvider(projects_root=tmp_path)
    provider.set_project(_PID)

    scene = provider.get_scene()

    assert scene.scene_id == "scene.test"
    assert scene.list_objects() == ("o-1",)


def test_get_scene_caches_after_first_load(tmp_path: Path) -> None:
    _write_valid_scene_json(tmp_path)
    provider = FilesystemSceneProvider(projects_root=tmp_path)
    provider.set_project(_PID)

    first = provider.get_scene()
    second = provider.get_scene()

    assert first is second


def test_get_scene_does_not_reload_after_first_load(tmp_path: Path) -> None:
    _write_valid_scene_json(tmp_path)
    provider = FilesystemSceneProvider(projects_root=tmp_path)
    provider.set_project(_PID)
    first = provider.get_scene()

    # Corrupt the file after the first load.
    (tmp_path / "abc-123" / "scene.json").write_text("{not json", encoding="utf-8")

    second = provider.get_scene()
    assert first is second


# ----- set_project cache invalidation -------------------------------


def test_set_project_different_id_invalidates_cache(tmp_path: Path) -> None:
    _write_valid_scene_json(tmp_path, scene_id="scene.first")
    other = _project_dir(tmp_path, "def-456")
    other_scene = Scene(scene_id="scene.second")
    write_scene_file(other_scene, other / "scene.json")

    provider = FilesystemSceneProvider(projects_root=tmp_path)
    provider.set_project(_PID)
    first = provider.get_scene()
    assert first.scene_id == "scene.first"

    provider.set_project(ProjectId("def-456"))
    second = provider.get_scene()

    assert second is not first
    assert second.scene_id == "scene.second"


def test_set_project_same_id_preserves_cache(tmp_path: Path) -> None:
    _write_valid_scene_json(tmp_path)
    provider = FilesystemSceneProvider(projects_root=tmp_path)
    provider.set_project(_PID)
    first = provider.get_scene()

    provider.set_project(_PID)
    second = provider.get_scene()

    assert first is second


# ----- clear --------------------------------------------------------


def test_clear_removes_project_and_cache(tmp_path: Path) -> None:
    _write_valid_scene_json(tmp_path)
    provider = FilesystemSceneProvider(projects_root=tmp_path)
    provider.set_project(_PID)
    provider.get_scene()
    assert provider.has_cached_scene() is True
    assert provider.current_project_id == _PID

    provider.clear()

    assert provider.has_cached_scene() is False
    assert provider.current_project_id is None


def test_clear_is_idempotent(tmp_path: Path) -> None:
    provider = FilesystemSceneProvider(projects_root=tmp_path)
    provider.clear()
    provider.clear()
    assert provider.current_project_id is None


def test_get_scene_after_clear_raises(tmp_path: Path) -> None:
    _write_valid_scene_json(tmp_path)
    provider = FilesystemSceneProvider(projects_root=tmp_path)
    provider.set_project(_PID)
    provider.get_scene()

    provider.clear()

    with pytest.raises(RuntimeError, match="before set_project"):
        provider.get_scene()


# ----- save ---------------------------------------------------------


def test_save_before_set_project_raises(tmp_path: Path) -> None:
    provider = FilesystemSceneProvider(projects_root=tmp_path)

    with pytest.raises(RuntimeError, match="before set_project"):
        provider.save(Scene(scene_id="scene.test"))


def test_save_writes_scene_json(tmp_path: Path) -> None:
    _project_dir(tmp_path)
    provider = FilesystemSceneProvider(projects_root=tmp_path)
    provider.set_project(_PID)
    scene = Scene(scene_id="scene.saved")
    scene.add_object("o-1")

    provider.save(scene)

    persisted = read_scene_file(tmp_path / "abc-123" / "scene.json", project_id=_PID)
    assert persisted.scene_id == "scene.saved"
    assert persisted.list_objects() == ("o-1",)


def test_save_overwrites_existing(tmp_path: Path) -> None:
    _write_valid_scene_json(tmp_path, scene_id="scene.old")
    provider = FilesystemSceneProvider(projects_root=tmp_path)
    provider.set_project(_PID)
    scene = Scene(scene_id="scene.new")

    provider.save(scene)

    persisted = read_scene_file(tmp_path / "abc-123" / "scene.json", project_id=_PID)
    assert persisted.scene_id == "scene.new"
    assert persisted.list_objects() == ()


def test_save_uses_configured_project(tmp_path: Path) -> None:
    _project_dir(tmp_path, "abc-123")
    _project_dir(tmp_path, "def-456")
    provider = FilesystemSceneProvider(projects_root=tmp_path)
    provider.set_project(ProjectId("def-456"))
    scene = Scene(scene_id="scene.second")

    provider.save(scene)

    assert not (tmp_path / "abc-123" / "scene.json").exists()
    assert (tmp_path / "def-456" / "scene.json").is_file()


def test_save_does_not_use_cache(tmp_path: Path) -> None:
    _write_valid_scene_json(tmp_path, scene_id="scene.cached")
    provider = FilesystemSceneProvider(projects_root=tmp_path)
    provider.set_project(_PID)
    cached = provider.get_scene()
    replacement = Scene(scene_id="scene.replacement")
    replacement.add_object("o-2")

    provider.save(replacement)

    persisted = read_scene_file(tmp_path / "abc-123" / "scene.json", project_id=_PID)
    assert cached.scene_id == "scene.cached"
    assert persisted.scene_id == "scene.replacement"
    assert persisted.list_objects() == ("o-2",)
    assert provider.get_scene() is replacement


# ----- Error mapping ------------------------------------------------


def test_get_scene_raises_corrupted_on_invalid_json(tmp_path: Path) -> None:
    _project_dir(tmp_path)
    (tmp_path / "abc-123" / "scene.json").write_text("{not json", encoding="utf-8")
    provider = FilesystemSceneProvider(projects_root=tmp_path)
    provider.set_project(_PID)

    with pytest.raises(ProjectCorrupted):
        provider.get_scene()


def test_get_scene_raises_corrupted_on_invalid_schema(tmp_path: Path) -> None:
    _project_dir(tmp_path)
    (tmp_path / "abc-123" / "scene.json").write_text(
        json.dumps(
            {
                "schema_version": CURRENT_SCHEMA_VERSION + 1,
                "scene_id": "scene.test",
                "members": [],
                "relationships": [],
            }
        ),
        encoding="utf-8",
    )
    provider = FilesystemSceneProvider(projects_root=tmp_path)
    provider.set_project(_PID)

    with pytest.raises(ProjectCorrupted):
        provider.get_scene()


def test_get_scene_raises_storage_error_on_oserror(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _project_dir(tmp_path)
    (tmp_path / "abc-123" / "scene.json").write_text("{}", encoding="utf-8")

    def failing_open(self, *args, **kwargs):  # noqa: ANN001
        raise OSError("simulated I/O error")

    monkeypatch.setattr(Path, "open", failing_open)
    provider = FilesystemSceneProvider(projects_root=tmp_path)
    provider.set_project(_PID)

    with pytest.raises(ProjectStorageError):
        provider.get_scene()
