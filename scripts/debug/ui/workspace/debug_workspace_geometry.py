"""Debug script for Workspace geometry and the maximized-Editor layout.
Usage:
    .venv\\Scripts\\python.exe scripts/debug/ui/workspace/debug_workspace_geometry.py
"""

from __future__ import annotations

import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QLabel, QPushButton, QSizePolicy, QSplitter
from tests.conftest import make_icon_provider, make_theme_service

from cranioz.application.project.context import ProjectContext
from cranioz.domain.patient.enums.patient_sex import PatientSex
from cranioz.domain.patient.patient_summary import PatientSummary
from cranioz.domain.patient.value_objects.patient_id import PatientId
from cranioz.domain.project.project_id import ProjectId
from cranioz.domain.project.project_metadata import ProjectMetadata
from cranioz.domain.project.project_status import ProjectStatus
from cranioz.editors.builtin.tomography.editor import TomographyEditor
from cranioz.editors.core.editor.editor_catalog import EditorCatalog
from cranioz.editors.core.editor.editor_registry import EditorRegistry
from cranioz.ui.icons.provider import IconProvider
from cranioz.ui.theme.service import ThemeService
from cranioz.ui.theme.tokens import ThemeMode
from cranioz.ui.tools.registry.tool_registry import ToolRegistry
from cranioz.ui.workspace.areas.editor_stack import EditorStack
from cranioz.ui.workspace.areas.placement import Placement
from cranioz.ui.workspace.specs.area_spec import AreaSpec
from cranioz.ui.workspace.specs.editor_layout_spec import (
    EditorLayoutSpec,
    EditorStackOrientation,
    SplitDirection,
)
from cranioz.ui.workspace.specs.module_ui_spec import ModuleUISpec
from cranioz.ui.workspace.workspace import Workspace


def _policy_name(policy) -> str:
    names = {
        QSizePolicy.Policy.Fixed: "Fixed",
        QSizePolicy.Policy.Minimum: "Minimum",
        QSizePolicy.Policy.Maximum: "Maximum",
        QSizePolicy.Policy.Preferred: "Preferred",
        QSizePolicy.Policy.Expanding: "Expanding",
        QSizePolicy.Policy.MinimumExpanding: "MinExpanding",
        QSizePolicy.Policy.Ignored: "Ignored",
    }
    return names.get(policy, str(policy))


def _describe(widget, indent: int = 0) -> None:
    if widget is None:
        return
    pad = "  " * indent
    name = widget.objectName() or ""
    policy = widget.sizePolicy()
    print(
        f"{pad}{widget.__class__.__name__}"
        f"{f'[{name}]' if name else ''} "
        f"geom={widget.geometry()} "
        f"hint={widget.sizeHint()} "
        f"policy=V:{_policy_name(policy.verticalPolicy())}"
        f"/H:{_policy_name(policy.horizontalPolicy())}"
    )


def _dump_layout(widget, indent: int = 0) -> None:
    if widget is None:
        return
    layout = widget.layout()
    if layout is None:
        return
    pad = "  " * indent

    # Correção do erro: QStackedLayout não tem método stretch
    def get_stretch(idx):
        return getattr(layout, "stretch", lambda _: 0)(idx)

    print(f"{pad}layout={layout.__class__.__name__} count={layout.count()}")

    for i in range(layout.count()):
        item = layout.itemAt(i)
        if item is None:
            continue

        w = item.widget()
        if w is not None:
            print(f"{pad}  [{i}] stretch={get_stretch(i)} ->")
            _describe(w, indent + 2)
            _dump_layout(w, indent + 4)


