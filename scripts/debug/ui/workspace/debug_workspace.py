"""Debug script: launch the Workspace with the real TomographyEditor.

This script is a development tool. It is NOT part of production.

Run with:

    .venv\\Scripts\\python.exe scripts\\debug\\ui\\workspace\\debug_workspace.py

The script exercises:
- The real TomographyEditor in a STACK with PlaceholderEditor.
- The Tab Bar expand/minimize action (Delivery 3).
- The Tab Bar add action (currently restores the removed Editor).
- The Tab Bar close action (detaches the active Editor).

Close the window to exit.
"""

from __future__ import annotations

import sys
from datetime import UTC, datetime

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QSurfaceFormat
from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QPushButton,
    QSplitter,
    QWidget,
)

QApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
_fmt = QSurfaceFormat()
_fmt.setDepthBufferSize(24)
_fmt.setStencilBufferSize(8)
_fmt.setVersion(3, 2)
_fmt.setProfile(QSurfaceFormat.OpenGLContextProfile.CoreProfile)
QSurfaceFormat.setDefaultFormat(_fmt)

import numpy as np

from cranioz.application.configuration import (
    ConfigurationContext,
    ConfigurationManager,
)
from cranioz.application.event_bus import EventBus
from cranioz.application.project.context import ProjectContext
from cranioz.application.scene.scene_query import InMemorySceneQuery
from cranioz.domain.imaging.image_metadata import ImageMetadata
from cranioz.domain.imaging.volume import IntensityScale, Volume
from cranioz.domain.imaging.volume_geometry import VolumeGeometry
from cranioz.domain.imaging.volume_provenance import VolumeProvenance
from cranioz.domain.patient.enums.patient_sex import PatientSex
from cranioz.domain.patient.patient_summary import PatientSummary
from cranioz.domain.patient.value_objects.patient_id import PatientId
from cranioz.domain.project.project_id import ProjectId
from cranioz.domain.project.project_metadata import ProjectMetadata
from cranioz.domain.project.project_status import ProjectStatus
from cranioz.domain.scene.domain_object_store import DomainObjectStore
from cranioz.editors.builtin.tomography.editor import TomographyEditor
from cranioz.editors.core.editor.editor_catalog import EditorCatalog
from cranioz.editors.core.editor.editor_registry import EditorRegistry
from cranioz.editors.core.editor.placeholder_editor import (
    PLACEHOLDER_EDITOR_ID,
    PlaceholderEditor,
)
from cranioz.infrastructure.configuration import InMemoryConfigurationStoreProvider
from cranioz.settings.preferences import builtin_setting_definitions
from cranioz.ui.icons.provider import IconProvider
from cranioz.ui.icons.svg import SvgIconProvider
from cranioz.ui.icons.unicode import UnicodeIconProvider
from cranioz.ui.theme.service import ThemeService
from cranioz.ui.theme.tokens import ThemeMode
from cranioz.ui.tools.builtin.log_tool import LogTool
from cranioz.ui.tools.builtin.toggle_tool import ToggleTool
from cranioz.ui.tools.registry.tool_registry import ToolRegistry
from cranioz.ui.workspace.areas.area_layout_renderer import AreaLayoutRenderer
from cranioz.ui.workspace.areas.area_widget import AreaWidget
from cranioz.ui.workspace.areas.editor_layout_spec import (
    EditorLayoutSpec,
    EditorStackOrientation,
    SplitDirection,
)
from cranioz.ui.workspace.areas.editor_stack import EditorStack, EditorStackSwitcher
from cranioz.ui.workspace.areas.placement import Placement
from cranioz.ui.workspace.specs.area_spec import AreaSpec
from cranioz.ui.workspace.specs.module_ui_spec import ModuleUISpec
from cranioz.ui.workspace.workspace import Workspace

# ----- Project context ----------------------------------------------


def build_project_context() -> ProjectContext:
    pid = ProjectId("p-debug")
    now = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)
    return ProjectContext(
        project_id=pid,
        metadata=ProjectMetadata(
            project_id=pid,
            project_name="Debug Case",
            patient_id="pat-debug",
            patient_display_name="Debug Patient",
            clinical_procedure="orthognathic",
            status=ProjectStatus.ACTIVE,
            created_at=now,
            updated_at=now,
            last_opened_at=None,
            schema_version=1,
        ),
        patient_summary=PatientSummary(
            patient_id=PatientId("pat-debug"),
            display_name="Debug Patient",
            birth_date=None,
            sex=PatientSex.MALE,
        ),
    )


