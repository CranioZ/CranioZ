"""Integration tests for Workspace module selection and materialization."""

from __future__ import annotations

import pytest

from cranioz.application.event_bus import EventBus
from cranioz.application.flows.catalog import FlowCatalog
from cranioz.application.flows.definition import FlowDefinition, FlowStep
from cranioz.application.flows.in_memory_repository import InMemoryFlowRepository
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
from cranioz.domain.patient.value_objects.patient_id import PatientId
from cranioz.domain.project.project_id import ProjectId
from cranioz.editors.core.editor.editor_catalog import EditorCatalog
from cranioz.editors.core.editor.editor_registry import EditorRegistry
from cranioz.ui.main_window import MainWindow
from cranioz.ui.theme.tokens import ThemeMode
from cranioz.ui.tools.registry.tool_registry import ToolRegistry
from cranioz.ui.workspace.areas.placement import Placement
from cranioz.ui.workspace.module_controller import (
    WorkspaceModule,
    WorkspaceModuleController,
)
from cranioz.ui.workspace.specs.area_spec import AreaSpec
from cranioz.ui.workspace.specs.editor_layout_spec import EditorLayoutSpec
from cranioz.ui.workspace.specs.module_ui_spec import ModuleUISpec
from cranioz.ui.workspace.structure.modules_segment import ModulesSegment
from cranioz.ui.workspace.workspace import Workspace
from cranioz.ui.workspace.workspace_spec import (
    NO_MODULE,
    PLACEHOLDER_EDITOR_CLASS,
    PLACEHOLDER_EDITOR_ID,
)
from tests.conftest import make_icon_provider, make_theme_service


def _module_spec(
    title: str,
    *,
    editor_id: str = PLACEHOLDER_EDITOR_ID,
) -> ModuleUISpec:
    return ModuleUISpec(
        areas=(
            AreaSpec(
                area_id=f"area.central.{title.lower().replace(' ', '_')}",
                title=title,
                placement=Placement.CENTRAL,
                editor_layout=EditorLayoutSpec.leaf(editor_id),
            ),
        ),
    )


def _project_context():
    repository = InMemoryProjectRepository()
    manager = ProjectManager(
        repository=repository,
        event_bus=EventBus(),
        access_policy=AllowAllProjectAccessPolicy(),
    )
    project_id = ProjectId("p-modules")
    manager.create_project(
        "test-actor",
        project_id=project_id,
        project_name="Module Coupling",
        patient_id=PatientId("pat-modules"),
        patient_display_name="Test Patient",
        clinical_procedure="test",
    )
    return manager.open_project("test-actor", project_id)


def _workspace(qtbot) -> Workspace:
    theme_service = make_theme_service(ThemeMode.DARK)
    registry = EditorRegistry()
    registry.register(PLACEHOLDER_EDITOR_ID, PLACEHOLDER_EDITOR_CLASS)
    workspace = Workspace(
        editor_registry=registry,
        editor_catalog=EditorCatalog.empty(registry),
        tool_registry=ToolRegistry(),
        theme_service=theme_service,
        icon_provider=make_icon_provider(theme_service),
        project_context=_project_context(),
    )
    qtbot.addWidget(workspace)
    return workspace


@pytest.mark.qt
@pytest.mark.integration
def test_controller_activates_first_available_and_switches_modules(qtbot) -> None:
    workspace = _workspace(qtbot)
    theme_service = make_theme_service(ThemeMode.DARK)
    segment = ModulesSegment(make_icon_provider(theme_service))
    qtbot.addWidget(segment)

    controller = WorkspaceModuleController(
        workspace=workspace,
        segment=segment,
        modules=(
            WorkspaceModule("unavailable", "Unavailable", None),
            WorkspaceModule("module_a", "Module A", _module_spec("Module A")),
            WorkspaceModule("module_b", "Module B", _module_spec("Module B")),
        ),
        fallback_spec=NO_MODULE,
    )

    assert controller.bind_initial() == "module_a"
    assert segment.module_ids() == ("unavailable", "module_a", "module_b")
    assert segment.available_module_ids() == ("module_a", "module_b")
    assert segment.selected_module_id() == "module_a"
    assert workspace.areas()[0].title == "Module A"

    segment._module_buttons["module_b"].click()  # noqa: SLF001

    assert segment.selected_module_id() == "module_b"
    assert controller.active_module_id == "module_b"
    assert workspace.areas()[0].title == "Module B"


