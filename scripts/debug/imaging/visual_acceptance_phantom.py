"""Visual acceptance harness for the Phase 4A reference phantom.

Purpose
-------
Exercise the human-verifiable criteria of ``implementation_plan.md``
§4A.4 that no automated test can capture:

- item 2 — anatomical orientation of the axial, coronal, and sagittal
  MPR views;
- item 4 — slice navigation and crosshair/slice correspondence;
- item 5 — intensity values and Window/Level behaviour;
- item 6 — 3D volume bounds and orientation.

The harness uses the deterministic ``build_reference_phantom()``
volume, so the expected position of each HU marker is known in
advance. See ``tests/fixtures/imaging/reference_phantom.py``.

This script is a developer tool, not production code. It lives under
``scripts/`` (excluded from ruff and mypy by ``pyproject.toml``) and
is not imported by the application.

Usage
-----
::

    .venv\\Scripts\\python.exe scripts\\debug\\imaging\\visual_acceptance_phantom.py

The window shows:

- three MPR views (axial, coronal, sagittal), each with a slice slider;
- a 3D viewport;
- a read-only text panel listing the phantom markers and the
  expected physical position of each ``probe_ijk``.

Observe, for each checklist item, whether the rendered result matches
the expected physical arrangement. Report ``ok`` or ``problem: ...``
per item.
"""

from __future__ import annotations

import sys
from pathlib import Path

# Ensure ``src/`` is importable when the script is run directly.
_SRC = Path(__file__).resolve().parents[3] / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtGui import QSurfaceFormat  # noqa: E402
from PySide6.QtWidgets import (  # noqa: E402
    QApplication,
    QGridLayout,
    QLabel,
    QMainWindow,
    QPlainTextEdit,
    QSplitter,
    QWidget,
)

from cranioz.editors.views.mpr_viewer.view import MPRView  # noqa: E402
from cranioz.editors.views.viewport_3d.view import Viewport3DView  # noqa: E402
from tests.fixtures.imaging.reference_phantom import (  # noqa: E402
    PHANTOM_DIMENSIONS,
    PHANTOM_DIRECTION,
    PHANTOM_ORIGIN,
    PHANTOM_REGIONS,
    PHANTOM_SPACING,
    build_reference_phantom,
)


def _marker_report() -> str:
    """Human-readable summary of the phantom markers and their positions."""
    import numpy as np

    d = np.array(PHANTOM_DIRECTION, dtype=np.float64)
    s = np.array(PHANTOM_SPACING, dtype=np.float64)
    o = np.array(PHANTOM_ORIGIN, dtype=np.float64)

    lines: list[str] = []
    lines.append("Phantom: imaging-reference-asymmetric-v1")
    lines.append(f"  dimensions (nx, ny, nz) = {PHANTOM_DIMENSIONS}")
    lines.append(f"  spacing    (sx, sy, sz) = {PHANTOM_SPACING} mm")
    lines.append(f"  origin     (RAS)        = {PHANTOM_ORIGIN} mm")
    lines.append("  direction (RAS):")
    for row in PHANTOM_DIRECTION:
        lines.append(f"    {row}")
    lines.append("")
    lines.append("Markers (voxel-index → physical RAS):")
    for region in PHANTOM_REGIONS:
        ijk = np.array(region.probe_ijk, dtype=np.float64)
        world = o + d @ (s * ijk)
        lines.append(
            f"  {region.name:12s} HU={region.value_hu:5d}  "
            f"probe_ijk={region.probe_ijk}  "
            f"→ physical=({world[0]:.2f}, {world[1]:.2f}, {world[2]:.2f})"
        )
    lines.append("")
    lines.append("Checklist (implementation_plan.md §4A.4):")
    lines.append("  [2] Orientation: axial/coronal/sagittal match RAS.")
    lines.append("  [4] Slider changes slice; crosshair stays on the same")
    lines.append("      physical coordinates across views.")
    lines.append("  [5] HU values plausible; W/L changes contrast only.")
    lines.append("  [6] 3D bounds and orientation match the phantom box.")
    return "\n".join(lines)


class _AcceptanceWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("CranioZ — Phase 4A visual acceptance (phantom)")
        self.resize(1400, 900)

        volume = build_reference_phantom()

        axial = MPRView(view_id="view.mpr_axial.acceptance", view_type="axial")
        coronal = MPRView(view_id="view.mpr_coronal.acceptance", view_type="coronal")
        sagittal = MPRView(view_id="view.mpr_sagittal.acceptance", view_type="sagittal")
        viewport = Viewport3DView(view_id="view.viewport_3d.acceptance")

        for view in (axial, coronal, sagittal):
            view.set_volume(volume)
        viewport.set_volume(volume)

        grid = QGridLayout()
        grid.setContentsMargins(4, 4, 4, 4)
        grid.setSpacing(4)
        grid.addWidget(axial.content_widget(), 0, 0)
        grid.addWidget(coronal.content_widget(), 0, 1)
        grid.addWidget(sagittal.content_widget(), 0, 2)
        grid.addWidget(viewport.content_widget(), 1, 0, 1, 2)

        report = QPlainTextEdit()
        report.setReadOnly(True)
        report.setPlainText(_marker_report())
        report.setMinimumWidth(420)
        grid.addWidget(report, 1, 2)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        left = QWidget()
        left.setLayout(grid)
        splitter.addWidget(left)
        splitter.setStretchFactor(0, 1)
        self.setCentralWidget(splitter)

        self._views = (axial, coronal, sagittal, viewport)

    def closeEvent(self, event) -> None:  # noqa: N802 - Qt naming
        for view in self._views:
            view.dispose()
        super().closeEvent(event)


def main() -> int:
    # QSurfaceFormat must be configured before the first QApplication,
    # matching the production boot sequence (ADR-0011, §3.4 of the
    # vtkImageReslice investigation).
    QApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
    fmt = QSurfaceFormat()
    fmt.setDepthBufferSize(24)
    fmt.setStencilBufferSize(8)
    fmt.setVersion(3, 2)
    fmt.setProfile(QSurfaceFormat.OpenGLContextProfile.CoreProfile)
    QSurfaceFormat.setDefaultFormat(fmt)

    app = QApplication(sys.argv)
    window = _AcceptanceWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())