def build_synthetic_volume() -> Volume:
    nz, ny, nx = 64, 64, 64
    grid = np.indices((nz, ny, nx))
    cz, cy, cx = nz / 2, ny / 2, nx / 2
    distance_sq = (grid[0] - cz) ** 2 + (grid[1] - cy) ** 2 + (grid[2] - cx) ** 2
    data = np.full((nz, ny, nx), -1000, dtype=np.int16)
    data[distance_sq < 30**2] = 500
    data[distance_sq < 25**2] = 1500
    data[distance_sq < 10**2] = -1000
    geometry = VolumeGeometry.identity(
        dimensions=(nx, ny, nz),
        spacing=(1.0, 1.0, 1.0),
        origin=(0.0, 0.0, 0.0),
    )
    return Volume(
        data=data,
        geometry=geometry,
        metadata=ImageMetadata(),
        intensity_scale=IntensityScale.HU,
        provenance=VolumeProvenance(
            import_timestamp=datetime(2026, 1, 1, 12, 0, tzinfo=UTC),
        ),
        volume_id="volume-debug",
    )


def build_editor_registry() -> EditorRegistry:
    registry = EditorRegistry()
    registry.register("editor.tomography", TomographyEditor)
    registry.register(PLACEHOLDER_EDITOR_ID, PlaceholderEditor)
    return registry


def build_tool_registry() -> ToolRegistry:
    registry = ToolRegistry()
    registry.register("tool.log", LogTool)
    registry.register("tool.toggle", ToggleTool)
    return registry


def build_spec() -> ModuleUISpec:
    return ModuleUISpec(
        areas=(
            AreaSpec(
                area_id="area.central",
                title="Tomography Stack",
                placement=Placement.CENTRAL,
                editor_layout=EditorLayoutSpec.stack(
                    children=(
                        EditorLayoutSpec.leaf("editor.tomography"),
                        EditorLayoutSpec.leaf(PLACEHOLDER_EDITOR_ID),
                    ),
                    direction=SplitDirection.HORIZONTAL,
                    orientation=EditorStackOrientation.BOTTOM,
                ),
            ),
        ),
    )


# ----- Diagnostics --------------------------------------------------


def _find_area_widget(workspace: Workspace, area_id: str) -> AreaWidget | None:
    for area in workspace.areas():
        if area.area_id == area_id:
            return workspace._layout_renderer.cached_area_widget(area_id)  # noqa: SLF001
    return None


def _find_stack(widget: AreaWidget) -> EditorStack | None:
    return widget.findChild(EditorStack)


def _dump_expand_state(workspace: Workspace, label: str) -> None:
    print(f"\n=== {label} ===")
    for area in workspace.areas():
        w = _find_area_widget(workspace, area.area_id)
        if w is None:
            print(f"  [{area.area_id}] no AreaWidget")
            continue
        print(f"  [{area.area_id}]")
        print(f"    editor_layout_spec = {area.editor_layout_spec}")
        print(f"    active_editor_id   = {area.active_editor_id!r}")
        print(f"    maximized_editor_id= {area.maximized_editor_id!r}")
        print(f"    editors            = {[e.editor_id for e in area.editors()]}")

        stack = _find_stack(w)
        if stack is None:
            print("    stack = None")
            continue
        switcher = stack.findChild(EditorStackSwitcher)
        if switcher is None:
            print("    switcher = None")
            continue
        print(f"    stack tabs         = {list(switcher._buttons.keys())}")
        print(f"    switcher expanded  = {switcher._expanded_ids}")
        for eid, btn in switcher._buttons.items():
            print(f"      tab[{eid}] checked={btn.isChecked()}")
        for eid, expand_btn in switcher._expand_buttons.items():
            print(
                f"      expand[{eid}] visible={expand_btn.isVisible()} "
                f"tooltip={expand_btn.toolTip()!r}"
            )


