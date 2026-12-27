"""Visual debugging script: Object Properties Editor and Widget.

Launches a standalone window that exercises the Object Properties editor
(widget + editor) with mock application services:

- DomainObjectStore with sample Mesh and Volume objects.
- A mock SelectionServicePort so selection changes can be driven from UI.
- A mock CommandDispatcher that records dispatched commands.
- A mock MaterialApplicationService with built-in and project definitions.

The script prints detailed diagnostics to the terminal for every
lifecycle event, property resolution, control rendering, and property
change request, so the root cause of "widgets not working" can be
identified precisely.

Usage:

    uv run python scripts/debug/editors/object_properties/visual_debug_object_properties.py

This script is a visual debugging aid only. It does not replace automated
tests or clinical validation (AGENTS.md section 8).
"""

from __future__ import annotations

import logging
import sys
from datetime import UTC, datetime
from typing import Any

import numpy as np
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from cranioz.domain.geometry.coordinate_frame import CoordinateFrame
from cranioz.domain.geometry.mesh import Mesh
from cranioz.domain.imaging.image_metadata import ImageMetadata, ImageModality
from cranioz.domain.imaging.volume import IntensityScale, Volume
from cranioz.domain.imaging.volume_geometry import VolumeGeometry
from cranioz.domain.imaging.volume_provenance import VolumeProvenance
from cranioz.domain.material.assignment import MaterialAssignment
from cranioz.domain.material.classification import MaterialClassification
from cranioz.domain.material.definition import (
    MaterialDefinition,
    MaterialOrigin,
    MaterialProvenance,
    VisualProperties,
)
from cranioz.domain.scene.domain_object_store import DomainObjectStore
from cranioz.domain.scene.object_classification import ObjectClassification
from cranioz.editors.builtin.object_properties.editor import ObjectPropertiesEditor
from cranioz.editors.builtin.object_properties.model import (
    PropertyGroup,
)
from cranioz.editors.builtin.object_properties.widget import ObjectPropertiesWidget
from cranioz.infrastructure.i18n.translation_service import IdentityTranslationService

_logger = logging.getLogger("cranioz.debug.object_properties")
logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)

# ---------------------------------------------------------------------------
# Mock services
# ---------------------------------------------------------------------------


class _MockSelectionService:
    """Minimal SelectionServicePort implementation for debugging."""

    def __init__(self) -> None:
        self._selected: str | None = None
        self.selection_changed = _Signal()
        self.change_log: list[str] = []

    @property
    def selected_object_id(self) -> str | None:
        return self._selected

    def set_selected_object_id(self, object_id: str | None) -> None:
        self._selected = object_id
        self.change_log.append(f"set_selected_object_id({object_id!r})")
        self.selection_changed.emit(object_id)

    def clear_selection(self) -> None:
        self.set_selected_object_id(None)


class _MockCommandDispatcher:
    """Minimal CommandDispatcher that records every dispatched command."""

    def __init__(self) -> None:
        self.dispatched: list[tuple[type, Any]] = []
        self.fail_on: type | None = None

    def dispatch(self, command: Any) -> Any:
        self.dispatched.append((type(command), command))
        _logger.info(
            "MOCK dispatch: %s -> %r",
            type(command).__name__,
            command,
        )
        if self.fail_on is not None and isinstance(command, self.fail_on):
            raise RuntimeError(f"MOCK injected failure for {type(command).__name__}")
        return None


