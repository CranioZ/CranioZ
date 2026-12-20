"""Visual debugging script: Material Editor (Slice 4B.4.9-B1).

Launches the Material Editor with an in-memory Project Material Library
containing built-in definitions, sample Project definitions, and object
usage information. The editor can be exercised interactively without
touching real Project data.

Usage:

    .venv\\Scripts\\python.exe scripts\\debug\\editors\\material\\visual_debug_material_editor.py

This script is a visual debugging aid only. It does not replace automated
tests or clinical validation.
"""

from __future__ import annotations

import sys
from dataclasses import replace

from PySide6.QtWidgets import QApplication, QLabel, QMainWindow, QVBoxLayout, QWidget

from cranioz.application.commands.executor import CommandExecutor
from cranioz.application.commands.in_memory_bus import InMemoryCommandBus
from cranioz.application.commands.stack import InMemoryCommandStack
from cranioz.application.commands.transaction import InMemoryTransactionManager
from cranioz.application.event_bus import EventBus
from cranioz.application.material.persistence import MaterialPersistedState
from cranioz.application.material.session import ProjectMaterialSession
from cranioz.domain.material.assignment import MaterialAssignment
from cranioz.domain.material.classification import MaterialClassification
from cranioz.domain.material.definition import (
    MaterialDefinition,
    MaterialOrigin,
    MaterialProvenance,
    MechanicalProperties,
    VisualProperties,
)
from cranioz.domain.project.project_id import ProjectId
from cranioz.domain.scene.domain_object_store import DomainObjectStore
from cranioz.editors.builtin.material import MaterialEditor
from cranioz.editors.core.editor.editor_context import EditorContext
from cranioz.infrastructure.i18n.translation_service import IdentityTranslationService


class _DebugMaterialPersistence:
    """Minimal in-memory MaterialPersistence for the visual debug script."""

    def __init__(self) -> None:
        self._project_id: ProjectId | None = None
        self._state = MaterialPersistedState()

    def set_project(self, project_id: ProjectId) -> None:
        self._project_id = project_id

    def load(self) -> MaterialPersistedState:
        if self._project_id is None:
            raise RuntimeError("debug persistence used before set_project()")
        return self._state

    def save_library(self, definitions: tuple[MaterialDefinition, ...]) -> None:
        self._state = replace(self._state, definitions=definitions)

    def save_assignments(
        self,
        assignments: tuple[MaterialAssignment, ...],
        recovery_snapshots: tuple[MaterialDefinition, ...],
    ) -> None:
        self._state = replace(
            self._state,
            assignments=assignments,
            recovery_snapshots=recovery_snapshots,
        )

    def clear(self) -> None:
        self._project_id = None


def _build_session() -> tuple[ProjectMaterialSession, DomainObjectStore]:
    bus = InMemoryCommandBus()
    executor = CommandExecutor(
        command_bus=bus,
        command_stack=InMemoryCommandStack(),
        event_bus=EventBus(),
        transaction_manager=InMemoryTransactionManager(),
    )
    store = DomainObjectStore()
    session = ProjectMaterialSession(
        object_store=store,
        dispatcher=executor,
        persistence=_DebugMaterialPersistence(),
        command_bus=bus,
    )
    session.open(ProjectId("project.material-debug"))

    store.add("object.mandible", object(), display_name="Mandible")
    store.add("object.plate", object(), display_name="Osteosynthesis Plate")
    titanium = MaterialDefinition(
        id="material.debug.titanium",
        name="Project Titanium",
        description="Sample Project-owned material for visual inspection.",
        classification=MaterialClassification(("Metallic", "Titanium", "Grade 4")),
        visual_properties=VisualProperties(
            base_color=(0.56, 0.57, 0.58),
            opacity=1.0,
            roughness=0.35,
            metallic=0.85,
        ),
        mechanical_properties=MechanicalProperties(
            young_modulus=110e9,
            poisson_ratio=0.34,
            density=4506.0,
        ),
        provenance=MaterialProvenance(
            origin=MaterialOrigin.PROJECT,
            manufacturer="Sample Manufacturer",
            material_standard="ASTM F67",
            notes="Visual debugging sample.",
        ),
    )
    peek = MaterialDefinition(
        id="material.debug.peek",
        name="Project PEEK",
        description="Sample polymer material.",
        classification=MaterialClassification(("Polymer", "PEEK")),
        visual_properties=VisualProperties(
            base_color=(0.78, 0.69, 0.52),
            opacity=0.9,
            roughness=0.7,
            metallic=0.0,
        ),
        provenance=MaterialProvenance(origin=MaterialOrigin.PROJECT),
    )
    session.service.create_definition(titanium)
    session.service.create_definition(peek)
    session.service.assign_material("object.plate", titanium.id)
    return session, store


def _build_window() -> QMainWindow:
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)

    session, _store = _build_session()
    editor = MaterialEditor()
    editor.initialize(
        EditorContext(
            editor_id=editor.editor_id,
            material_service=session.service,
            translation_service=IdentityTranslationService(),
        )
    )

    window = QMainWindow()
    window.setWindowTitle("CranioZ — Material Editor Debug (Slice 4B.4.9-B1)")
    window.resize(1180, 760)
    root = QWidget(window)
    layout = QVBoxLayout(root)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(0)
    layout.addWidget(
        QLabel(
            "Visual debugging only. Create, edit, duplicate, filter, and delete "
            "Project materials without touching real Project data."
        )
    )
    layout.addWidget(editor.content_widget(), 1)
    window.setCentralWidget(root)
    setattr(window, "_material_session", session)
    setattr(window, "_material_editor", editor)
    app.aboutToQuit.connect(session.close)
    return window


def main() -> int:
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    window = _build_window()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
