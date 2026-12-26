"""Visual debug harness for the IconButton widget.

Run with::

    .venv\\Scripts\\python.exe scripts/debug/ui/widgets/buttons/debug_icon_button.py

This is a manual inspection tool, not a test. It renders several ``IconButton``
instances with different icons, tooltips, sizes and selection states, plus
controls to drive them programmatically and observe the ``clicked`` and
``toggled`` signals.
"""

from __future__ import annotations

import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from cranioz.ui.widgets.buttons import IconButton


class DebugWindow(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("CranioZ — IconButton Visual Debug")
        self.resize(900, 520)

        # --- widgets under test -------------------------------------
        self._btn_default = IconButton(icon_name="edit", tooltip="Editar")
        self._btn_checkable = IconButton(icon_name="lock", tooltip="Bloquear", checkable=True)
        self._btn_checked = IconButton(
            icon_name="visibility", tooltip="Mostrar", checkable=True, checked=True
        )
        self._btn_disabled = IconButton(icon_name="delete", tooltip="Excluir", enabled=False)
        self._btn_large = IconButton(icon_name="home", tooltip="Início", size=32)

        # --- programmatic controls ----------------------------------
        signal_status = QLabel("clicked: — | toggled: —")

        self._btn_default.clicked.connect(lambda: signal_status.setText("clicked: Editar"))
        self._btn_checkable.toggled.connect(
            lambda checked: signal_status.setText(f"toggled: Bloquear = {checked}")
        )
        self._btn_checked.toggled.connect(
            lambda checked: signal_status.setText(f"toggled: Mostrar = {checked}")
        )

        toggle_enabled = QCheckBox("Habilitar botão Excluir")
        toggle_enabled.setChecked(False)
        toggle_enabled.stateChanged.connect(
            lambda state: self._btn_disabled.setEnabled(state == Qt.CheckState.Checked)
        )

        toggle_checkable = QCheckBox("Tornar Editar checkable")
        toggle_checkable.stateChanged.connect(
            lambda state: self._btn_default.setCheckable(state == Qt.CheckState.Checked)
        )

        controls = QHBoxLayout()
        controls.addWidget(toggle_enabled)
        controls.addWidget(toggle_checkable)
        controls.addStretch(1)
        controls.addWidget(signal_status)

        # --- layout --------------------------------------------------
        row = QHBoxLayout()
        row.addWidget(self._build_column("Default (edit)", self._btn_default))
        row.addWidget(self._build_column("Checkable (lock)", self._btn_checkable))
        row.addWidget(self._build_column("Checked (visibility)", self._btn_checked))
        row.addWidget(self._build_column("Disabled (delete)", self._btn_disabled))
        row.addWidget(self._build_column("Large size 32 (home)", self._btn_large))
        row.addStretch(1)

        root = QVBoxLayout(self)
        root.addLayout(controls)
        root.addSpacing(12)
        root.addWidget(QLabel("IconButton instances"))
        root.addLayout(row, 1)

    def _build_column(self, title: str, button: IconButton) -> QWidget:
        container = QWidget()
        column = QVBoxLayout(container)
        column.addWidget(QLabel(title))
        column.addWidget(button, alignment=Qt.AlignmentFlag.AlignCenter)
        column.addStretch(1)
        return container


def main() -> int:
    app = QApplication.instance() or QApplication(sys.argv)
    window = DebugWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
