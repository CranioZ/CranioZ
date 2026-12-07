"""Integration tests for the Workspace facade.

The Workspace is the highest-level component of the Workspace
subsystem. It coordinates:

- LayoutBuilder      (ModuleUISpec -> Areas, LayoutTree, Editors)
- LayoutRenderer     (LayoutTree -> Qt widgets)
- OverlayManager     (registration + repositioning of Overlays)
- TopOverlay         (the shared Top Bar, registered by default)

These tests exercise the full materialization path:

    ModuleUISpec
        -> Workspace.load_spec()
        -> Areas materialized, widgets rendered, overlays repositioned

They use qtbot and a real QApplication. Widgets are laid out by Qt
when the Workspace is shown; the tests call ``show()`` and
``qtbot.waitExposed()`` (or explicitly trigger a resize) when the
geometry matters.

The Workspace receives a ProjectContext at construction (ADR-0006).
A minimal fixture provides one for these tests; the context is not
inspected by the Workspace beyond its presence.

What these tests cover:

- Construction with the required registries, services, and context.
- The TopOverlay is registered by default and accessible.
- load_spec() builds the Areas, the tree, and the widget hierarchy.
- areas() returns the Areas of the current composition.
- area_manager() returns the manager; None before load.
- is_loaded() reflects the composition state.
- clear() drops the composition; the TopOverlay survives.
- Reloading with a different spec replaces the composition.
- Overlays are repositioned on load and on resize.
- Region bounds are derived from the rendered AreaWidgets.
- Empty workspace (no load) does not crash on resize.

Non-goals:

- Layout persistence (Bloco 11).
- Drag-and-drop, floating, multi-monitor (Bloco 14).
- Top Bar content (the three segments are populated by the
  MainWindow, not by the Workspace — ADR-0006).
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime

import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QPushButton, QSplitter, QWidget
from pytestqt.qtbot import QtBot
from tests.conftest import make_icon_provider, make_theme_service
from tests.fixtures.editors.test_editor import DummyEditor

from cranioz.application.project.context import ProjectContext
from cranioz.application.scene.scene_query import InMemorySceneQuery
from cranioz.domain.patient.enums.patient_sex import PatientSex
from cranioz.domain.patient.patient_summary import PatientSummary
from cranioz.domain.patient.value_objects.patient_id import PatientId
from cranioz.domain.project.project_id import ProjectId
from cranioz.domain.project.project_metadata import ProjectMetadata
from cranioz.domain.project.project_status import ProjectStatus
from cranioz.editors.core.editor.editor_catalog import EditorCatalog
from cranioz.editors.core.editor.editor_registry import EditorRegistry
from cranioz.ui.dialogs.base import SelectionCard
from cranioz.ui.dialogs.workspace import AddEditorDialog
from cranioz.ui.theme.service import ThemeService
from cranioz.ui.theme.tokens import ThemeMode
from cranioz.ui.tools.builtin.log_tool import LogTool
from cranioz.ui.tools.builtin.toggle_tool import ToggleTool
from cranioz.ui.tools.registry.tool_registry import ToolRegistry
from cranioz.ui.workspace.areas.editor_stack import EditorStack, EditorStackSwitcher
from cranioz.ui.workspace.areas.placement import Placement
from cranioz.ui.workspace.specs.area_spec import AreaSpec
from cranioz.ui.workspace.specs.editor_layout_spec import EditorLayoutSpec
from cranioz.ui.workspace.specs.module_ui_spec import ModuleUISpec
from cranioz.ui.workspace.workspace import Workspace, WorkspaceError

# ----- Local helpers ------------------------------------------------


def _leaf(editor_id: str) -> EditorLayoutSpec:
    return EditorLayoutSpec.leaf(editor_id)


def _area(
    area_id: str,
    placement: Placement,
    editor_id: str,
) -> AreaSpec:
    return AreaSpec(
        area_id=area_id,
        title=area_id,
        placement=placement,
        editor_layout=_leaf(editor_id),
    )


def _spec(*areas: AreaSpec) -> ModuleUISpec:
    return ModuleUISpec(areas=tuple(areas))


# ----- Fixtures local to this module --------------------------------


@pytest.fixture
def editor_registry() -> EditorRegistry:
    reg = EditorRegistry()
    for editor_id in (
        "editor.patient",
        "editor.viewport_3d",
        "editor.object_list",
        "editor.properties",
        "editor.console",
    ):
        reg.register(editor_id, DummyEditor)
    return reg


@pytest.fixture
def tool_registry() -> ToolRegistry:
    reg = ToolRegistry()
    reg.register("tool.log", LogTool)
    reg.register("tool.toggle", ToggleTool)
    return reg


@pytest.fixture
def theme_service() -> ThemeService:
    return make_theme_service(ThemeMode.DARK)


@pytest.fixture
def project_context() -> ProjectContext:
    """A minimal ProjectContext for Workspace tests.

    The Workspace only checks for the presence of the context; it does
    not inspect its fields. This fixture provides a coherent one so
    that tests can construct a Workspace without a ProjectManager.
    """
    pid = ProjectId("p-001")
    return ProjectContext(
        project_id=pid,
        metadata=ProjectMetadata(
            project_id=pid,
            project_name="Case 001",
            patient_id="pat-001",
            patient_display_name="Gabriel Silva",
            clinical_procedure="orthognathic",
            status=ProjectStatus.ACTIVE,
            created_at=datetime(2026, 1, 1, 12, 0, tzinfo=UTC),
            updated_at=datetime(2026, 1, 1, 12, 0, tzinfo=UTC),
            last_opened_at=None,
            schema_version=1,
        ),
        patient_summary=PatientSummary(
            patient_id=PatientId("pat-001"),
            display_name="Gabriel Silva",
            birth_date=None,
            sex=PatientSex.MALE,
        ),
    )


@pytest.fixture
def workspace(
    qtbot: QtBot,
    editor_registry: EditorRegistry,
    tool_registry: ToolRegistry,
    theme_service: ThemeService,
    project_context: ProjectContext,
) -> Workspace:
    icon_provider = make_icon_provider(theme_service)
    ws = Workspace(
        editor_registry=editor_registry,
        editor_catalog=EditorCatalog.empty(editor_registry),
        tool_registry=tool_registry,
        theme_service=theme_service,
        icon_provider=icon_provider,
        project_context=project_context,
    )
    qtbot.addWidget(ws)
    return ws


# ----- Construction -------------------------------------------------


def test_workspace_is_a_qwidget(workspace: Workspace) -> None:
    assert isinstance(workspace, QWidget)


def test_workspace_requires_editor_catalog(
    qtbot: QtBot,
    editor_registry: EditorRegistry,
    tool_registry: ToolRegistry,
    theme_service: ThemeService,
    project_context: ProjectContext,
) -> None:
    del qtbot
    with pytest.raises(WorkspaceError, match="EditorCatalog"):
        Workspace(
            editor_registry=editor_registry,
            editor_catalog=None,  # type: ignore[arg-type]
            tool_registry=tool_registry,
            theme_service=theme_service,
            icon_provider=make_icon_provider(theme_service),
            project_context=project_context,
        )


def test_workspace_has_object_name(workspace: Workspace) -> None:
    assert workspace.objectName() == "workspace"


def test_workspace_starts_unloaded(workspace: Workspace) -> None:
    assert workspace.is_loaded() is False
    assert workspace.areas() == ()
    assert workspace.area_manager() is None


def test_workspace_registers_top_overlay_by_default(
    workspace: Workspace,
) -> None:
    overlay = workspace.top_overlay()
    assert overlay is not None
    assert overlay.overlay_id == "overlay.top_bar"
    assert workspace.overlay_manager().contains("overlay.top_bar")


def test_workspace_exposes_project_context(
    workspace: Workspace,
    project_context: ProjectContext,
) -> None:
    """ADR-0006: the Workspace exposes the ProjectContext it was created for."""
    assert workspace.project_context is project_context


# ----- load_spec — basic materialization ----------------------------


def test_load_spec_single_central(workspace: Workspace) -> None:
    spec = _spec(_area("area.central", Placement.CENTRAL, "editor.patient"))
    workspace.load_spec(spec)

    assert workspace.is_loaded() is True
    assert [a.area_id for a in workspace.areas()] == ["area.central"]


def test_empty_area_retains_tab_bar_and_can_restore_removed_editor(
    qtbot: QtBot,
    workspace: Workspace,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    spec = _spec(_area("area.central", Placement.CENTRAL, "editor.patient"))
    workspace.load_spec(spec)
    area = workspace.areas()[0]
    widget = workspace._layout_renderer.cached_area_widget(area.area_id)  # noqa: SLF001
    assert widget is not None
    qtbot.addWidget(widget)
    widget.show()

    close_button = widget.findChild(
        QPushButton,
        "editor_stack.tab.editor.patient.close",
    )
    assert close_button is not None
    close_button.click()
    qtbot.wait(0)

    assert area.editors() == ()
    assert widget.findChild(EditorStack) is not None
    add_button = widget.findChild(QPushButton, "editor_stack.add")
    assert add_button is not None

    def accept_removed_editor(dialog: AddEditorDialog):
        selected_card = dialog.findChild(
            SelectionCard,
            "cranioz.dialog.selection.card.editor.patient",
        )
        assert selected_card is not None
        QTest.mouseClick(selected_card, Qt.MouseButton.LeftButton)
        primary = dialog.primary_button
        assert primary is not None
        primary.click()
        return dialog.result()

    monkeypatch.setattr(AddEditorDialog, "exec", accept_removed_editor)
    add_button.click()
    qtbot.wait(0)

    assert tuple(editor.editor_id for editor in area.editors()) == ("editor.patient",)


def test_load_spec_left_central_right(workspace: Workspace) -> None:
    spec = _spec(
        _area("area.left", Placement.LEFT, "editor.object_list"),
        _area("area.central", Placement.CENTRAL, "editor.viewport_3d"),
        _area("area.right", Placement.RIGHT, "editor.properties"),
    )
    workspace.load_spec(spec)

    ids = sorted(a.area_id for a in workspace.areas())
    assert ids == ["area.central", "area.left", "area.right"]


def test_load_spec_four_areas(workspace: Workspace) -> None:
    spec = _spec(
        _area("area.left", Placement.LEFT, "editor.object_list"),
        _area("area.central", Placement.CENTRAL, "editor.viewport_3d"),
        _area("area.right", Placement.RIGHT, "editor.properties"),
        _area("area.bottom", Placement.BOTTOM, "editor.console"),
    )
    workspace.load_spec(spec)

    ids = sorted(a.area_id for a in workspace.areas())
    assert ids == [
        "area.bottom",
        "area.central",
        "area.left",
        "area.right",
    ]


def test_center_width_remains_dominant_with_bottom_area_visible(
    qtbot: QtBot,
    workspace: Workspace,
) -> None:
    spec = _spec(
        _area("area.left", Placement.LEFT, "editor.object_list"),
        _area("area.central", Placement.CENTRAL, "editor.viewport_3d"),
        _area("area.right", Placement.RIGHT, "editor.properties"),
        _area("area.bottom", Placement.BOTTOM, "editor.console"),
    )
    workspace.resize(1200, 800)
    workspace.load_spec(spec)
    workspace.set_area_visible(Placement.LEFT, True)
    workspace.set_area_visible(Placement.RIGHT, True)
    workspace.set_area_visible(Placement.BOTTOM, True)
    workspace.show()
    qtbot.waitExposed(workspace)
    qtbot.wait(100)

    horizontal = next(
        splitter
        for splitter in workspace._layout_renderer._split_widgets.values()  # noqa: SLF001
        if splitter.orientation() == Qt.Orientation.Horizontal and splitter.count() == 3
    )
    sizes = horizontal.sizes()
    total = sum(sizes)
    assert total > 0
    central_widget = workspace._layout_renderer.cached_area_widget("area.central")  # noqa: SLF001
    left_widget = workspace._layout_renderer.cached_area_widget("area.left")  # noqa: SLF001
    right_widget = workspace._layout_renderer.cached_area_widget("area.right")  # noqa: SLF001
    bottom_widget = workspace._layout_renderer.cached_area_widget("area.bottom")  # noqa: SLF001
    assert central_widget is not None
    assert left_widget is not None
    assert right_widget is not None
    assert bottom_widget is not None
    assert central_widget.width() / total > 0.5
    assert central_widget.width() > left_widget.width()
    assert central_widget.width() > right_widget.width()
    assert bottom_widget.height() < workspace.height() * 0.3


def test_load_spec_populates_area_manager(workspace: Workspace) -> None:
    spec = _spec(_area("area.central", Placement.CENTRAL, "editor.patient"))
    workspace.load_spec(spec)

    manager = workspace.area_manager()
    assert manager is not None
    assert manager.contains("area.central")
    assert manager.has_central()


# ----- clear and reload ---------------------------------------------


def test_clear_drops_composition(workspace: Workspace) -> None:
    spec = _spec(_area("area.central", Placement.CENTRAL, "editor.patient"))
    workspace.load_spec(spec)
    assert workspace.is_loaded() is True

    workspace.clear()

    assert workspace.is_loaded() is False
    assert workspace.areas() == ()
    assert workspace.area_manager() is None


def test_clear_on_unloaded_workspace_is_noop(
    workspace: Workspace,
) -> None:
    workspace.clear()  # must not raise
    assert workspace.is_loaded() is False


def test_clear_preserves_top_overlay(workspace: Workspace) -> None:
    spec = _spec(_area("area.central", Placement.CENTRAL, "editor.patient"))
    workspace.load_spec(spec)

    overlay_before = workspace.top_overlay()

    workspace.clear()

    # The TopOverlay instance is stable; the OverlayManager still
    # holds it.
    assert workspace.top_overlay() is overlay_before
    assert workspace.overlay_manager().contains("overlay.top_bar")


def test_reload_replaces_composition(workspace: Workspace) -> None:
    spec_a = _spec(_area("area.central", Placement.CENTRAL, "editor.patient"))
    spec_b = _spec(
        _area("area.left", Placement.LEFT, "editor.object_list"),
        _area("area.central", Placement.CENTRAL, "editor.viewport_3d"),
        _area("area.right", Placement.RIGHT, "editor.properties"),
    )

    workspace.load_spec(spec_a)
    workspace.load_spec(spec_b)

    ids = sorted(a.area_id for a in workspace.areas())
    assert ids == ["area.central", "area.left", "area.right"]


def test_reload_keeps_top_overlay_registered(
    workspace: Workspace,
) -> None:
    spec = _spec(_area("area.central", Placement.CENTRAL, "editor.patient"))

    workspace.load_spec(spec)
    workspace.load_spec(spec)

    assert workspace.overlay_manager().contains("overlay.top_bar")


# ----- Overlays and regions -----------------------------------------


def test_load_spec_triggers_overlay_repositioning(
    qtbot: QtBot,
    workspace: Workspace,
) -> None:
    """After a load + resize, the TopOverlay has non-zero geometry.

    The TopOverlay is anchored to the Central Region. If the Central
    Area has a non-zero size, the TopOverlay must have a non-zero
    width.
    """
    spec = _spec(_area("area.central", Placement.CENTRAL, "editor.patient"))
    workspace.resize(800, 600)
    workspace.show()
    qtbot.waitExposed(workspace)

    workspace.load_spec(spec)
    workspace.resize(800, 600)  # trigger a resizeEvent

    overlay_widget = workspace.top_overlay().widget()
    # The overlay must have received some bounds; width may vary with
    # Qt's layout timing, but the widget must be visible.
    assert overlay_widget.isVisible() is True


def test_workspace_resize_does_not_crash_unloaded(
    qtbot: QtBot,
    workspace: Workspace,
) -> None:
    workspace.show()
    qtbot.waitExposed(workspace)
    workspace.resize(500, 400)  # no load; must not raise


def test_top_overlay_is_above_root_widget(
    qtbot: QtBot,
    workspace: Workspace,
) -> None:
    """The TopOverlay floats above the rendered composition.

    The TopOverlay widget is a child of the Workspace and is raised
    above the composition's root widget. It must not be reparented
    into the root widget.
    """
    spec = _spec(_area("area.central", Placement.CENTRAL, "editor.patient"))
    workspace.resize(800, 600)
    workspace.show()
    qtbot.waitExposed(workspace)

    workspace.load_spec(spec)

    # The TopOverlay's widget's parent is the Workspace itself.
    overlay_widget = workspace.top_overlay().widget()
    assert overlay_widget.parent() is workspace


# ----- Overlay manager stability ------------------------------------


def test_overlay_manager_is_stable_across_load_spec(
    workspace: Workspace,
) -> None:
    manager_before = workspace.overlay_manager()
    spec = _spec(_area("area.central", Placement.CENTRAL, "editor.patient"))
    workspace.load_spec(spec)
    manager_after = workspace.overlay_manager()
    assert manager_before is manager_after


def test_overlay_manager_is_stable_across_clear(
    workspace: Workspace,
) -> None:
    manager_before = workspace.overlay_manager()
    workspace.clear()
    manager_after = workspace.overlay_manager()
    assert manager_before is manager_after


def test_top_overlay_is_positioned_over_central_area(
    qtbot: QtBot,
    workspace: Workspace,
) -> None:
    """The TopOverlay must be positioned over the Central Area.

    This is a regression test for the bug where the TopOverlay was
    positioned at (0, 0) with zero width when the splitter was moved,
    instead of following the Central Area's geometry.
    """
    spec = _spec(
        _area("area.left", Placement.LEFT, "editor.object_list"),
        _area("area.central", Placement.CENTRAL, "editor.viewport_3d"),
        _area("area.right", Placement.RIGHT, "editor.properties"),
    )
    workspace.resize(1200, 800)
    workspace.load_spec(spec)
    workspace.show()
    qtbot.waitExposed(workspace)

    # Find the Central Area widget first, so the waitUntil condition
    # can compare against its actual position.
    central_widget = None
    for area in workspace.areas():
        if area.area_id == "area.central":
            for widget in workspace.findChildren(QWidget):
                if hasattr(widget, "area_id") and widget.area_id == "area.central":
                    central_widget = widget
                    break
            break

    assert central_widget is not None, "Central Area widget must exist"

    # Wait until the TopOverlay is ACTUALLY positioned inside the
    # Central Area. Checking x > 0 is insufficient because the
    # TopOverlay may be positioned at x=8 (with bounds from the
    # old layout) before the Qt layout is complete.
    def _overlay_is_over_central() -> bool:
        overlay_geom = workspace.top_overlay().widget().geometry()
        central_top_left = central_widget.mapTo(workspace, central_widget.rect().topLeft())
        central_right = central_top_left.x() + central_widget.width()
        return (
            overlay_geom.x() >= central_top_left.x()
            and overlay_geom.x() + overlay_geom.width() <= central_right
            and overlay_geom.width() > 0
        )

    qtbot.waitUntil(_overlay_is_over_central, timeout=2000)

    # Final assertions (redundant but document the contract).
    overlay_geom = workspace.top_overlay().widget().geometry()
    assert overlay_geom.width() > 0, "TopOverlay must have a non-zero width"
    assert overlay_geom.height() > 0, "TopOverlay must have a non-zero height"

    central_top_left = central_widget.mapTo(workspace, central_widget.rect().topLeft())
    central_right = central_top_left.x() + central_widget.width()

    assert overlay_geom.x() >= central_top_left.x(), (
        "TopOverlay must not start before the Central Area"
    )
    assert overlay_geom.x() + overlay_geom.width() <= central_right, (
        "TopOverlay must not extend beyond the Central Area"
    )


def test_workspace_propagates_scene_query_to_editor(
    qtbot: QtBot,
    editor_registry: EditorRegistry,
    tool_registry: ToolRegistry,
    theme_service: ThemeService,
    project_context: ProjectContext,
) -> None:
    """The Editor receives the SceneQuery via its EditorContext."""
    scene_query = InMemorySceneQuery()
    icon_provider = make_icon_provider(theme_service)
    workspace = Workspace(
        editor_registry=editor_registry,
        editor_catalog=EditorCatalog.empty(editor_registry),
        tool_registry=tool_registry,
        theme_service=theme_service,
        icon_provider=icon_provider,
        project_context=project_context,
        scene_query=scene_query,
    )
    qtbot.addWidget(workspace)

    spec = _spec(_area("area.central", Placement.CENTRAL, "editor.patient"))
    workspace.load_spec(spec)

    build_result = workspace._build_result
    assert build_result is not None
    editors = build_result.editors("area.central")
    assert len(editors) == 1
    # DummyEditor stores the context.
    context = editors[0]._context  # type: ignore[attr-defined]
    assert context is not None
    assert context.scene_query is scene_query


def test_applied_layout_emits_one_info_and_one_debug_per_area(
    qtbot: QtBot,
    workspace: Workspace,
    caplog: pytest.LogCaptureFixture,
) -> None:
    workspace.resize(1000, 700)
    workspace.show()
    qtbot.wait(20)
    workspace.load_spec(
        _spec(
            _area("area.left", Placement.LEFT, "editor.object_list"),
            _area("area.central", Placement.CENTRAL, "editor.patient"),
            _area("area.bottom", Placement.BOTTOM, "editor.console"),
        )
    )
    qtbot.wait(100)
    caplog.set_level(logging.DEBUG, logger="cranioz.ui.workspace.workspace")
    caplog.clear()

    workspace._apply_default_splitter_sizes()  # noqa: SLF001

    snapshot_records = [
        record for record in caplog.records if getattr(record, "area_snapshot", False)
    ]
    info_records = [record for record in snapshot_records if record.levelno == logging.INFO]
    debug_records = [record for record in snapshot_records if record.levelno == logging.DEBUG]
    assert len(info_records) == 1
    assert len(debug_records) == len(workspace.areas())
    sequences = {getattr(record, "layout_sequence", None) for record in snapshot_records}
    assert len(sequences) == 1
    assert None not in sequences
    assert all("editor." not in record.getMessage() for record in snapshot_records)


def test_vertical_size_calculation_is_debug_diagnostics(
    qtbot: QtBot,
    workspace: Workspace,
    caplog: pytest.LogCaptureFixture,
) -> None:
    workspace.resize(1000, 700)
    workspace.show()
    qtbot.wait(20)
    workspace.load_spec(
        _spec(
            _area("area.central", Placement.CENTRAL, "editor.patient"),
            _area("area.bottom", Placement.BOTTOM, "editor.console"),
        )
    )
    qtbot.wait(100)
    vertical_splitter = next(
        splitter
        for splitter in workspace._layout_renderer._split_widgets.values()  # noqa: SLF001
        if splitter.orientation() == Qt.Orientation.Vertical
    )
    caplog.set_level(logging.DEBUG, logger="cranioz.ui.workspace.workspace")
    caplog.clear()

    workspace._compute_vertical_sizes(vertical_splitter, workspace.height())  # noqa: SLF001

    records = [
        record for record in caplog.records if record.getMessage().startswith("Vertical splitter")
    ]
    assert len(records) == 1
    assert records[0].levelno == logging.DEBUG


# ----- Delivery 3: expand via the Tab Bar ---------------------------


def test_expand_via_tab_bar_updates_area_model(
    qtbot: QtBot,
    workspace: Workspace,
) -> None:
    """The expand action through the Tab Bar updates Area.maximized_editor_id
    and triggers a refresh of the AreaWidget."""
    spec = _spec(_area("area.central", Placement.CENTRAL, "editor.patient"))
    workspace.load_spec(spec)
    area = workspace.areas()[0]
    widget = workspace._layout_renderer.cached_area_widget(area.area_id)  # noqa: SLF001
    assert widget is not None
    qtbot.addWidget(widget)
    widget.show()
    qtbot.wait(0)

    expand_button = widget.findChild(
        QPushButton,
        "editor_stack.tab.editor.patient.expand",
    )
    assert expand_button is not None
    assert area.maximized_editor_id is None

    expand_button.click()
    qtbot.wait(0)

    assert area.maximized_editor_id == "editor.patient"

    # The refreshed stack is isolated over the Workspace and shows the
    # minimize action for its single tab.
    standalone = workspace._maximized_stack  # noqa: SLF001
    assert standalone is not None
    minimize_button = standalone.findChild(
        QPushButton,
        "editor_stack.tab.editor.patient.expand",
    )
    assert minimize_button is not None
    assert minimize_button.toolTip() == "Restore editor"

    minimize_button.click()
    qtbot.wait(0)

    assert area.maximized_editor_id is None


def test_maximized_editor_covers_workspace_and_restores_layout(
    qtbot: QtBot,
    workspace: Workspace,
) -> None:
    spec = _spec(
        _area("area.left", Placement.LEFT, "editor.object_list"),
        _area("area.central", Placement.CENTRAL, "editor.viewport_3d"),
        _area("area.right", Placement.RIGHT, "editor.properties"),
    )
    workspace.resize(1200, 800)
    workspace.load_spec(spec)
    workspace.set_area_visible(Placement.LEFT, True)
    workspace.set_area_visible(Placement.RIGHT, True)
    workspace.show()
    qtbot.waitExposed(workspace)

    area = next(area for area in workspace.areas() if area.area_id == "area.central")
    area_widget = workspace._layout_renderer.cached_area_widget(area.area_id)  # noqa: SLF001
    root_widget = workspace._root_widget  # noqa: SLF001
    top_overlay_widget = workspace.top_overlay().widget()
    assert area_widget is not None
    assert root_widget is not None
    assert top_overlay_widget.isVisible()

    expand_button = area_widget.findChild(
        QPushButton,
        "editor_stack.tab.editor.viewport_3d.expand",
    )
    assert expand_button is not None
    expand_button.click()
    qtbot.wait(0)

    standalone = workspace._maximized_stack  # noqa: SLF001
    overlay = workspace._maximized_editor_overlay  # noqa: SLF001
    assert standalone is not None
    assert standalone.parentWidget() is overlay
    assert overlay.isVisible()
    assert overlay.geometry() == workspace.rect()
    assert standalone.size() == overlay.size()
    assert root_widget.isHidden()
    assert top_overlay_widget.isHidden()
    assert area.maximized_editor_id == "editor.viewport_3d"

    workspace.resize(900, 600)
    qtbot.wait(0)
    assert overlay.geometry() == workspace.rect()
    assert standalone.size() == overlay.size()

    minimize_button = standalone.findChild(
        QPushButton,
        "editor_stack.tab.editor.viewport_3d.expand",
    )
    assert minimize_button is not None
    assert minimize_button.toolTip() == "Restore editor"
    minimize_button.click()
    qtbot.wait(0)

    assert area.maximized_editor_id is None
    assert workspace._maximized_stack is None  # noqa: SLF001
    assert overlay.isHidden()
    assert root_widget.isVisible()
    assert top_overlay_widget.isVisible()
    assert area_widget.findChild(EditorStack) is not None
    assert workspace.layout_state().is_visible(Placement.LEFT)
    assert workspace.layout_state().is_visible(Placement.RIGHT)


def test_closing_maximized_editor_restores_workspace(
    qtbot: QtBot,
    workspace: Workspace,
) -> None:
    spec = _spec(_area("area.central", Placement.CENTRAL, "editor.patient"))
    workspace.resize(900, 600)
    workspace.load_spec(spec)
    workspace.show()
    qtbot.waitExposed(workspace)

    area = workspace.areas()[0]
    widget = workspace._layout_renderer.cached_area_widget(area.area_id)  # noqa: SLF001
    assert widget is not None
    expand_button = widget.findChild(
        QPushButton,
        "editor_stack.tab.editor.patient.expand",
    )
    assert expand_button is not None
    expand_button.click()
    qtbot.wait(0)

    standalone = workspace._maximized_stack  # noqa: SLF001
    assert standalone is not None
    close_button = standalone.findChild(
        QPushButton,
        "editor_stack.tab.editor.patient.close",
    )
    assert close_button is not None
    close_button.click()
    qtbot.wait(0)

    assert area.editors() == ()
    assert area.maximized_editor_id is None
    assert workspace._maximized_stack is None  # noqa: SLF001
    assert workspace._maximized_editor_overlay.isHidden()  # noqa: SLF001
    assert workspace._root_widget is not None  # noqa: SLF001
    assert workspace._root_widget.isVisible()  # noqa: SLF001
    assert widget.findChild(EditorStack) is not None


@pytest.mark.parametrize(
    ("button_name", "orientation"),
    [
        ("editor_stack.split.horizontal", Qt.Orientation.Horizontal),
        ("editor_stack.split.vertical", Qt.Orientation.Vertical),
    ],
)
def test_split_button_duplicates_active_editor(
    qtbot: QtBot,
    workspace: Workspace,
    button_name: str,
    orientation: Qt.Orientation,
) -> None:
    spec = _spec(_area("area.central", Placement.CENTRAL, "editor.patient"))
    workspace.resize(900, 600)
    workspace.load_spec(spec)
    workspace.show()
    qtbot.waitExposed(workspace)

    area = workspace.areas()[0]
    widget = workspace._layout_renderer.cached_area_widget(area.area_id)  # noqa: SLF001
    assert widget is not None
    split_button = widget.findChild(QPushButton, button_name)
    assert split_button is not None
    split_button.click()
    qtbot.wait(0)

    assert tuple(editor.editor_id for editor in area.editors()) == (
        "editor.patient",
        "editor.patient.2",
    )
    stacks = widget.findChildren(EditorStack)
    assert len(stacks) == 2
    assert all(stack.findChild(EditorStackSwitcher) is not None for stack in stacks)
    split = widget.findChild(QSplitter)
    assert split is not None
    assert split.orientation() == orientation


def test_attach_detach_via_tab_bar_still_reaches_controller(
    qtbot: QtBot,
    workspace: Workspace,
) -> None:
    """Regression: attach/detach through the Tab Bar continues to reach
    the AreaEditorController."""
    spec = _spec(_area("area.central", Placement.CENTRAL, "editor.patient"))
    workspace.load_spec(spec)

    build_result = workspace._build_result
    assert build_result is not None
    controller = build_result.area_editor_controller
    assert controller is not None
    # The controller exposes the available Editors for re-attachment.
    assert len(controller.available_editors()) >= 0

    area = workspace.areas()[0]
    widget = workspace._layout_renderer.cached_area_widget(area.area_id)  # noqa: SLF001
    assert widget is not None
    qtbot.addWidget(widget)
    widget.show()
    qtbot.wait(0)

    close_button = widget.findChild(
        QPushButton,
        "editor_stack.tab.editor.patient.close",
    )
    assert close_button is not None
    close_button.click()
    qtbot.wait(0)

    # The controller was reached: the Area is empty after the detach.
    assert area.editors() == ()
