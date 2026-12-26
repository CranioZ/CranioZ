"""Visual debug harness for the SliceControl widget.

Run with::

    .venv\\Scripts\\python.exe scripts/debug/ui/widgets/sliders/debug_slice_control.py

This is a manual inspection tool, not a test. It renders several
``SliceControl`` instances with different ranges, idle opacities and reveal
distances, plus controls to drive them programmatically and observe the
``value_changed`` signal, opacity and reveal/fade behavior.
"""

from __future__ import annotations

import sys

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from cranioz.ui.widgets.sliders import SliceControl


class DebugWindow(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("CranioZ — SliceControl Visual Debug")
        self.resize(900, 560)

        # --- widgets under test -------------------------------------
        self._control_default = SliceControl(bottom_margin=12)
        self._control_large = SliceControl(
            object_name_prefix="slice_control_large",
            bottom_margin=20,
            idle_opacity=0.55,
            reveal_distance=40,
            fade_delay_ms=1200,
        )
        self._control_opaque = SliceControl(idle_opacity=1.0)

        # initialize ranges and values
        self._control_default.set_range(0, 100, 10)
        self._control_large.set_range(1, 180, 45)
        self._control_opaque.set_range(0, 255, 128)

        # --- programmatic controls ----------------------------------
        self._target_spin = QSpinBox()
        self._target_spin.setRange(0, 1000)
        self._target_spin.setValue(10)

        set_button = QPushButton("Set default slice value")
        set_button.clicked.connect(self._set_default_value)

        range_button = QPushButton("Change default range to 0..200")
        range_button.clicked.connect(self._change_default_range)

        reveal_button = QPushButton("Reveal default")
        reveal_button.clicked.connect(self._control_default.reveal)

        fade_button = QPushButton("Fade default")
        fade_button.clicked.connect(self._control_default.fade)

        signal_status = QLabel("value_changed: —")
        opacity_status = QLabel("opacity: —")

        self._control_default.value_changed.connect(
            lambda v: signal_status.setText(f"value_changed: {v}")
        )

        # refresh opacity status periodically via a timer
        self._opacity_timer = QTimer(self)
        self._opacity_timer.setInterval(100)
        self._opacity_timer.timeout.connect(
            lambda: opacity_status.setText(
                f"opacity: {self._control_default.opacity:.2f} "
                f"(near={self._control_default.pointer_is_near})"
            )
        )
        self._opacity_timer.start()

        controls = QHBoxLayout()
        controls.addWidget(QLabel("Target value:"))
        controls.addWidget(self._target_spin)
        controls.addWidget(set_button)
        controls.addWidget(range_button)
        controls.addWidget(reveal_button)
        controls.addWidget(fade_button)
        controls.addStretch(1)
        controls.addWidget(signal_status)
        controls.addWidget(opacity_status)

        # --- layout --------------------------------------------------
        row = QHBoxLayout()
        row.addWidget(self._build_column("Default (0..100, v=10)", self._control_default))
        row.addWidget(self._build_column("Large (1..180, v=45)", self._control_large))
        row.addWidget(self._build_column("Opaque idle (0..255, v=128)", self._control_opaque))

        root = QVBoxLayout(self)
        root.addLayout(controls)
        root.addSpacing(12)
        root.addWidget(QLabel("SliceControl instances (float over viewport)"))
        root.addLayout(row, 1)

    def _build_column(self, title: str, control: SliceControl) -> QWidget:
        container = QWidget()
        column = QVBoxLayout(container)
        column.addWidget(QLabel(title))
        column.addWidget(control)
        column.addStretch(1)
        return container

    def _set_default_value(self) -> None:
        self._control_default.set_value(self._target_spin.value())

    def _change_default_range(self) -> None:
        self._control_default.set_range(0, 200, self._control_default.value)


def main() -> int:
    app = QApplication.instance() or QApplication(sys.argv)
    window = DebugWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