class _MockMaterialService:
    """Minimal MaterialApplicationService implementation for debugging."""

    def __init__(self) -> None:
        self.definitions: dict[str, MaterialDefinition] = {}
        self.assignments: dict[str, MaterialAssignment | None] = {}
        self.get_definition_fail: bool = False

        # Built-in definitions.
        for mat_id, name, color, classification in (
            (
                "builtin.titanium",
                "Titanium",
                (0.56, 0.57, 0.58),
                MaterialClassification.metallic_titanium_grade_5(),
            ),
            (
                "builtin.peek",
                "PEEK Polymer",
                (0.78, 0.69, 0.52),
                MaterialClassification.polymer_peek(),
            ),
            (
                "builtin.ceramic",
                "Ceramic",
                (0.93, 0.92, 0.88),
                MaterialClassification.ceramic_zirconia(),
            ),
        ):
            self.definitions[mat_id] = MaterialDefinition(
                id=mat_id,
                name=name,
                description=f"Built-in {name} material for debugging.",
                classification=classification,
                visual_properties=VisualProperties(base_color=color),
                provenance=MaterialProvenance(origin=MaterialOrigin.BUILT_IN),
            )

    def get_definition(
        self, material_id: str, version: int | None = None
    ) -> MaterialDefinition | None:
        if self.get_definition_fail:
            return None
        return self.definitions.get(material_id)

    def list_definitions(self) -> tuple[MaterialDefinition, ...]:
        return tuple(d for d in self.definitions.values() if not d.id.startswith("builtin."))

    def list_built_in_definitions(self) -> tuple[MaterialDefinition, ...]:
        return tuple(d for d in self.definitions.values() if d.id.startswith("builtin."))

    def get_assignment(self, object_id: str) -> MaterialAssignment | None:
        return self.assignments.get(object_id)

    def assign_material(self, object_id: str, material_id: str) -> None:
        _logger.info("MOCK assign_material: %s -> %s", object_id, material_id)
        self.assignments[object_id] = MaterialAssignment(
            object_id=object_id,
            material_id=material_id,
            material_version=1,
        )

    def remove_assignment(self, object_id: str) -> None:
        _logger.info("MOCK remove_assignment: %s", object_id)
        self.assignments[object_id] = None


class _Signal:
    """Minimal signal stand-in for the mock selection service."""

    def __init__(self) -> None:
        self._handlers: list[Any] = []

    def connect(self, handler: Any) -> None:
        self._handlers.append(handler)

    def disconnect(self, handler: Any) -> None:
        with contextlib_suppress(ValueError):
            self._handlers.remove(handler)

    def emit(self, *args: Any) -> None:
        for handler in self._handlers:
            try:
                handler(*args)
            except Exception as exc:
                _logger.exception("Mock signal handler raised: %r", exc)


import contextlib as contextlib_suppress  # noqa: E402

# ---------------------------------------------------------------------------
# Domain object factories
# ---------------------------------------------------------------------------


def _make_mesh(object_id: str) -> Mesh:
    vertices = np.array(
        [
            [0.0, 0.0, 0.0],
            [10.0, 0.0, 0.0],
            [0.0, 10.0, 0.0],
            [0.0, 0.0, 10.0],
        ],
        dtype=np.float64,
    )
    faces = np.array(
        [
            [0, 1, 2],
            [0, 1, 3],
            [0, 2, 3],
            [1, 2, 3],
        ],
        dtype=np.uint32,
    )
    frame = CoordinateFrame.identity("RAS")
    return Mesh(vertices=vertices, faces=faces, coordinate_frame=frame)


def _make_volume(object_id: str) -> Volume:
    data = np.ones((8, 16, 32), dtype=np.float32) * 100.0
    geometry = VolumeGeometry(
        dimensions=(32, 16, 8),
        origin=(0.0, 0.0, 0.0),
        spacing=(1.0, 1.0, 1.0),
        direction=(
            (1.0, 0.0, 0.0),
            (0.0, 1.0, 0.0),
            (0.0, 0.0, 1.0),
        ),
    )
    metadata = ImageMetadata(
        patient_id="DEBUG001",
        study_instance_uid="1.2.3.4.5.6",
        series_instance_uid="1.2.3.4.5.7",
        modality=ImageModality.CT,
        series_description="Debug Volume",
    )
    provenance = VolumeProvenance(
        import_timestamp=datetime(2026, 1, 1, 0, 0, 0, tzinfo=UTC),
        source_format="MHA",
        source_reference="debug.mha",
    )
    return Volume(
        data=data,
        geometry=geometry,
        metadata=metadata,
        intensity_scale=IntensityScale.HU,
        provenance=provenance,
        volume_id=object_id,
    )


