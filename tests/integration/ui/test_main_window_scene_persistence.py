"""Integration tests for MainWindow Scene autosave."""

from __future__ import annotations

from pathlib import Path

import pytest
from PySide6.QtWidgets import QMessageBox
from pytestqt.qtbot import QtBot
from tests.conftest import make_icon_provider, make_theme_service

from cranioz.application.event_bus import EventBus
from cranioz.application.project.access_policy import (
    AllowAllProjectAccessPolicy,
)
from cranioz.application.project.catalog import ProjectCatalog
from cranioz.application.project.errors import ProjectStorageError
from cranioz.application.project.in_memory_index import InMemoryProjectIndex
from cranioz.application.project.in_memory_repository import (
    InMemoryProjectRepository,
)
from cranioz.application.project.index_synchronizer import (
    ProjectIndexSynchronizer,
    SynchronizedProjectIndex,
)
from cranioz.application.project.manager import ProjectManager
from cranioz.domain.patient.value_objects.patient_id import PatientId
from cranioz.domain.project.project_id import ProjectId
from cranioz.editors.core.editor.editor_catalog import EditorCatalog
from cranioz.editors.core.editor.editor_registry import EditorRegistry
from cranioz.infrastructure.scene import filesystem_scene_provider
from cranioz.infrastructure.scene.filesystem_scene_provider import (
    FilesystemSceneProvider,
)
from cranioz.infrastructure.scene.scene_persistence import read_scene_file
from cranioz.ui.main_window import MainWindow
from cranioz.ui.theme.tokens import ThemeMode
from cranioz.ui.tools.registry.tool_registry import ToolRegistry
from cranioz.ui.workspace.workspace_spec import (
    PLACEHOLDER_EDITOR_CLASS,
    PLACEHOLDER_EDITOR_ID,
)

_ACTOR = "test-actor"
_P1 = ProjectId("p-001")
_P2 = ProjectId("p-002")


def _scene_path(projects_root: Path, project_id: ProjectId) -> Path:
    return projects_root / project_id.value / "scene.json"


def _build_window(
    qtbot: QtBot,
    projects_root: Path,
    *,
    with_persistence: bool,
) -> tuple[MainWindow, FilesystemSceneProvider | None]:
    repository = InMemoryProjectRepository()
    event_bus = EventBus()
    raw_index = InMemoryProjectIndex()
    synchronizer = ProjectIndexSynchronizer(raw_index, repository, event_bus)
    synchronizer.start()
    catalog = ProjectCatalog(SynchronizedProjectIndex(raw_index, synchronizer))
    manager = ProjectManager(
        repository=repository,
        event_bus=event_bus,
        access_policy=AllowAllProjectAccessPolicy(),
    )

    for index, project_id in enumerate((_P1, _P2), start=1):
        manager.create_project(
            _ACTOR,
            project_id=project_id,
            project_name=f"Case {index:03d}",
            patient_id=PatientId(f"pat-{index:03d}"),
            patient_display_name=f"Patient {index:03d}",
            clinical_procedure="orthognathic",
        )
        (projects_root / project_id.value).mkdir(parents=True, exist_ok=True)

    provider = FilesystemSceneProvider(projects_root) if with_persistence else None
    editor_registry = EditorRegistry()
    editor_registry.register(PLACEHOLDER_EDITOR_ID, PLACEHOLDER_EDITOR_CLASS)
    theme_service = make_theme_service(ThemeMode.DARK)
    icon_provider = make_icon_provider(theme_service)

    window = MainWindow(
        catalog=catalog,
        manager=manager,
        actor=_ACTOR,
        editor_registry=editor_registry,
        editor_catalog=EditorCatalog.empty(editor_registry),
        tool_registry=ToolRegistry(),
        theme_service=theme_service,
        icon_provider=icon_provider,
        scene_provider=provider,
        scene_persistence=provider,
    )
    qtbot.addWidget(
        window,
        before_close_func=lambda current: current._close_active_project(),  # noqa: SLF001
    )
    return window, provider


def _open(window: MainWindow, project_id: ProjectId) -> None:
    window.home().refresh()
    window.home().project_open_requested.emit(project_id, "orthognathic")


def test_timer_not_created_without_persistence(qtbot: QtBot, tmp_path: Path) -> None:
    window, _ = _build_window(qtbot, tmp_path, with_persistence=False)

    assert window._autosave_timer is None  # noqa: SLF001


def test_timer_created_with_persistence(qtbot: QtBot, tmp_path: Path) -> None:
    window, provider = _build_window(qtbot, tmp_path, with_persistence=True)
    assert provider is not None
    assert window._autosave_timer is not None  # noqa: SLF001
    assert window._autosave_timer.isActive() is False  # noqa: SLF001

    _open(window, _P1)

    assert window._autosave_timer.isActive() is True  # noqa: SLF001


def test_autosave_writes_on_revision_change(qtbot: QtBot, tmp_path: Path) -> None:
    window, provider = _build_window(qtbot, tmp_path, with_persistence=True)
    assert provider is not None
    _open(window, _P1)
    assert window._autosave_timer is not None  # noqa: SLF001
    window._autosave_timer.setInterval(10)  # noqa: SLF001

    provider.get_scene().add_object("o-autosave")

    path = _scene_path(tmp_path, _P1)
    qtbot.waitUntil(path.is_file, timeout=1_000)
    persisted = read_scene_file(path, project_id=_P1)
    assert persisted.list_objects() == ("o-autosave",)
    assert window._last_saved_revision == 1  # noqa: SLF001


