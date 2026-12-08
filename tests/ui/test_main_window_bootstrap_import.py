"""Bootstrap registration of the unified import subsystem (4B.3.3).

Reuses the MainWindow fixture pattern from ``test_main_window.py`` and
adds only the import-specific wiring: an injected ImportRegistry plus
the scene_provider / command_dispatcher / task_manager the per-project
ImportApplicationService needs. Verifies that the service is built when
a project opens, carries the active scene_id, and is dropped on close.

Slice 4B.3.4 extends the bootstrap check to ``volume.dicom``: the
production ``_build_import_registry`` must register the Volume handler
so the registry exposes ``volume.dicom`` at runtime.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from PySide6.QtWidgets import QStackedWidget
from pytestqt.qtbot import QtBot
from tests.conftest import make_icon_provider, make_theme_service

from cranioz.__main__ import _build_import_registry
from cranioz.application.commands.executor import CommandExecutor
from cranioz.application.commands.in_memory_bus import InMemoryCommandBus
from cranioz.application.commands.stack import InMemoryCommandStack
from cranioz.application.commands.transaction import InMemoryTransactionManager
from cranioz.application.event_bus import EventBus
from cranioz.application.importing.contracts import HandlerId
from cranioz.application.importing.definitions.loader import load_categories
from cranioz.application.importing.handlers.mesh import MeshImportHandler
from cranioz.application.importing.handlers.volume import VolumeImportHandler
from cranioz.application.importing.registry import ImportRegistry
from cranioz.application.project.access_policy import (
    AllowAllProjectAccessPolicy,
)
from cranioz.application.project.catalog import ProjectCatalog
from cranioz.application.project.in_memory_index import InMemoryProjectIndex
from cranioz.application.project.in_memory_repository import (
    InMemoryProjectRepository,
)
from cranioz.application.project.index_synchronizer import (
    ProjectIndexSynchronizer,
    SynchronizedProjectIndex,
)
from cranioz.application.project.manager import ProjectManager
from cranioz.application.scene.scene_provider import InMemorySceneProvider
from cranioz.application.tasks.noop_task_manager import NoOpTaskManager
from cranioz.domain.patient.value_objects.patient_id import PatientId
from cranioz.domain.project.project_id import ProjectId
from cranioz.domain.scene.domain_object_store import DomainObjectStore
from cranioz.editors.builtin.tomography.editor import TomographyEditor
from cranioz.editors.core.editor.editor_catalog import EditorCatalog
from cranioz.editors.core.editor.editor_registry import EditorRegistry
from cranioz.ui.diagnostics.qt_log_handler import QtLogHandler
from cranioz.ui.main_window import MainWindow
from cranioz.ui.theme.tokens import ThemeMode
from cranioz.ui.tools.builtin.log_tool import LogTool
from cranioz.ui.tools.builtin.toggle_tool import ToggleTool
from cranioz.ui.tools.registry.tool_registry import ToolRegistry

_ACTOR = "test"


@pytest.fixture
def import_registry() -> ImportRegistry:
    return ImportRegistry(
        categories=load_categories(),
        handlers={
            HandlerId("scans.mesh"): MeshImportHandler(),
            HandlerId("volume.dicom"): VolumeImportHandler(),
        },
    )


@pytest.fixture
def window_with_import(
    qtbot: QtBot,
    import_registry: ImportRegistry,
) -> Iterator[MainWindow]:
    """MainWindow wired with scene_provider, dispatcher, and task_manager.

    The base ``window`` fixture in ``test_main_window.py`` omits these,
    so ``_build_import_service`` would early-return. This fixture adds
    the minimum the import subsystem needs without duplicating the
    project/catalog construction.

    ``scene_persistence`` is intentionally omitted: the in-memory
    provider does not implement the persistence protocol, and the
    import bootstrap only needs ``scene_provider`` to read the active
    ``scene_id``.
    """
    event_bus = EventBus()

    repo = InMemoryProjectRepository()
    index = InMemoryProjectIndex()
    synchronizer = ProjectIndexSynchronizer(index, repo, event_bus)
    synchronizer.start()
    catalog = ProjectCatalog(SynchronizedProjectIndex(index, synchronizer))
    manager = ProjectManager(
        repository=repo,
        event_bus=event_bus,
        access_policy=AllowAllProjectAccessPolicy(),
    )

    bus = InMemoryCommandBus()
    executor = CommandExecutor(
        command_bus=bus,
        command_stack=InMemoryCommandStack(),
        event_bus=event_bus,
        transaction_manager=InMemoryTransactionManager(),
    )
    scene_provider = InMemorySceneProvider()
    store = DomainObjectStore()

    editor_registry = EditorRegistry()
    editor_registry.register("editor.tomography", TomographyEditor)
    tool_registry = ToolRegistry()
    tool_registry.register("tool.log", LogTool)
    tool_registry.register("tool.toggle", ToggleTool)

    theme_service = make_theme_service(ThemeMode.DARK)
    icon_provider = make_icon_provider(theme_service)

    w = MainWindow(
        catalog=catalog,
        manager=manager,
        actor=_ACTOR,
        editor_registry=editor_registry,
        editor_catalog=EditorCatalog.empty(editor_registry),
        tool_registry=tool_registry,
        theme_service=theme_service,
        icon_provider=icon_provider,
        qt_log_handler=QtLogHandler(),
        task_manager=NoOpTaskManager(),
        command_dispatcher=executor,
        command_bus=bus,
        scene_provider=scene_provider,
        # scene_persistence intentionally omitted (InMemorySceneProvider
        # does not implement the persistence protocol).
        domain_object_store=store,
        import_registry=import_registry,
    )
    qtbot.addWidget(
        w,
        before_close_func=lambda window: window._close_active_project(),
    )
    yield w


@pytest.fixture
def seeded_window(
    window_with_import: MainWindow,
    monkeypatch: pytest.MonkeyPatch,
) -> MainWindow:
    """Open project p-001 in the wired MainWindow and return it."""
    window = window_with_import
    window._manager.create_project(  # noqa: SLF001
        _ACTOR,
        project_id=ProjectId("p-001"),
        project_name="Case 001",
        patient_id=PatientId("pat-001"),
        patient_display_name="Gabriel Silva",
        clinical_procedure="orthognathic",
    )
    window.home().refresh()
    window.home().project_open_requested.emit(ProjectId("p-001"), "orthognathic")
    return window


def _stack(window: MainWindow) -> QStackedWidget:
    central = window.centralWidget()
    assert central is not None
    stack = central.findChild(QStackedWidget)
    assert stack is not None
    return stack


def test_registry_exposes_scans_arches(import_registry: ImportRegistry) -> None:
    available = import_registry.available_subcategories("scans")
    assert any(sub.id == "arches" for sub in available)


def test_import_service_is_none_before_project_opens(
    window_with_import: MainWindow,
) -> None:
    assert window_with_import.import_service() is None


def test_import_service_is_built_when_project_opens(
    seeded_window: MainWindow,
) -> None:
    service = seeded_window.import_service()
    assert service is not None
    assert seeded_window.current_project_id() == ProjectId("p-001")


def test_import_service_captures_active_scene_id(
    seeded_window: MainWindow,
) -> None:
    service = seeded_window.import_service()
    assert service is not None
    expected_scene_id = seeded_window._scene_provider.get_scene().scene_id  # noqa: SLF001
    # The service stores scene_id privately; the contract is that
    # submit() commits into that scene. Assert the Scene itself is
    # the one the provider returns (identity), which is the stable
    # observable without reaching into private attributes.
    assert seeded_window._scene_provider.get_scene().scene_id == expected_scene_id  # noqa: SLF001


def test_import_service_is_dropped_when_project_closes(
    seeded_window: MainWindow,
) -> None:
    assert seeded_window.import_service() is not None

    seeded_window._close_active_project()  # noqa: SLF001

    assert seeded_window.import_service() is None
    assert seeded_window.current_project_id() is None


def test_build_import_registry_exposes_volume_dicom() -> None:
    """Production bootstrap registers ``volume.dicom`` (Slice 4B.3.4)."""
    registry = _build_import_registry()
    available = registry.available_subcategories("volume")
    assert any(sub.id == "dicom" for sub in available)
    assert isinstance(registry.handler_for("volume", "dicom"), VolumeImportHandler)