def _dump_state(label: str, ws: Workspace) -> None:
    print(f"\n{'=' * 78}")
    print(f"  {label}")
    print(f"{'=' * 78}")

    if not ws.is_loaded():
        print("Workspace is not loaded.")
        return

    area = next(
        (candidate for candidate in ws.areas() if candidate.maximized_editor_id is not None),
        next(
            (candidate for candidate in ws.areas() if candidate.placement is Placement.CENTRAL),
            ws.areas()[0],
        ),
    )
    print(f"Area: {area.area_id} | maximized_editor_id={area.maximized_editor_id!r}")

    print("\n--- Workspace layout splitters ---")
    for splitter in ws._layout_renderer._split_widgets.values():
        print(
            f"  {splitter.objectName()} orientation={splitter.orientation().name} "
            f"geometry={splitter.geometry()} sizes={splitter.sizes()}"
        )
        for index in range(splitter.count()):
            child = splitter.widget(index)
            if child is not None:
                print(
                    f"    child[{index}]={child.objectName()!r} "
                    f"geometry={child.geometry()} hint={child.sizeHint()}"
                )

    area_widget = ws._layout_renderer.cached_area_widget(area.area_id)
    if area_widget is None:
        print("AreaWidget not found.")
        return

    print(f"\n--- AreaWidget tree (ws={ws.size()}) ---")
    _describe(area_widget, 0)
    _dump_layout(area_widget, 1)

    # O stack maximizado é reparentado para a superfície isolada.
    stack = ws._maximized_stack
    if stack is None:
        stack = area_widget.findChild(EditorStack)
    if stack is None:
        print("\nEditorStack not found.")
        return

    print("\n--- EditorStack ativo ---")
    print(f"  parent = {stack.parentWidget().__class__.__name__}")
    print(f"  EditorStack.size = {stack.size()}")
    print(f"  _stack.size      = {stack._stack.size()}")

    content = stack._stack.currentWidget()
    if content is None:
        return

    print("\n--- Content widget (Editor Grid) ---")
    _describe(content, 0)
    _dump_layout(content, 1)

    # Achar os QSplitters internos do ViewLayoutRenderer
    splitters = content.findChildren(QSplitter)
    if splitters:
        print(f"\n--- Internal QSplitters in content ({len(splitters)}) ---")
        for i, sp in enumerate(splitters):
            print(
                f"  [{i}] {sp.objectName() or sp.__class__.__name__} "
                f"size={sp.size()} sizes={sp.sizes()} count={sp.count()}"
            )