def test_autosave_skips_when_no_change(qtbot: QtBot, tmp_path: Path) -> None:
    window, provider = _build_window(qtbot, tmp_path, with_persistence=True)
    assert provider is not None
    _open(window, _P1)
    assert window._autosave_timer is not None  # noqa: SLF001
    window._autosave_timer.stop()  # noqa: SLF001

    window._on_autosave_tick()  # noqa: SLF001

    assert not _scene_path(tmp_path, _P1).exists()
    assert window._last_saved_revision == 0  # noqa: SLF001
    assert window._scene_dirty is False  # noqa: SLF001


def test_autosave_failure_keeps_dirty(
    qtbot: QtBot,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    window, provider = _build_window(qtbot, tmp_path, with_persistence=True)
    assert provider is not None
    _open(window, _P1)
    assert window._autosave_timer is not None  # noqa: SLF001
    window._autosave_timer.stop()  # noqa: SLF001
    provider.get_scene().add_object("o-dirty")

    def failing_write(*args, **kwargs) -> None:  # noqa: ANN002, ANN003
        raise ProjectStorageError("simulated write failure")

    monkeypatch.setattr(
        "cranioz.infrastructure.scene.filesystem_scene_provider.write_scene_file",
        failing_write,
    )

    window._on_autosave_tick()  # noqa: SLF001

    assert window._last_saved_revision == 0  # noqa: SLF001
    assert window._scene_dirty is True  # noqa: SLF001
    assert not _scene_path(tmp_path, _P1).exists()


def test_autosave_retries_after_failure(
    qtbot: QtBot,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    window, provider = _build_window(qtbot, tmp_path, with_persistence=True)
    assert provider is not None
    _open(window, _P1)
    assert window._autosave_timer is not None  # noqa: SLF001
    window._autosave_timer.stop()  # noqa: SLF001
    provider.get_scene().add_object("o-retry")

    original_write = filesystem_scene_provider.write_scene_file
    attempts = 0

    def fail_once(*args, **kwargs) -> None:  # noqa: ANN002, ANN003
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            raise ProjectStorageError("simulated first write failure")
        original_write(*args, **kwargs)

    monkeypatch.setattr(filesystem_scene_provider, "write_scene_file", fail_once)

    window._on_autosave_tick()  # noqa: SLF001
    assert window._scene_dirty is True  # noqa: SLF001
    window._on_autosave_tick()  # noqa: SLF001

    assert attempts == 2
    assert window._scene_dirty is False  # noqa: SLF001
    assert read_scene_file(_scene_path(tmp_path, _P1), project_id=_P1).list_objects() == (
        "o-retry",
    )


def test_project_switch_does_not_mix_state(qtbot: QtBot, tmp_path: Path) -> None:
    window, provider = _build_window(qtbot, tmp_path, with_persistence=True)
    assert provider is not None
    _open(window, _P1)
    assert window._autosave_timer is not None  # noqa: SLF001
    window._autosave_timer.stop()  # noqa: SLF001
    provider.get_scene().add_object("o-p1")

    _open(window, _P2)

    assert read_scene_file(_scene_path(tmp_path, _P1), project_id=_P1).list_objects() == ("o-p1",)
    assert provider.current_project_id == _P2
    assert window._last_saved_revision == 0  # noqa: SLF001
    assert window._autosave_timer.isActive() is True  # noqa: SLF001

    window._autosave_timer.stop()  # noqa: SLF001
    provider.get_scene().add_object("o-p2")
    window._on_autosave_tick()  # noqa: SLF001

    assert read_scene_file(_scene_path(tmp_path, _P2), project_id=_P2).list_objects() == ("o-p2",)


def test_close_event_saves_last_revision_without_prompt(
    qtbot: QtBot,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    window, provider = _build_window(qtbot, tmp_path, with_persistence=True)
    assert provider is not None
    _open(window, _P1)
    assert window._autosave_timer is not None  # noqa: SLF001
    window._autosave_timer.stop()  # noqa: SLF001
    provider.get_scene().add_object("o-final")

    asked: list[str] = []
    monkeypatch.setattr(
        QMessageBox,
        "question",
        staticmethod(lambda *args, **kwargs: asked.append(args[1])),
    )

    window.close()

    persisted = read_scene_file(_scene_path(tmp_path, _P1), project_id=_P1)
    assert asked == []
    assert persisted.list_objects() == ("o-final",)
    assert window.current_project_id() is None
    assert provider.current_project_id is None
    assert window._autosave_timer.isActive() is False  # noqa: SLF001


def test_close_proceeds_when_final_save_fails(
    qtbot: QtBot,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    window, provider = _build_window(qtbot, tmp_path, with_persistence=True)
    assert provider is not None
    _open(window, _P1)
    assert window._autosave_timer is not None  # noqa: SLF001
    window._autosave_timer.stop()  # noqa: SLF001
    provider.get_scene().add_object("o-failed-final")

    def failing_write(*args, **kwargs) -> None:  # noqa: ANN002, ANN003
        raise ProjectStorageError("simulated final write failure")

    monkeypatch.setattr(
        "cranioz.infrastructure.scene.filesystem_scene_provider.write_scene_file",
        failing_write,
    )

    window._close_active_project()  # noqa: SLF001

    assert window.current_project_id() is None
    assert window.current_workspace() is None
    assert provider.current_project_id is None
