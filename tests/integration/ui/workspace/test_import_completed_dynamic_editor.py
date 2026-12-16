"""Integration test: ``import_completed`` wiring for dynamic Editors.

Slice 4B.4.5: Editors added after ``load_spec`` (via ``AddEditorDialog`` /
the Object Manager ``+``) must also have their ``import_completed`` signal
connected to ``Workspace.refresh_scene_editors`` so every Scene-driven
Editor reconciles after an import, regardless of when the Editor was
attached to the Workspace.
"""

from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import MagicMock

import pytest
from PySide6.QtCore import QObject, Signal
from pytestqt.qtbot import QtBot

from cranioz.application.commands.executor import CommandExecutor
from cranioz.application.commands.in_memory_bus import InMemoryCommandBus
from cranioz.application.commands.stack import InMemoryCommandStack
from cranioz.application.commands.transaction import InMemoryTransactionManager
from cranioz.application.event_bus import EventBus
from cranioz.application.project.context import ProjectContext
from cranioz.application.scene.scene_query import InMemorySceneQuery
from cranioz.application.tasks.noop_task_manager import NoOpTaskManager
from cranioz.application.telemetry.noop_sink import NoOpTelemetrySink
from cranioz.domain.patient.enums.patient_sex import PatientSex
from cranioz.domain.patient.patient_summary import PatientSummary
from cranioz.domain.patient.value_objects.patient_id import PatientId
from cranioz.domain.project.project_id import ProjectId
from cranioz.domain.project.project_metadata import ProjectMetadata
from cranioz.domain.project.project_status import ProjectStatus
from cranioz.editors.core.editor.editor_catalog import EditorCatalog
from cranioz.editors.core.editor.editor_registry import EditorRegistry
from cranioz.infrastructure.i18n.translation_service import IdentityTranslationService
from cranioz.ui.theme.tokens import ThemeMode
from cranioz.ui.tools.registry.tool_registry import ToolRegistry
from cranioz.ui.workspace.areas.placement import Placement
from cranioz.ui.workspace.specs.area_spec import AreaSpec
from cranioz.ui.workspace.specs.editor_layout_spec import EditorLayoutSpec
from cranioz.ui.workspace.specs.module_ui_spec import ModuleUISpec
from cranioz.ui.workspace.workspace import Workspace

# Local Imports (tests)
from tests.conftest import make_icon_provider, make_theme_service
from tests.fixtures.editors.test_editor import DummyEditor


class _EditorImportSignals(QObject):
    """Signal carrier so ``import_completed`` can be bound per instance."""

    import_completed = Signal()


class ImportAwareEditor(DummyEditor):
    """DummyEditor that exposes a per-instance ``import_completed`` signal.

    Mirrors ``ObjectListEditor``: the signal lives on a private QObject and
    is bound as an instance attribute so ``getattr`` resolves it.
    """

    def __init__(
        self,
        editor_id: str = "editor.test",
        title: str = "Test Editor",
    ) -> None:
        super().__init__(editor_id=editor_id, title=title)
        self._import_signals = _EditorImportSignals()
        self.import_completed = self._import_signals.import_completed

    def refresh_scene(self) -> None:
        """No-op Scene refresh so ``refresh_scene_editors`` can call it."""


@pytest.mark.qt
@pytest.mark.integration
def test_dynamic_editor_import_completed_triggers_refresh(
    qtbot: QtBot, tool_registry: ToolRegistry
) -> None:
    """An Editor attached after load_spec reconciles on import_completed."""
    event_bus = EventBus()
    command_bus = InMemoryCommandBus()
    command_dispatcher = CommandExecutor(
        command_bus=command_bus,
        command_stack=InMemoryCommandStack(),
        event_bus=event_bus,
        transaction_manager=InMemoryTransactionManager(),
    )
    scene_query = InMemorySceneQuery()
    task_manager = NoOpTaskManager()
    telemetry = NoOpTelemetrySink()
    translation_service = IdentityTranslationService()
    theme_service = make_theme_service(ThemeMode.DARK)
    icon_provider = make_icon_provider(theme_service)

    editor_registry = EditorRegistry()
    editor_registry.register("editor.dyn.base", ImportAwareEditor)
    editor_registry.register("editor.dyn.dynamic", ImportAwareEditor)

    workspace = Workspace(
        editor_registry=editor_registry,
        editor_catalog=EditorCatalog.empty(editor_registry),
        tool_registry=tool_registry,
        theme_service=theme_service,
        icon_provider=icon_provider,
        project_context=_minimal_project_context(),
        task_manager=task_manager,
        telemetry=telemetry,
        command_dispatcher=command_dispatcher,
        scene_query=scene_query,
        event_subscription=None,
        translation_service=translation_service,
    )
    qtbot.addWidget(workspace)

    spec = ModuleUISpec(
        areas=(
            AreaSpec(
                area_id="area.central",
                title="Central",
                placement=Placement.CENTRAL,
                editor_layout=EditorLayoutSpec.leaf("editor.dyn.base"),
            ),
        ),
    )
    workspace.load_spec(spec)

    build_result = workspace._build_result  # noqa: SLF001
    assert build_result is not None
    base_editors = build_result.editors("area.central")
    assert len(base_editors) == 1
    base_editor = base_editors[0]
    assert isinstance(base_editor, ImportAwareEditor)

    # Spy on the Workspace-wide refresh to detect reconcilation.
    refresh_spy = MagicMock(wraps=workspace.refresh_scene_editors)
    workspace.refresh_scene_editors = refresh_spy  # type: ignore[method-assign]

    # --- Editor present at load_spec time: import_completed is wired ---
    base_editor.import_completed.emit()
    refresh_spy.assert_called_once()

    # --- Editor added dynamically after load_spec time ---
    controller = build_result.area_editor_controller
    dynamic_editor = controller.attach_by_id("editor.dyn.dynamic", "area.central")
    dynamic_editor.initialize(workspace._editor_context_for("editor.dyn.dynamic"))
    workspace._connect_editor_import_completed(dynamic_editor)

    refresh_spy.reset_mock()
    dynamic_editor.import_completed.emit()
    refresh_spy.assert_called_once()


def _minimal_project_context() -> ProjectContext:
    pid = ProjectId("p-test")
    return ProjectContext(
        project_id=pid,
        metadata=ProjectMetadata(
            project_id=pid,
            project_name="Test",
            patient_id="pat-test",
            patient_display_name="Test",
            clinical_procedure="test",
            status=ProjectStatus.ACTIVE,
            created_at=datetime(2026, 1, 1, tzinfo=UTC),
            updated_at=datetime(2026, 1, 1, tzinfo=UTC),
            last_opened_at=None,
            schema_version=1,
        ),
        patient_summary=PatientSummary(
            patient_id=PatientId("pat-test"),
            display_name="Test",
            birth_date=None,
            sex=PatientSex.MALE,
        ),
    )