def _build_store() -> DomainObjectStore:
    store = DomainObjectStore()
    classification = ObjectClassification(category="anatomy", subcategory="skull")

    mesh = _make_mesh("obj_mesh_01")
    store.add(
        object_id="obj_mesh_01",
        obj=mesh,
        display_name="Mandible (mesh)",
        classification=classification,
        visible=True,
        color="#ff6600",
        manipulation_locked=False,
        opacity=0.85,
        tags=("bone", "mandible"),
        material_id="builtin.titanium",
        material_version=1,
    )

    volume = _make_volume("obj_vol_01")
    store.add(
        object_id="obj_vol_01",
        obj=volume,
        display_name="CBCT Scan",
        classification=ObjectClassification(category="imaging", subcategory="cbct"),
        visible=True,
        color=None,
        manipulation_locked=True,
        opacity=0.6,
        tags=("ct", "head"),
        material_id=None,
        material_version=None,
    )

    # Third object without material to exercise empty-material paths.
    store.add(
        object_id="obj_mesh_02",
        obj=_make_mesh("obj_mesh_02"),
        display_name="Maxilla (mesh)",
        classification=classification,
        visible=False,
        color="#00aa00",
        manipulation_locked=False,
        opacity=1.0,
        tags=("bone", "maxilla"),
    )

    return store


# ---------------------------------------------------------------------------
# Diagnostic helpers
# ---------------------------------------------------------------------------


def _print_group_info(prefix: str, groups: tuple[PropertyGroup, ...]) -> None:
    _logger.info("%s groups=%d", prefix, len(groups))
    for group in groups:
        _logger.info(
            "%s  group id=%r label=%r available=%s reason=%r",
            prefix,
            group.id,
            group.label,
            group.available,
            group.reason,
        )
        for definition in group.definitions:
            value = group.value_for(definition.id)
            _logger.info(
                "%s    def id=%r label=%r type=%r editable=%s default=%r",
                prefix,
                definition.id,
                definition.label,
                definition.data_type,
                definition.editable,
                definition.default,
            )
            if value is not None:
                _logger.info(
                    "%s      value=%r scope=%r availability=%r reason=%r options=%r labels=%r",
                    prefix,
                    value.value,
                    value.scope,
                    value.availability,
                    value.reason,
                    value.options,
                    value.option_labels,
                )


def _print_widget_tree(prefix: str, widget: QWidget, depth: int = 0) -> None:
    indent = "  " * depth
    _logger.info(
        "%s%s objectName=%r class=%r enabled=%s visible=%s",
        prefix,
        indent,
        widget.objectName(),
        widget.__class__.__name__,
        widget.isEnabled(),
        widget.isVisible(),
    )
    for child in widget.findChildren(QWidget, options=Qt.FindDirectChildrenOnly):
        _print_widget_tree(prefix, child, depth + 1)


# ---------------------------------------------------------------------------
# Debug window
# ---------------------------------------------------------------------------