def _probe_expand_flow(workspace: Workspace) -> None:
    """Click the active tab's expand button programmatically and dump state."""
    for area in workspace.areas():
        w = _find_area_widget(workspace, area.area_id)
        if w is None:
            continue
        stack = _find_stack(w)
        if stack is None:
            continue
        switcher = stack.findChild(EditorStackSwitcher)
        if switcher is None:
            continue

        active_id = stack._active_editor_id
        print(f"\n>>> Probing expand for {area.area_id}, active_id={active_id!r}")
        if active_id is None:
            print("    no active editor")
            continue

        expand_btn = switcher._expand_buttons.get(active_id)
        if expand_btn is None:
            print("    no expand button for active editor")
            continue

        print(f"    clicking expand button: {expand_btn.objectName()}")
        expand_btn.click()

        QTimer.singleShot(
            50,
            lambda w=workspace: _dump_expand_state(w, "After expand click"),
        )


def _dump_visual_state(workspace: Workspace) -> None:
    print("\n=== Visual state dump ===")
    for area in workspace.areas():
        widget = _find_area_widget(workspace, area.area_id)
        if widget is None:
            continue
        print(f"  [{area.area_id}] geometry={widget.geometry()}")
        for sp in widget.findChildren(QSplitter):
            print(f"    splitter orientation={sp.orientation().name} sizes={sp.sizes()}")
            for j in range(sp.count()):
                c = sp.widget(j)
                if c is not None:
                    print(f"      child[{j}] objectName={c.objectName()!r} geometry={c.geometry()}")

        stack = _find_stack(widget)
        if stack is not None:
            switcher = stack.findChild(EditorStackSwitcher)
            if switcher is not None:
                print(f"    switcher geometry={switcher.geometry()}")
                print(f"    switcher tabs={list(switcher._buttons.keys())}")

        for editor in area.editors():
            volume_flag = getattr(editor, "_volume_applied", None)
            if volume_flag is not None:
                print(f"    editor[{editor.editor_id}] _volume_applied={volume_flag}")

    print("=== End visual state dump ===\n")


def _force_splitter_sizes(workspace: Workspace) -> None:
    for area in workspace.areas():
        widget = _find_area_widget(workspace, area.area_id)
        if widget is None:
            continue
        for sp in widget.findChildren(QSplitter):
            n = sp.count()
            if n >= 2:
                base = 1000 // n
                sp.setSizes([base] * n)


def _force_reposition_overlays(workspace: Workspace) -> None:
    workspace._reposition_overlays()  # noqa: SLF001


# ----- Main ---------------------------------------------------------


def main() -> int:
    app = QApplication.instance() or QApplication([])
    app.setStyle("Fusion")

    configuration = ConfigurationManager(
        store_provider=InMemoryConfigurationStoreProvider(),
        event_publisher=EventBus(),
    )
    for definition in builtin_setting_definitions():
        configuration.register_definition(definition)
    theme_service = ThemeService(
        configuration_manager=configuration,
        configuration_context=ConfigurationContext(application_id="cranioz"),
        default_mode=ThemeMode.DARK,
    )
    theme_service.compiler().apply(theme_service.compiled())

    icon_provider: IconProvider = UnicodeIconProvider(theme_service)

    domain_object_store = DomainObjectStore()
    scene_query = InMemorySceneQuery()
    volume = build_synthetic_volume()
    domain_object_store.add(volume.volume_id, volume)
    scene_query._add(volume.volume_id, volume)  # noqa: SLF001

    editor_registry = build_editor_registry()
    workspace = Workspace(
        editor_registry=editor_registry,
        editor_catalog=EditorCatalog.empty(editor_registry),
        tool_registry=build_tool_registry(),
        theme_service=theme_service,
        icon_provider=icon_provider,
        project_context=build_project_context(),
        domain_object_store=domain_object_store,
        scene_query=scene_query,
        debug_colors=False,
    )
    workspace.load_spec(build_spec())

    window = QMainWindow()
    window.setWindowTitle("CranioZ — Delivery 3 Expand Probe")
    window.setCentralWidget(workspace)
    window.resize(1280, 800)
    window.show()

    for delay_ms in (0, 100, 300):
        QTimer.singleShot(delay_ms, lambda: _force_splitter_sizes(workspace))
        QTimer.singleShot(delay_ms, lambda: _force_reposition_overlays(workspace))

    QTimer.singleShot(500, lambda: _dump_expand_state(workspace, "Initial state"))
    QTimer.singleShot(800, lambda: _probe_expand_flow(workspace))
    QTimer.singleShot(1200, lambda: _dump_visual_state(workspace))

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
