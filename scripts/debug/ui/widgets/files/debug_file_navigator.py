"""Visual debug harness for FileNavigator.

Run from the repository root with::

    .venv\\Scripts\\python.exe scripts/debug/ui/widgets/files/debug_file_navigator.py

The harness creates a temporary sample project, so visual inspection never
depends on or modifies the user's real files. It supports changing the
selection mode, accepted formats and application theme while displaying the
signals emitted by the widget.
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from cranioz.infrastructure.settings.in_memory_settings_service import (
    InMemorySettingsService,
)
from cranioz.ui.theme.service import ThemeService
from cranioz.ui.theme.tokens import ThemeMode, ThemeName
from cranioz.ui.widgets.files import FileNavigator, FileSelectionMode

_MODE_OPTIONS: tuple[tuple[str, FileSelectionMode], ...] = (
    ("Arquivo único", FileSelectionMode.FILE),
    ("Múltiplos arquivos", FileSelectionMode.FILES),
    ("Diretório", FileSelectionMode.DIRECTORY),
)

_FORMAT_OPTIONS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("Malhas (*.stl, *.obj, *.ply)", ("stl", "obj", "ply")),
    ("DICOM (*.dcm)", ("dcm",)),
    ("Todos os arquivos", ()),
)

_SAMPLE_FILES: tuple[tuple[str, str], ...] = (
    ("Scans/face_scan.stl", "solid face_scan\nendsolid face_scan\n"),
    ("Scans/upper_arch.obj", "# temporary upper arch sample\n"),
    ("Scans/lower_arch.ply", "ply\nformat ascii 1.0\n"),
    ("DICOM/IMG_0001.dcm", "temporary DICOM sample 1\n"),
    ("DICOM/IMG_0002.dcm", "temporary DICOM sample 2\n"),
    ("DICOM/IMG_0003.dcm", "temporary DICOM sample 3\n"),
    ("Documents/planning_notes.txt", "Temporary planning notes.\n"),
    ("preview.png", "Temporary preview placeholder.\n"),
)


def _populate_sample_project(root: Path) -> None:
    for relative_path, content in _SAMPLE_FILES:
        path = root / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")


class DebugWindow(QWidget):
    """Manual visual validation surface for FileNavigator."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("CranioZ - FileNavigator - Validação visual")
        self.resize(1120, 720)

        self._temporary_directory = tempfile.TemporaryDirectory(prefix="cranioz_file_navigator_")
        self._sample_root = Path(self._temporary_directory.name) / "CranioZ_FileNavigator_Demo"
        self._sample_root.mkdir(parents=True)
        _populate_sample_project(self._sample_root)

        self._theme_service = ThemeService(
            settings=InMemorySettingsService(),
            default_mode=ThemeMode.DARK,
        )

        self._navigator = FileNavigator()
        self._navigator.set_start_directory(self._sample_root)
        self._navigator.set_bookmarks(
            (
                self._sample_root,
                self._sample_root / "Scans",
                self._sample_root / "DICOM",
            )
        )

        self._mode_combo = QComboBox()
        for label, mode in _MODE_OPTIONS:
            self._mode_combo.addItem(label, mode)
        self._mode_combo.currentIndexChanged.connect(self._on_mode_changed)

        self._format_combo = QComboBox()
        for label, formats in _FORMAT_OPTIONS:
            self._format_combo.addItem(label, formats)
        self._format_combo.currentIndexChanged.connect(self._on_format_changed)

        self._theme_combo = QComboBox()
        self._theme_combo.addItem("Escuro", ThemeName.DARK)
        self._theme_combo.addItem("Claro", ThemeName.LIGHT)
        self._theme_combo.currentIndexChanged.connect(self._on_theme_changed)

        bookmark_button = QPushButton("Adicionar pasta atual aos favoritos")
        bookmark_button.clicked.connect(self._add_bookmark)

        controls = QHBoxLayout()
        controls.setContentsMargins(0, 0, 0, 0)
        controls.addWidget(QLabel("Modo:"))
        controls.addWidget(self._mode_combo)
        controls.addWidget(QLabel("Formatos:"))
        controls.addWidget(self._format_combo)
        controls.addWidget(QLabel("Tema:"))
        controls.addWidget(self._theme_combo)
        controls.addStretch(1)
        controls.addWidget(bookmark_button)

        instructions = QLabel(
            "Árvore temporária de demonstração. "
            "Navegue, altere o modo, teste a busca e selecione os itens."
        )
        instructions.setWordWrap(True)

        self._current_directory_label = QLabel()
        self._selection_label = QLabel()
        self._selection_label.setWordWrap(True)

        layout = QVBoxLayout(self)
        layout.addWidget(instructions)
        layout.addLayout(controls)
        layout.addWidget(self._navigator, 1)
        layout.addWidget(self._current_directory_label)
        layout.addWidget(self._selection_label)

        self._navigator.current_directory_changed.connect(self._on_current_directory_changed)
        self._navigator.selection_changed.connect(self._on_selection_changed)

        self._on_format_changed()
        self._on_current_directory_changed(self._navigator.current_directory())
        self._on_selection_changed(self._navigator.selected_paths())
        self._apply_theme(self._theme_service.theme())

    def _on_mode_changed(self) -> None:
        mode = self._mode_combo.currentData()
        if isinstance(mode, FileSelectionMode):
            self._navigator.set_selection_mode(mode)
            self._on_selection_changed(self._navigator.selected_paths())

    def _on_format_changed(self) -> None:
        formats = self._format_combo.currentData()
        if isinstance(formats, tuple):
            self._navigator.set_accepted_formats(formats)

    def _on_theme_changed(self) -> None:
        theme_name = self._theme_combo.currentData()
        mode = ThemeMode.DARK if theme_name is ThemeName.DARK else ThemeMode.LIGHT
        self._theme_service.set_mode(mode)
        self._apply_theme(self._theme_service.theme())

    def _apply_theme(self, _theme: ThemeName) -> None:
        self._theme_service.compiler().apply(self._theme_service.compiled())

    def _add_bookmark(self) -> None:
        self._navigator.add_current_directory_bookmark()

    def _on_current_directory_changed(self, directory: object) -> None:
        if isinstance(directory, Path):
            self._current_directory_label.setText(f"Diretório atual: {directory}")

    def _on_selection_changed(self, selection: object) -> None:
        if not isinstance(selection, tuple):
            return
        if not selection:
            self._selection_label.setText("Seleção: nenhum item")
            return

        paths = "\n".join(f"  • {path}" for path in selection)
        self._selection_label.setText(f"Seleção: {len(selection)} item(ns)\n{paths}")

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802
        self._temporary_directory.cleanup()
        super().closeEvent(event)


def main() -> int:
    app = QApplication.instance() or QApplication(sys.argv)
    app.setApplicationName("CranioZ FileNavigator Debug")
    window = DebugWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