class _DebugWindow(QMainWindow):
    """Window containing the Object Properties widget and debug controls."""

    def __init__(  # noqa: PLR0915
        self,
        store: DomainObjectStore,
        selection: _MockSelectionService,
        dispatcher: _MockCommandDispatcher,
        material_service: _MockMaterialService,
    ) -> None:
        super().__init__()
        self.setWindowTitle("CranioZ — Object Properties Debug")
        self.resize(1200, 800)

        self._store = store
        self._selection = selection
        self._dispatcher = dispatcher
        self._material_service = material_service

        root = QWidget(self)
        root_layout = QVBoxLayout(root)
        root_layout.setContentsMargins(12, 12, 12, 12)
        root_layout.setSpacing(10)

        # ----- Selection controls ---------------------------------------
        selection_group = QGroupBox("Selection")
        selection_layout = QGridLayout(selection_group)
        selection_layout.setHorizontalSpacing(8)
        selection_layout.setVerticalSpacing(6)

        self._sel_mesh_01 = QPushButton("Select obj_mesh_01 (Mandible mesh)")
        self._sel_mesh_02 = QPushButton("Select obj_mesh_02 (Maxilla mesh)")
        self._sel_vol_01 = QPushButton("Select obj_vol_01 (CBCT volume)")
        self._sel_none = QPushButton("Select none")
        self._refresh_btn = QPushButton("Refresh scene (force resolve_properties)")

        selection_layout.addWidget(self._sel_mesh_01, 0, 0)
        selection_layout.addWidget(self._sel_mesh_02, 0, 1)
        selection_layout.addWidget(self._sel_vol_01, 1, 0)
        selection_layout.addWidget(self._sel_none, 1, 1)
        selection_layout.addWidget(self._refresh_btn, 2, 0, 1, 2)

        self._sel_mesh_01.clicked.connect(lambda: self._select("obj_mesh_01"))
        self._sel_mesh_02.clicked.connect(lambda: self._select("obj_mesh_02"))
        self._sel_vol_01.clicked.connect(lambda: self._select("obj_vol_01"))
        self._sel_none.clicked.connect(lambda: self._select(None))
        self._refresh_btn.clicked.connect(self._refresh_scene)

        # ----- Status labels --------------------------------------------
        status_group = QGroupBox("Status")
        status_layout = QGridLayout(status_group)
        status_layout.setHorizontalSpacing(8)
        status_layout.setVerticalSpacing(4)

        self._status_selected = QLabel("—")
        self._status_groups = QLabel("0 groups")
        self._status_dispatched = QLabel("0 commands dispatched")
        self._status_error = QLabel("—")
        self._status_error.setWordWrap(True)

        status_layout.addWidget(QLabel("Selected object:"), 0, 0)
        status_layout.addWidget(self._status_selected, 0, 1)
        status_layout.addWidget(QLabel("Property groups:"), 1, 0)
        status_layout.addWidget(self._status_groups, 1, 1)
        status_layout.addWidget(QLabel("Commands dispatched:"), 2, 0)
        status_layout.addWidget(self._status_dispatched, 2, 1)
        status_layout.addWidget(QLabel("Last error:"), 3, 0)
        status_layout.addWidget(self._status_error, 3, 1)

        # ----- Action buttons -------------------------------------------
        actions_group = QGroupBox("Actions")
        actions_layout = QGridLayout(actions_group)
        actions_layout.setHorizontalSpacing(8)
        actions_layout.setVerticalSpacing(6)

        self._btn_toggle_visibility = QPushButton("Toggle visibility")
        self._btn_toggle_lock = QPushButton("Toggle transform lock")
        self._btn_set_opacity = QPushButton("Set opacity 0.5")
        self._btn_set_name = QPushButton("Rename to 'Debug Renamed'")
        self._btn_set_color = QPushButton("Set color #ff0000")
        self._btn_set_tags = QPushButton("Set tags 'debug,test'")
        self._btn_assign_material = QPushButton("Assign builtin.peek")
        self._btn_remove_material = QPushButton("Remove material")

        actions_layout.addWidget(self._btn_toggle_visibility, 0, 0)
        actions_layout.addWidget(self._btn_toggle_lock, 0, 1)
        actions_layout.addWidget(self._btn_set_opacity, 1, 0)
        actions_layout.addWidget(self._btn_set_name, 1, 1)
        actions_layout.addWidget(self._btn_set_color, 2, 0)
        actions_layout.addWidget(self._btn_set_tags, 2, 1)
        actions_layout.addWidget(self._btn_assign_material, 3, 0)
        actions_layout.addWidget(self._btn_remove_material, 3, 1)

        self._btn_toggle_visibility.clicked.connect(self._act_toggle_visibility)
        self._btn_toggle_lock.clicked.connect(self._act_toggle_lock)
        self._btn_set_opacity.clicked.connect(self._act_set_opacity)
        self._btn_set_name.clicked.connect(self._act_set_name)
        self._btn_set_color.clicked.connect(self._act_set_color)
        self._btn_set_tags.clicked.connect(self._act_set_tags)
        self._btn_assign_material.clicked.connect(self._act_assign_material)
        self._btn_remove_material.clicked.connect(self._act_remove_material)

        # ----- Object Properties widget ---------------------------------
        self._widget = self._build_widget()

        # Layout assembly
        top = QHBoxLayout()
        top.addWidget(selection_group, 1)
        top.addWidget(status_group, 1)
        root_layout.addLayout(top)
        root_layout.addWidget(actions_group)
        root_layout.addWidget(QLabel("Object Properties Widget (content below):"))
        root_layout.addWidget(self._widget, 1)

        self.setCentralWidget(root)

        # Wire widget signals
        self._widget.property_change_requested.connect(self._on_property_change_requested)

        # Initial selection
        self._select("obj_mesh_01")
        self._refresh_status()

    # ----- Widget construction -----------------------------------------

    def _build_widget(self) -> Any:
        """Build the ObjectPropertiesWidget directly for inspection."""
        _logger.info("=== Building ObjectPropertiesWidget directly ===")
        translation_service = IdentityTranslationService()

        widget = ObjectPropertiesWidget(
            translation_service=translation_service,
            icon_provider=None,
        )
        widget.setObjectName("debug.object_properties.widget")

        # Seed with the current selection groups.
        editor_for_resolve = ObjectPropertiesEditor(
            domain_object_store=self._store,
            selection_service=self._selection,
            command_dispatcher=self._dispatcher,
            material_service=self._material_service,
        )
        groups = editor_for_resolve.resolve_properties()
        _print_group_info("Initial resolve", groups)
        widget.set_groups(groups)
        widget.set_object_id(self._selection.selected_object_id)

        _logger.info("=== Widget built; dumping widget tree ===")
        _print_widget_tree("  ", widget)
        return widget

    # ----- Selection / refresh ------------------------------------------

    def _select(self, object_id: str | None) -> None:
        _logger.info("=== User selected object_id=%r ===", object_id)
        self._selection.set_selected_object_id(object_id)
        self._refresh_widget_groups()
        self._refresh_status()

    def _refresh_scene(self) -> None:
        _logger.info("=== User pressed Refresh scene ===")
        object_id = self._selection.selected_object_id
        if object_id is None:
            _logger.info("No selection; resolving empty groups.")
            groups = self._editor().resolve_properties()
        else:
            _logger.info("Resolving groups for selection %r", object_id)
            groups = self._editor().resolve_properties_for((object_id,))
        _print_group_info("After refresh", groups)
        self._widget.set_groups(groups)
        self._widget.set_object_id(object_id)
        self._refresh_status()

    def _editor(self) -> ObjectPropertiesEditor:
        return ObjectPropertiesEditor(
            domain_object_store=self._store,
            selection_service=self._selection,
            command_dispatcher=self._dispatcher,
            material_service=self._material_service,
        )

    def _refresh_widget_groups(self) -> None:
        object_id = self._selection.selected_object_id
        editor = self._editor()
        if object_id is None:
            groups = editor.resolve_properties()
        else:
            groups = editor.resolve_properties_for((object_id,))
        _print_group_info("After selection change", groups)
        self._widget.set_groups(groups)
        self._widget.set_object_id(object_id)

    def _refresh_status(self) -> None:
        selected = self._selection.selected_object_id
        self._status_selected.setText(str(selected) if selected is not None else "—")
        group_count = len(self._widget.get_groups() if hasattr(self._widget, "get_groups") else ())
        self._status_groups.setText(f"{group_count} groups")
        self._status_dispatched.setText(f"{len(self._dispatcher.dispatched)} commands dispatched")
        self._status_error.setText("—")

    # ----- Actions -------------------------------------------------------

    def _act_toggle_visibility(self) -> None:
        object_id = self._selection.selected_object_id
        if object_id is None:
            _logger.warning("Cannot toggle visibility: no object selected")
            return
        record = self._store.get_record(object_id)
        new_visible = not record.visible
        _logger.info("=== Action: toggle visibility %s -> %s ===", record.visible, new_visible)
        self._widget.property_change_requested.emit("visible", new_visible)

    def _act_toggle_lock(self) -> None:
        object_id = self._selection.selected_object_id
        if object_id is None:
            _logger.warning("Cannot toggle lock: no object selected")
            return
        record = self._store.get_record(object_id)
        new_locked = not record.manipulation_locked
        _logger.info("=== Action: toggle lock %s -> %s ===", record.manipulation_locked, new_locked)
        self._widget.property_change_requested.emit("manipulation_locked", new_locked)

    def _act_set_opacity(self) -> None:
        _logger.info("=== Action: set opacity 0.5 ===")
        self._widget.property_change_requested.emit("opacity", 0.5)

    def _act_set_name(self) -> None:
        _logger.info("=== Action: rename to 'Debug Renamed' ===")
        self._widget.property_change_requested.emit("display_name", "Debug Renamed")

    def _act_set_color(self) -> None:
        _logger.info("=== Action: set color #ff0000 ===")
        self._widget.property_change_requested.emit("color", "#ff0000")

    def _act_set_tags(self) -> None:
        _logger.info("=== Action: set tags 'debug,test' ===")
        self._widget.property_change_requested.emit("tags", ("debug", "test"))

    def _act_assign_material(self) -> None:
        object_id = self._selection.selected_object_id
        if object_id is None:
            _logger.warning("Cannot assign material: no object selected")
            return
        _logger.info("=== Action: assign builtin.peek to %s ===", object_id)
        self._widget.property_change_requested.emit("change_material", "builtin.peek")

    def _act_remove_material(self) -> None:
        object_id = self._selection.selected_object_id
        if object_id is None:
            _logger.warning("Cannot remove material: no object selected")
            return
        _logger.info("=== Action: remove material from %s ===", object_id)
        self._widget.property_change_requested.emit("remove_material", object_id)

    # ----- Signal handlers ----------------------------------------------

    def _on_property_change_requested(self, definition_id: str, value: object) -> None:
        _logger.info(
            "=== property_change_requested: definition_id=%r value=%r (type=%s) ===",
            definition_id,
            value,
            type(value).__name__,
        )
        _logger.info("  Dispatcher commands before: %d", len(self._dispatcher.dispatched))
        # The editor normally handles this; here we simulate the editor's
        # update_property path so we can see what commands would be built.
        editor = self._editor()
        result = editor.update_property(definition_id, value)
        _logger.info("  editor.update_property returned: %s", result)
        _logger.info("  Dispatcher commands after: %d", len(self._dispatcher.dispatched))
        for idx, (cmd_type, cmd) in enumerate(self._dispatcher.dispatched):
            _logger.info("    [%d] %s -> %r", idx, cmd_type.__name__, cmd)

        # Re-resolve groups after mutation and refresh widget.
        object_id = self._selection.selected_object_id
        if object_id is not None:
            groups = editor.resolve_properties_for((object_id,))
            _print_group_info("After mutation resolve", groups)
            self._widget.set_groups(groups)
        self._refresh_status()


def main() -> int:
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)

    store = _build_store()
    selection = _MockSelectionService()
    dispatcher = _MockCommandDispatcher()
    material_service = _MockMaterialService()

    _logger.info("=== DomainObjectStore contents ===")
    for object_id in store.list_ids():
        record = store.get_record(object_id)
        _logger.info(
            "  %s: display_name=%r payload=%s visible=%s color=%r locked=%s "
            "opacity=%s tags=%r material_id=%r",
            object_id,
            record.display_name,
            type(record.payload).__name__,
            record.visible,
            record.color,
            record.manipulation_locked,
            record.opacity,
            record.tags,
            record.material_id,
        )

    window = _DebugWindow(store, selection, dispatcher, material_service)
    window.show()

    _logger.info("=== Debug window shown. Use the UI to interact. ===")
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
