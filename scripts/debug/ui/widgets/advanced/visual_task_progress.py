# scripts/_visual_task_progress.py
from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication

from cranioz.ui.theme.compiler import ThemeCompiler
from cranioz.ui.theme.tokens import THEME_TOKENS, ThemeName
from cranioz.ui.widgets.advanced.task_progress_surface import (
    TaskProgressState,
    TaskProgressSurface,
)

OUT = Path("_visual_out")
OUT.mkdir(exist_ok=True)


def main() -> int:
    app = QApplication(sys.argv)

    # Aplica o tema sem instanciar ThemeService (que exigiria SettingsService).
    compiler = ThemeCompiler()
    compiler.apply(compiler.compile(THEME_TOKENS[ThemeName.DARK]))

    for state in TaskProgressState:
        w = TaskProgressSurface()
        w.resize(420, 140)
        w.show()
        if state is TaskProgressState.RUNNING:
            w.on_progress(42.0)
        elif state is TaskProgressState.CANCELLING:
            w.on_progress(42.0)
            w._apply_state(TaskProgressState.CANCELLING)
        elif state is TaskProgressState.COMPLETED:
            w.on_progress(100.0)
            w.on_result(object())
        elif state is TaskProgressState.FAILED:
            w.on_progress(10.0)
            w.on_error(
                RuntimeError(
                    "Failed to import_objets DICOM: unsupported transfer syntax"
                )
            )
        elif state is TaskProgressState.CANCELLED:
            w.on_progress(10.0)
            w.on_cancel()
        app.processEvents()
        w.grab().save(str(OUT / f"{state.value}.png"))
        w.close()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