@pytest.mark.qt
@pytest.mark.integration
def test_controller_uses_fallback_when_no_module_is_available(qtbot) -> None:
    workspace = _workspace(qtbot)
    theme_service = make_theme_service(ThemeMode.DARK)
    segment = ModulesSegment(make_icon_provider(theme_service))
    qtbot.addWidget(segment)
    controller = WorkspaceModuleController(
        workspace=workspace,
        segment=segment,
        modules=(WorkspaceModule("stub", "Stub", None),),
        fallback_spec=NO_MODULE,
    )

    assert controller.bind_initial() is None
    assert segment.selected_module_id() is None
    assert workspace.areas()[0].title == "No Module"


@pytest.mark.qt
@pytest.mark.integration
def test_controller_preserves_previous_module_when_activation_fails(qtbot) -> None:
    workspace = _workspace(qtbot)
    theme_service = make_theme_service(ThemeMode.DARK)
    segment = ModulesSegment(make_icon_provider(theme_service))
    qtbot.addWidget(segment)
    controller = WorkspaceModuleController(
        workspace=workspace,
        segment=segment,
        modules=(
            WorkspaceModule("module_a", "Module A", _module_spec("Module A")),
            WorkspaceModule(
                "broken",
                "Broken",
                _module_spec("Broken", editor_id="editor.missing"),
            ),
        ),
        fallback_spec=NO_MODULE,
    )
    controller.bind_initial()

    with pytest.raises(KeyError):
        controller.activate("broken")

    assert controller.active_module_id == "module_a"
    assert segment.selected_module_id() == "module_a"
    assert workspace.areas()[0].title == "Module A"


@pytest.mark.qt
@pytest.mark.integration
def test_main_window_populates_modules_from_selected_flow(qtbot) -> None:
    event_bus = EventBus()
    project_repository = InMemoryProjectRepository()
    index = InMemoryProjectIndex()
    synchronizer = ProjectIndexSynchronizer(index, project_repository, event_bus)
    synchronizer.start()
    project_catalog = ProjectCatalog(SynchronizedProjectIndex(index, synchronizer))
    manager = ProjectManager(
        repository=project_repository,
        event_bus=event_bus,
        access_policy=AllowAllProjectAccessPolicy(),
    )
    project_id = ProjectId("p-flow")
    manager.create_project(
        "test-actor",
        project_id=project_id,
        project_name="Flow Modules",
        patient_id=PatientId("pat-flow"),
        patient_display_name="Test Patient",
        clinical_procedure="test",
    )

    flow = FlowDefinition(
        flow_id="module_flow",
        name_key="flows.module_flow.name",
        version=1,
        steps=(
            FlowStep("first", "modules.module_a", "module_a"),
            FlowStep("stub", "modules.module_stub", "module_stub"),
            FlowStep("second", "modules.module_b", "module_b"),
        ),
    )
    flow_repository = InMemoryFlowRepository()
    flow_repository.add(flow)

    registry = EditorRegistry()
    registry.register(PLACEHOLDER_EDITOR_ID, PLACEHOLDER_EDITOR_CLASS)
    theme_service = make_theme_service(ThemeMode.DARK)
    window = MainWindow(
        catalog=project_catalog,
        manager=manager,
        actor="test-actor",
        editor_registry=registry,
        editor_catalog=EditorCatalog.empty(registry),
        tool_registry=ToolRegistry(),
        theme_service=theme_service,
        icon_provider=make_icon_provider(theme_service),
        flow_catalog=FlowCatalog(flow_repository),
        workspace_module_specs={
            "module_a": _module_spec("Module A"),
            "module_b": _module_spec("Module B"),
        },
    )
    qtbot.addWidget(window)
    window.resize(1000, 650)
    window.show()
    qtbot.wait(50)

    window.home().project_open_requested.emit(project_id, "module_flow")
    qtbot.wait(100)

    workspace = window.current_workspace()
    assert workspace is not None
    segment = workspace.top_overlay().center_segment().findChild(ModulesSegment)
    assert segment is not None
    assert segment.module_ids() == ("module_a", "module_stub", "module_b")
    assert segment.available_module_ids() == ("module_a", "module_b")
    assert segment.selected_module_id() == "module_a"
    assert workspace.areas()[0].title == "Module A"

    segment._module_buttons["module_b"].click()  # noqa: SLF001
    qtbot.wait(50)

    assert segment.selected_module_id() == "module_b"
    assert workspace.areas()[0].title == "Module B"


