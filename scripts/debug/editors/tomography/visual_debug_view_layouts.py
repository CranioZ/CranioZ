"""Visual debugging script: TomographyEditor view layouts (Slice 4B.5).

Launches a standalone window containing a ``TomographyEditor`` with a
synthetic DICOM volume applied to all four views. A button bar lets you
switch between every supported layout (1x1, 2x2, 2 vertical, 2 horizontal,
1x3, 3x1, 3x3, panoramic, ATM) so the result can be inspected manually.

Each layout switch closes the current window and opens a new one with the
new layout. This avoids Qt widget cache issues when reusing Views across
layout changes.

Usage:

    .venv\\Scripts\\python.exe scripts\\debug\\editors\\tomography\\visual_debug_view_layouts.py

This script is a *visual debugging* aid only. It does not replace
automated tests or clinical validation (AGENTS.md §8).
"""

from __future__ import annotations

import sys
from datetime import UTC, datetime
from unittest.mock import MagicMock

import numpy as np
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from cranioz.application.scene.scene_query import InMemorySceneQuery
from cranioz.domain.imaging.image_metadata import (
    ImageMetadata,
    ImageModality,
)
from cranioz.domain.imaging.volume import IntensityScale, Volume
from cranioz.domain.imaging.volume_geometry import VolumeGeometry
from cranioz.domain.imaging.volume_provenance import VolumeProvenance
from cranioz.domain.scene.domain_object_store import DomainObjectStore
from cranioz.editors.builtin.tomography.editor import TomographyEditor
from cranioz.editors.core.editor.editor_context import EditorContext


def _make_synthetic_volume() -> Volume:
    """Build a synthetic head-like volume (32x32x32, int16, HU-like)."""
    rng = np.random.default_rng(42)
    data = rng.normal(0, 50, size=(32, 32, 32)).astype(np.int16)
    # Add a bright "bone" blob in the center so something is visible.
    data[14:18, 14:18, 14:18] = 1000
    geometry = VolumeGeometry.identity(
        dimensions=(32, 32, 32),
        spacing=(1.0, 1.0, 1.0),
        origin=(0.0, 0.0, 0.0),
    )
    return Volume(
        data=data,
        geometry=geometry,
        metadata=ImageMetadata(modality=ImageModality.CT),
        intensity_scale=IntensityScale.HU,
        provenance=VolumeProvenance(
            import_timestamp=datetime(2026, 1, 1, 12, 0, tzinfo=UTC),
        ),
        volume_id="volume-debug",
    )


def _build_editor() -> TomographyEditor:
    """Build a TomographyEditor wired to a synthetic volume."""
    volume = _make_synthetic_volume()
    store = DomainObjectStore()
    store.add(
        object_id="volume-debug",
        obj=volume,
        classification="volume",
    )
    scene_query = InMemorySceneQuery()
    scene_query._add("volume-debug", volume)

    editor = TomographyEditor()
    context = EditorContext(
        editor_id=editor.editor_id,
        domain_object_store=store,
        scene_query=scene_query,
        selection_service=MagicMock(),
        tool_registry=MagicMock(),
        theme_service=MagicMock(),
        icon_provider=MagicMock(),
        translation_service=None,
    )
    editor.initialize(context)
    editor.activate()  # triggers refresh_scene -> applies the volume
    return editor


def _dump_layout(editor: TomographyEditor, label: str) -> None:
    """Print the current View Layout Tree to the terminal."""
    spec = editor.view_layout()
    renderer = editor._view_layout_renderer
    containers = (
        sorted(renderer._view_containers.keys())
        if renderer is not None
        else []
    )
    print(f"[DEBUG] {label}")
    print(f"[DEBUG]   view_layout() = {spec}")
    print(f"[DEBUG]   view containers = {containers}")
    print(f"[DEBUG]   active_view_id = {editor.active_view_id}")


def _build_window(layout_method: object, label: str, *args: object) -> QWidget:
    """Build a complete debug window for a given layout."""
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)

    window = QWidget()
    window.setWindowTitle("CranioZ — View Layout Debug (Slice 4B.5)")
    window.resize(1200, 800)

    root = QVBoxLayout(window)
    root.setContentsMargins(0, 0, 0, 0)
    root.setSpacing(0)

    # ----- Button bar --------------------------------------------------
    bar = QWidget()
    bar_layout = QHBoxLayout(bar)
    bar_layout.setContentsMargins(8, 4, 8, 4)
    bar_layout.setSpacing(6)

    editor = _build_editor()
    # Apply the requested layout
    if args:
        layout_method(editor, *args)  # type: ignore[misc]
    else:
        layout_method(editor)  # type: ignore[misc]
    content = editor.content_widget()

    root.addWidget(bar)
    root.addWidget(content, stretch=1)

    _dump_layout(editor, label)
    print()

    specs: list[tuple[str, object, tuple[object, ...]]] = [
        ("1x1 (Axial)", TomographyEditor.set_single_view, ("view.axial",)),
        ("1x1 (Coronal)", TomographyEditor.set_single_view, ("view.coronal",)),
        ("1x1 (Sagittal)", TomographyEditor.set_single_view, ("view.sagittal",)),
        ("1x1 (3D)", TomographyEditor.set_single_view, ("view.3d",)),
        ("2 Vertical", TomographyEditor.set_layout_two_vertical, ()),
        ("2 Horizontal", TomographyEditor.set_layout_two_horizontal, ()),
        ("2x2 (default)", TomographyEditor.set_layout_2x2, ()),
        ("1x3", TomographyEditor.set_layout_1x3, ()),
        ("3x1", TomographyEditor.set_layout_3x1, ()),
        ("3x3", TomographyEditor.set_layout_3x3, ()),
        ("Panoramic", TomographyEditor.set_layout_panoramic, ()),
        ("ATM", TomographyEditor.set_layout_atm, ()),
    ]

    for btn_label, method, btn_args in specs:
        btn = QPushButton(btn_label)
        btn.setMinimumWidth(110)
        btn.clicked.connect(
            lambda _checked, m=method, lbl=btn_label, a=btn_args: _switch(window, m, lbl, *a)  # type: ignore[arg-type]
        )
        bar_layout.addWidget(btn)

    bar_layout.addStretch(1)

    # ----- Window flags ------------------------------------------------
    window.setWindowFlags(window.windowFlags() | Qt.WindowType.WindowStaysOnTopHint)
    return window


def _switch(
    old_window: QWidget,
    layout_method: object,
    label: str,
    *args: object,
) -> None:
    """Close the current window and open a new one with the new layout."""
    old_window.close()
    old_window.deleteLater()
    new_window = _build_window(layout_method, label, *args)
    new_window.show()


def main() -> int:
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)

    window = _build_window(
        TomographyEditor.set_layout_2x2, "Initial state"
    )
    window.show()

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