def main() -> int:  # noqa: PLR0915
    app = QApplication(sys.argv)

    pid = ProjectId("p-debug")
    project_context = ProjectContext(
        project_id=pid,
        metadata=ProjectMetadata(
            project_id=pid,
            project_name="Debug",
            patient_id="pat-debug",
            patient_display_name="Debug",
            clinical_procedure="orthognathic",
            status=ProjectStatus.ACTIVE,
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
            last_opened_at=None,
            schema_version=1,
        ),
        patient_summary=PatientSummary(
            patient_id=PatientId("pat-debug"),
            display_name="Debug",
            birth_date=None,
            sex=PatientSex.MALE,
        ),
    )

    theme_service: ThemeService = make_theme_service(ThemeMode.DARK)
    icon_provider: IconProvider = make_icon_provider(theme_service)

    # Registrar os editores
    editor_registry = EditorRegistry()
    editor_registry.register("editor.tomography", TomographyEditor)
    editor_registry.register("editor.tomography2", TomographyEditor)
    editor_registry.register("editor.tomography3", TomographyEditor)
    editor_registry.register("editor.tomography4", TomographyEditor)
    editor_registry.register("editor.tomography5", TomographyEditor)

    tool_registry = ToolRegistry()

    ws = Workspace(
        editor_registry=editor_registry,
        editor_catalog=EditorCatalog.empty(editor_registry),
        tool_registry=tool_registry,
        theme_service=theme_service,
        icon_provider=icon_provider,
        project_context=project_context,
    )

    # A Área Central usa um STACK; a Área Lateral comprova que a expansão
    # ocupa todo o Workspace.
    spec = ModuleUISpec(
        areas=(
            AreaSpec(
                area_id="area.left",
                title="Lateral",
                placement=Placement.LEFT,
                editor_layout=EditorLayoutSpec.leaf("editor.tomography3"),
            ),
            AreaSpec(
                area_id="area.central",
                title="Tomografia",
                placement=Placement.CENTRAL,
                editor_layout=EditorLayoutSpec.stack(
                    children=(
                        EditorLayoutSpec.leaf("editor.tomography"),
                        EditorLayoutSpec.leaf("editor.tomography2"),
                    ),
                    direction=SplitDirection.HORIZONTAL,
                    orientation=EditorStackOrientation.BOTTOM,
                ),
            ),
            AreaSpec(
                area_id="area.right",
                title="Direita",
                placement=Placement.RIGHT,
                editor_layout=EditorLayoutSpec.leaf("editor.tomography4"),
            ),
            AreaSpec(
                area_id="area.bottom",
                title="Inferior",
                placement=Placement.BOTTOM,
                editor_layout=EditorLayoutSpec.leaf("editor.tomography5"),
            ),
        )
    )

    ws.resize(1000, 700)
    ws.show()
    ws.load_spec(spec)
    ws.set_area_visible(Placement.LEFT, True)
    ws.set_area_visible(Placement.RIGHT, True)
    ws.set_area_visible(Placement.BOTTOM, True)
    top_label = QLabel("CRANIOZ TOP BAR")
    top_label.setStyleSheet("color: white; background-color: #454545; padding: 4px;")
    ws.top_overlay().set_left_content(top_label)

    output_dir = Path(tempfile.gettempdir())

    def step_initial() -> None:
        _dump_state("ESTADO INICIAL (dois editores lado a lado)", ws)
        ws.grab().save(str(output_dir / "cranioz_expand_before.png"))
        QTimer.singleShot(200, step_split_horizontal)

    def step_split_horizontal() -> None:
        area = next(area for area in ws.areas() if area.placement is Placement.CENTRAL)
        area_widget = ws._layout_renderer.cached_area_widget(area.area_id)
        if area_widget is None:
            app.quit()
            return
        split_btn = area_widget.findChild(QPushButton, "editor_stack.split.horizontal")
        if split_btn is None:
            print("Horizontal split button not found.")
            app.quit()
            return
        print("\n>>> Simulating click on Split Horizontal ...")
        split_btn.click()
        QTimer.singleShot(300, step_after_split)

    def step_after_split() -> None:
        _dump_state("APÓS SPLIT HORIZONTAL (editor duplicado)", ws)
        ws.grab().save(str(output_dir / "cranioz_split_horizontal.png"))
        QTimer.singleShot(200, step_expand)

    def step_expand() -> None:
        area = next(area for area in ws.areas() if area.placement is Placement.CENTRAL)
        area_widget = ws._layout_renderer.cached_area_widget(area.area_id)
        if area_widget is None:
            app.quit()
            return

        # Clica no botão expand do editor.tomography
        expand_btn = next(
            (
                button
                for button in area_widget.findChildren(QPushButton)
                if button.objectName().endswith(".expand")
            ),
            None,
        )
        if expand_btn is None:
            print("Expand button not found.")
            app.quit()
            return
        print("\n>>> Simulating click on Expand (editor.tomography) ...")
        expand_btn.click()
        QTimer.singleShot(300, step_after_expand)

    def step_after_expand() -> None:
        _dump_state("APÓS EXPANDIR (deveria ter 1 editor ocupando tudo)", ws)
        ws.grab().save(str(output_dir / "cranioz_expand_after.png"))
        stack = ws._maximized_stack
        if stack is None:
            app.quit()
            return
        minimize_btn = next(
            (
                button
                for button in stack.findChildren(QPushButton)
                if button.objectName().endswith(".expand")
            ),
            None,
        )
        if minimize_btn is None:
            print("Minimize button not found.")
            app.quit()
            return
        print("\n>>> Simulating click on Minimize ...")
        minimize_btn.click()
        QTimer.singleShot(300, step_after_minimize)

    def step_after_minimize() -> None:
        _dump_state("APÓS MINIMIZAR (layout normal restaurado)", ws)
        ws.grab().save(str(output_dir / "cranioz_expand_restored.png"))
        print(f"\nScreenshots: {output_dir}")
        QTimer.singleShot(200, app.quit)

    QTimer.singleShot(400, step_initial)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
