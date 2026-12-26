"""Visual debug harness for the ColorControl gradient tracks.

Run with::

    uv run python scripts/debug/ui/widgets/sliders/debug_color_control.py

This is a manual inspection tool, not a test. It renders ``ColorControl`` in
all supported models (RGB, CMYK, HSV, and dental HCV) so the live gradient
tracks, handle visibility, and channel updates can be inspected while
dragging the sliders or switching representations.
"""

from __future__ import annotations

import sys

from PySide6.QtWidgets import (
    QApplication,
    QGridLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from cranioz.ui.theme.compiler import ThemeCompiler
from cranioz.ui.theme.tokens import THEME_TOKENS, ThemeName
from cranioz.ui.widgets.sliders import ColorControl, ColorModel


def _format_color(color: tuple[float, float, float]) -> str:
    red, green, blue = (round(max(0.0, min(1.0, channel)) * 255) for channel in color)
    return f"RGB ({red}, {green}, {blue})  #{red:02X}{green:02X}{blue:02X}"


class DebugWindow(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("CranioZ — ColorControl Gradient Tracks Visual Debug")
        self.resize(860, 640)

        grid = QGridLayout(self)
        grid.setContentsMargins(24, 24, 24, 24)
        grid.setHorizontalSpacing(32)
        grid.setVerticalSpacing(24)

        cases = (
            ("RGB", ColorModel.RGB, (0.2, 0.4, 0.6)),
            ("CMYK", ColorModel.CMYK, (0.2, 0.4, 0.6)),
            ("HSV", ColorModel.HSV, (0.2, 0.4, 0.6)),
            ("HCV (dental approximation)", ColorModel.HCV, (0.82, 0.72, 0.60)),
        )
        for index, (title, model, color) in enumerate(cases):
            column = index % 2
            row = index // 2

            container = QWidget()
            column_layout = QVBoxLayout(container)
            column_layout.setContentsMargins(0, 0, 0, 0)
            column_layout.setSpacing(8)

            heading = QLabel(title)
            heading.setStyleSheet("font-weight: 600;")
            status = QLabel(_format_color(color))

            control = ColorControl(color=color, model=model)
            control.setMinimumWidth(340)
            control.color_changed.connect(
                lambda changed, label=status: label.setText(_format_color(changed))
            )

            column_layout.addWidget(heading)
            column_layout.addWidget(control)
            column_layout.addWidget(status)
            column_layout.addStretch(1)
            grid.addWidget(container, row, column)


def main() -> int:
    app = QApplication.instance() or QApplication(sys.argv)
    compiler = ThemeCompiler()
    compiler.apply(compiler.compile(THEME_TOKENS[ThemeName.DARK]))
    window = DebugWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