@pytest.mark.qt
@pytest.mark.integration
def test_controller_closes_inactive_and_unavailable_modules_without_switching(qtbot) -> None:
    workspace = _workspace(qtbot)
    theme_service = make_theme_service(ThemeMode.DARK)
    segment = ModulesSegment(make_icon_provider(theme_service))
    qtbot.addWidget(segment)
    controller = WorkspaceModuleController(
        workspace=workspace,
        segment=segment,
        modules=(
            WorkspaceModule("module_a", "Module A", _module_spec("Module A")),
            WorkspaceModule("unavailable", "Unavailable", None),
            WorkspaceModule("module_b", "Module B", _module_spec("Module B")),
        ),
        fallback_spec=NO_MODULE,
    )
    controller.bind_initial()

    segment._close_buttons["unavailable"].click()  # noqa: SLF001
    assert segment.module_ids() == ("module_a", "module_b")
    assert controller.active_module_id == "module_a"
    assert segment.selected_module_id() == "module_a"
    assert workspace.areas()[0].title == "Module A"

    segment._close_buttons["module_b"].click()  # noqa: SLF001
    assert segment.module_ids() == ("module_a",)
    assert controller.active_module_id == "module_a"
    assert segment.selected_module_id() == "module_a"
    assert workspace.areas()[0].title == "Module A"


@pytest.mark.qt
@pytest.mark.integration
def test_controller_activates_previous_available_module_on_close_and_falls_back(qtbot) -> None:
    workspace = _workspace(qtbot)
    theme_service = make_theme_service(ThemeMode.DARK)
    segment = ModulesSegment(make_icon_provider(theme_service))
    qtbot.addWidget(segment)
    controller = WorkspaceModuleController(
        workspace=workspace,
        segment=segment,
        modules=(
            WorkspaceModule("module_a", "Module A", _module_spec("Module A")),
            WorkspaceModule("module_b", "Module B", _module_spec("Module B")),
            WorkspaceModule("module_c", "Module C", _module_spec("Module C")),
        ),
        fallback_spec=NO_MODULE,
    )
    controller.bind_initial()
    controller.activate("module_c")

    # Closing the active module activates the previous available one.
    segment._close_buttons["module_c"].click()  # noqa: SLF001
    assert segment.module_ids() == ("module_a", "module_b")
    assert controller.active_module_id == "module_b"
    assert segment.selected_module_id() == "module_b"
    assert workspace.areas()[0].title == "Module B"

    # Closing the active module again activates module_a.
    segment._close_buttons["module_b"].click()  # noqa: SLF001
    assert segment.module_ids() == ("module_a",)
    assert controller.active_module_id == "module_a"
    assert segment.selected_module_id() == "module_a"
    assert workspace.areas()[0].title == "Module A"

    # Closing the last module falls back to NO_MODULE while keeping the add button.
    segment._close_buttons["module_a"].click()  # noqa: SLF001
    assert segment.module_ids() == ()
    assert controller.active_module_id is None
    assert segment.selected_module_id() is None
    assert workspace.areas()[0].title == "No Module"
    assert segment._layout.count() == 1  # noqa: SLF001
    assert segment._layout.itemAt(0).widget() is segment._add_button  # noqa: SLF001


@pytest.mark.qt
@pytest.mark.integration
def test_controller_activates_next_when_closing_first_active_module(qtbot) -> None:
    workspace = _workspace(qtbot)
    theme_service = make_theme_service(ThemeMode.DARK)
    segment = ModulesSegment(make_icon_provider(theme_service))
    qtbot.addWidget(segment)
    controller = WorkspaceModuleController(
        workspace=workspace,
        segment=segment,
        modules=(
            WorkspaceModule("module_a", "Module A", _module_spec("Module A")),
            WorkspaceModule("module_b", "Module B", _module_spec("Module B")),
        ),
        fallback_spec=NO_MODULE,
    )
    controller.bind_initial()

    segment._close_buttons["module_a"].click()  # noqa: SLF001

    assert segment.module_ids() == ("module_b",)
    assert controller.active_module_id == "module_b"
    assert segment.selected_module_id() == "module_b"
    assert workspace.areas()[0].title == "Module B"


@pytest.mark.qt
@pytest.mark.integration
def test_controller_close_module_edge_cases_and_dispose(qtbot) -> None:
    workspace = _workspace(qtbot)
    theme_service = make_theme_service(ThemeMode.DARK)
    segment = ModulesSegment(make_icon_provider(theme_service))
    qtbot.addWidget(segment)
    controller = WorkspaceModuleController(
        workspace=workspace,
        segment=segment,
        modules=(WorkspaceModule("module_a", "Module A", _module_spec("Module A")),),
        fallback_spec=NO_MODULE,
    )
    controller.bind_initial()

    with pytest.raises(KeyError, match="unknown module_id"):
        controller.close_module("missing")

    assert controller.close_module("module_a") is True
    assert controller.close_module("module_a") is False

    # Re-bind, dispose, and verify close signals no longer mutate controller state.
    controller.bind_initial()
    controller.dispose()
    segment._close_buttons["module_a"].click()  # noqa: SLF001
    assert controller.active_module_id == "module_a"
    assert len(controller.open_modules()) == 1
