"""Visual debug harness for the LabeledSlider (SingleSlider) widget.

Run with::

    .venv\\Scripts\\python.exe scripts/debug/ui/widgets/sliders/debug_labeled_slider.py

This is a manual inspection tool, not a test. It renders several
``LabeledSlider`` instances with different ranges, orientations and initial
values, plus controls to drive them programmatically and observe the
``value_changed`` signal.
"""

from __future__ import annotations

import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from cranioz.ui.widgets.sliders import LabeledSlider


class DebugWindow(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("CranioZ — LabeledSlider (SingleSlider) Visual Debug")
        self.resize(900, 520)

        # --- widgets under test -------------------------------------
        self._slider_default = LabeledSlider("Opacity", value=50)
        self._slider_custom_range = LabeledSlider("Contrast", minimum=-100, maximum=100, value=0)
        self._slider_vertical = LabeledSlider(
            "Rotation",
            minimum=0,
            maximum=360,
            value=90,
            orientation=Qt.Orientation.Vertical,
        )
        self._slider_readout = LabeledSlider("Scale", minimum=1, maximum=200, value=100)

        # --- programmatic controls ----------------------------------
        self._target_spin = QSpinBox()
        self._target_spin.setRange(-1000, 1000)
        self._target_spin.setValue(50)

        set_button = QPushButton("Set default slider value")
        set_button.clicked.connect(self._set_default_value)

        range_button = QPushButton("Change default range to 0..200")
        range_button.clicked.connect(self._change_default_range)

        label_button = QPushButton("Rename default to 'Brightness'")
        label_button.clicked.connect(self._rename_default)

        signal_status = QLabel("value_changed: —")

        self._slider_default.value_changed.connect(
            lambda v: signal_status.setText(f"value_changed: {v}")
        )

        controls = QHBoxLayout()
        controls.addWidget(QLabel("Target value:"))
        controls.addWidget(self._target_spin)
        controls.addWidget(set_button)
        controls.addWidget(range_button)
        controls.addWidget(label_button)
        controls.addStretch(1)
        controls.addWidget(signal_status)

        # --- layout --------------------------------------------------
        row = QHBoxLayout()
        row.addWidget(self._build_column("Default (0..100, value=50)", self._slider_default))
        row.addWidget(
            self._build_column("Custom range (-100..100, value=0)", self._slider_custom_range)
        )
        row.addWidget(self._build_column("Vertical (0..360, value=90)", self._slider_vertical))
        row.addWidget(self._build_column("Scale (1..200, value=100)", self._slider_readout))

        root = QVBoxLayout(self)
        root.addLayout(controls)
        root.addSpacing(12)
        root.addWidget(QLabel("LabeledSlider instances"))
        root.addLayout(row, 1)

    def _build_column(self, title: str, slider: LabeledSlider) -> QWidget:
        container = QWidget()
        column = QVBoxLayout(container)
        column.addWidget(QLabel(title))
        column.addWidget(slider)
        column.addStretch(1)
        return container

    def _set_default_value(self) -> None:
        self._slider_default.set_value(self._target_spin.value())

    def _change_default_range(self) -> None:
        self._slider_default.set_range(0, 200)

    def _rename_default(self) -> None:
        self._slider_default.set_label("Brightness")


def main() -> int:
    app = QApplication.instance() or QApplication(sys.argv)
    window = DebugWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
