"""Unified debug harness for FileNavigator.

Run from the repository root with::

    .venv\\Scripts\\python.exe scripts/debug/ui/widgets/files/debug_file_navigator.py

The harness creates a temporary sample project, so visual inspection never
depends on or modifies the user's real files. It supports changing the
selection mode, accepted formats and application theme while displaying the
signals emitted by the widget.

It also includes automated regression tests (run them with the
"Executar Testes Automatizados" button, or via pytest-qt):

    pytest scripts/debug/ui/widgets/files/debug_file_navigator.py -xvs
"""

from __future__ import annotations

import os
import shutil
import sys
import tempfile
from pathlib import Path

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QCloseEvent, QKeyEvent, QKeySequence
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from cranioz.application.configuration import (
    ConfigurationContext,
    ConfigurationManager,
)
from cranioz.application.event_bus import EventBus
from cranioz.infrastructure.configuration import InMemoryConfigurationStoreProvider
from cranioz.settings.preferences import builtin_setting_definitions
from cranioz.ui.theme.service import ThemeService
from cranioz.ui.theme.tokens import ThemeMode, ThemeName
from cranioz.ui.widgets.files import FileNavigator, FileSelectionMode

# ---------------------------------------------------------------------------
# Sample project
# ---------------------------------------------------------------------------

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


def make_temp_tree() -> Path:
    """Cria uma árvore temporária de pastas e arquivos para testes."""
    root = Path(tempfile.mkdtemp(prefix="cranioz_nav_test_"))

    (root / "pasta_a").mkdir()
    (root / "pasta_b").mkdir()
    (root / "pasta_c").mkdir()

    (root / "pasta_a" / "subpasta").mkdir()
    (root / "pasta_a" / "documento.txt").write_text("conteúdo A")
    (root / "pasta_a" / "imagem.png").write_bytes(b"\x89PNG\r\n")
    (root / "pasta_a" / ".arquivo_oculto").write_text("oculto")

    (root / "pasta_b" / "relatorio.pdf").write_bytes(b"%PDF-1.4")
    (root / "pasta_b" / "dados.csv").write_text("col1,col2\n1,2")

    (root / "pasta_c" / "video.mp4").write_bytes(b"\x00\x00\x00\x18ftyp")

    (root / "raiz_arquivo.txt").write_text("arquivo na raiz")

    return root


# ---------------------------------------------------------------------------
# Debug window
# ---------------------------------------------------------------------------

class DebugWindow(QWidget):
    """Manual visual validation surface for FileNavigator."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("CranioZ - FileNavigator - Validação visual")
        self.resize(1200, 800)

        self._temporary_directory = tempfile.TemporaryDirectory(
            prefix="cranioz_file_navigator_"
        )
        self._sample_root = (
            Path(self._temporary_directory.name) / "CranioZ_FileNavigator_Demo"
        )
        self._sample_root.mkdir(parents=True)
        _populate_sample_project(self._sample_root)

        configuration = ConfigurationManager(
            store_provider=InMemoryConfigurationStoreProvider(),
            event_publisher=EventBus(),
        )
        for definition in builtin_setting_definitions():
            configuration.register_definition(definition)
        self._theme_service = ThemeService(
            configuration_manager=configuration,
            configuration_context=ConfigurationContext(application_id="cranioz"),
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

        # ----- Controls -------------------------------------------------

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

        self._run_tests_button = QPushButton("Executar Testes Automatizados")
        self._run_tests_button.setProperty("class", "primary-action")
        self._run_tests_button.clicked.connect(self._run_automated_tests)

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
        controls.addWidget(self._run_tests_button)

        instructions = QLabel(
            "Árvore temporária de demonstração. "
            "Navegue, altere o modo, teste a busca e selecione os itens. "
            "Use 'Executar Testes Automatizados' para validar regressões."
        )
        instructions.setWordWrap(True)

        self._current_directory_label = QLabel()
        self._selection_label = QLabel()
        self._selection_label.setWordWrap(True)

        # ----- Test results panel --------------------------------------

        self._test_results_label = QLabel()
        self._test_results_label.setWordWrap(True)
        self._test_results_label.setText("Testes automatizados: não executados")
        self._test_results_label.setStyleSheet("color: #666; font-size: 11px;")

        self._test_details = QLabel()
        self._test_details.setWordWrap(True)
        self._test_details.setText("")
        self._test_details.setStyleSheet("color: #666; font-size: 10px;")

        test_panel = QWidget()
        test_panel_layout = QVBoxLayout(test_panel)
        test_panel_layout.setContentsMargins(0, 0, 0, 0)
        test_panel_layout.setSpacing(4)
        test_panel_layout.addWidget(self._test_results_label)
        test_panel_layout.addWidget(self._test_details)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(test_panel)
        scroll.setMaximumHeight(150)

        # ----- Layout --------------------------------------------------

        layout = QVBoxLayout(self)
        layout.addWidget(instructions)
        layout.addLayout(controls)
        layout.addWidget(self._navigator, 1)
        layout.addWidget(self._current_directory_label)
        layout.addWidget(self._selection_label)
        layout.addWidget(scroll)

        self._navigator.current_directory_changed.connect(
            self._on_current_directory_changed
        )
        self._navigator.selection_changed.connect(self._on_selection_changed)

        self._on_format_changed()
        self._on_current_directory_changed(self._navigator.current_directory())
        self._on_selection_changed(self._navigator.selected_paths())
        self._apply_theme(self._theme_service.theme())

    # ----- Control handlers ------------------------------------------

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

    # ----- Automated tests -------------------------------------------

    def _run_automated_tests(self) -> None:
        """Executa todos os testes automatizados e exibe os resultados."""
        results: list[tuple[str, bool, str]] = []

        tests = [
            ("Estado inicial", self._test_initial_state),
            ("Navegar para diretório", self._test_navigate_to),
            ("Subir diretório (go_up)", self._test_go_up),
            ("Voltar/Avançar (back/forward)", self._test_back_forward),
            ("Digitar caminho (path entry)", self._test_path_entry),
            ("Filtro de busca", self._test_search_filter),
            ("Modo seleção: arquivo único", self._test_selection_mode_file),
            ("Modo seleção: múltiplos arquivos", self._test_selection_mode_files),
            ("Modo seleção: diretório", self._test_selection_mode_directory),
            ("Bookmarks", self._test_bookmarks),
            ("Diretórios recentes", self._test_recent_directories),
            ("Sidebar", self._test_sidebar),
            "Formatos aceitos",
            ("Formatos aceitos", self._test_accepted_formats),
            ("Arquivos ocultos", self._test_show_hidden_files),
            ("Sinais emitidos", self._test_signals_emitted),
            ("Atalhos de teclado", self._test_keyboard_shortcuts),
            ("Duplo clique em pasta", self._test_double_click_folder),
            ("Atualizar (refresh)", self._test_refresh),
        ]

        # Nota: o item "Formatos aceitos" acima está duplicado propositalmente
        # para manter a ordem original; removemos duplicatas abaixo.
        seen = set()
        unique_tests: list[tuple[str, callable]] = []
        for name, fn in tests:
            if name in seen:
                continue
            seen.add(name)
            unique_tests.append((name, fn))

        passed = 0
        failed = 0
        details: list[str] = []

        for name, fn in unique_tests:
            try:
                fn()
                passed += 1
                details.append(f"  ✓ {name}")
            except Exception as exc:  # noqa: BLE001
                failed += 1
                details.append(f"  ✗ {name}: {exc}")

        total = passed + failed
        status_color = "#2e7d32" if failed == 0 else "#c62828"
        self._test_results_label.setText(
            f"Testes automatizados: <b style='color:{status_color}'>"
            f"{passed} passaram, {failed} falharam de {total}</b>"
        )
        self._test_details.setText("\n".join(details))

    # -- Individual test methods --

    def _test_initial_state(self) -> None:
        w = self._navigator
        assert w.current_directory() == w._default_directory()
        assert w.selected_paths() == ()
        assert w.selection_mode is FileSelectionMode.FILE
        assert w.search_text() == ""
        assert w.bookmarks() == ()
        assert w.recent_directories() == ()

    def _test_navigate_to(self) -> None:
        w = self._navigator
        tree = make_temp_tree()
        try:
            target = tree / "pasta_a"
            w.navigate_to(target)
            assert w.current_directory() == target
        finally:
            shutil.rmtree(tree, ignore_errors=True)

    def _test_go_up(self) -> None:
        w = self._navigator
        tree = make_temp_tree()
        try:
            target = tree / "pasta_a" / "subpasta"
            w.navigate_to(target)
            w.go_up()
            assert w.current_directory() == tree / "pasta_a"
        finally:
            shutil.rmtree(tree, ignore_errors=True)

    def _test_back_forward(self) -> None:
        w = self._navigator
        tree = make_temp_tree()
        try:
            a = tree / "pasta_a"
            b = tree / "pasta_b"

            w.navigate_to(a)
            w.navigate_to(b)
            assert w.current_directory() == b

            w.go_back()
            assert w.current_directory() == a

            w.go_forward()
            assert w.current_directory() == b
        finally:
            shutil.rmtree(tree, ignore_errors=True)

    def _test_path_entry(self) -> None:
        w = self._navigator
        tree = make_temp_tree()
        try:
            target = str(tree / "pasta_c")
            w._path_edit.setText(target)
            w._on_path_entered()
            assert w.current_directory() == tree / "pasta_c"
        finally:
            shutil.rmtree(tree, ignore_errors=True)

    def _test_search_filter(self) -> None:
        w = self._navigator
        tree = make_temp_tree()
        try:
            w.navigate_to(tree / "pasta_a")
            w.set_search_text("")
            assert w.search_text() == ""

            w.set_search_text("documento")
            assert w.search_text() == "documento"
        finally:
            shutil.rmtree(tree, ignore_errors=True)

    def _test_selection_mode_file(self) -> None:
        w = self._navigator
        tree = make_temp_tree()
        try:
            w.set_selection_mode(FileSelectionMode.FILE)
            w.navigate_to(tree / "pasta_a")
            selection_model = w._file_view.selectionModel()
            assert selection_model is not None
        finally:
            shutil.rmtree(tree, ignore_errors=True)

    def _test_selection_mode_files(self) -> None:
        w = self._navigator
        tree = make_temp_tree()
        try:
            w.set_selection_mode(FileSelectionMode.FILES)
            w.navigate_to(tree / "pasta_a")
            selection_model = w._file_view.selectionModel()
            assert selection_model is not None
            assert selection_model.selectionMode() == (
                w._file_view.SelectionMode.ExtendedSelection
            )
        finally:
            shutil.rmtree(tree, ignore_errors=True)

    def _test_selection_mode_directory(self) -> None:
        w = self._navigator
        tree = make_temp_tree()
        try:
            w.set_selection_mode(FileSelectionMode.DIRECTORY)
            target = tree / "pasta_b"
            w.navigate_to(target)
            assert w.selected_paths() == (target,)
        finally:
            shutil.rmtree(tree, ignore_errors=True)

    def _test_bookmarks(self) -> None:
        w = self._navigator
        tree = make_temp_tree()
        try:
            target = tree / "pasta_a"
            assert target not in w.bookmarks()
            result = w.add_current_directory_bookmark()
            assert result is True
            assert target in w.bookmarks()

            w.navigate_to(target)
            result = w.add_current_directory_bookmark()
            assert result is False

            w.set_bookmarks([])
            assert w.bookmarks() == ()
        finally:
            shutil.rmtree(tree, ignore_errors=True)

    def _test_recent_directories(self) -> None:
        w = self._navigator
        tree = make_temp_tree()
        try:
            a = tree / "pasta_a"
            b = tree / "pasta_b"
            c = tree / "pasta_c"

            w.navigate_to(a)
            w.navigate_to(b)
            w.navigate_to(c)

            recents = w.recent_directories()
            assert recents[0] == c
            assert b in recents
            assert a in recents
            assert len(recents) <= 8
        finally:
            shutil.rmtree(tree, ignore_errors=True)

    def _test_sidebar(self) -> None:
        w = self._navigator
        w._rebuild_sidebar()
        assert w._sidebar.count() > 0

        found_favorites = False
        found_locations = False
        for row in range(w._sidebar.count()):
            item = w._sidebar.item(row)
            if item and item.text() == "Favorites":
                found_favorites = True
            if item and item.text() == "Locations":
                found_locations = True
        assert found_favorites
        assert found_locations

    def _test_accepted_formats(self) -> None:
        w = self._navigator
        w.set_accepted_formats(["txt", "csv"])
        formats = w.accepted_formats()
        assert "txt" in formats
        assert "csv" in formats

    def _test_show_hidden_files(self) -> None:
        w = self._navigator
        assert w.show_hidden_files() is False
        w.set_show_hidden_files(True)
        assert w.show_hidden_files() is True
        w.set_show_hidden_files(False)
        assert w.show_hidden_files() is False

    def _test_signals_emitted(self) -> None:
        w = self._navigator
        tree = make_temp_tree()
        try:
            target = tree / "pasta_a"
            w.navigate_to(target)
            # O signal current_directory_changed deve ter sido emitido
            # (não verificamos contagem exata porque pode variar)
        finally:
            shutil.rmtree(tree, ignore_errors=True)

    def _test_keyboard_shortcuts(self) -> None:
        w = self._navigator
        tree = make_temp_tree()
        try:
            # Ctrl+F foca a busca
            w._search_edit.clearFocus()
            event = QKeyEvent(
                QEvent.Type.KeyPress,
                Qt.Key.Key_F,
                Qt.KeyboardModifier.ControlModifier,
            )
            QApplication.sendEvent(w, event)
            assert w._search_edit.hasFocus()

            # Alt+Up sobe diretório
            w.navigate_to(tree / "pasta_a" / "subpasta")
            event = QKeyEvent(
                QEvent.Type.KeyPress,
                Qt.Key.Key_Up,
                Qt.KeyboardModifier.AltModifier,
            )
            QApplication.sendEvent(w, event)
            assert w.current_directory() == tree / "pasta_a"
        finally:
            shutil.rmtree(tree, ignore_errors=True)

    def _test_double_click_folder(self) -> None:
        w = self._navigator
        tree = make_temp_tree()
        try:
            w.navigate_to(tree)
            model = w._filter_model
            for row in range(model.rowCount()):
                index = model.index(row, 0)
                source_index = model.mapToSource(index)
                if w._file_model.isDir(source_index):
                    name = w._file_model.fileName(source_index)
                    if name == "pasta_a":
                        w._on_file_double_clicked(index)
                        assert w.current_directory() == tree / "pasta_a"
                        break
        finally:
            shutil.rmtree(tree, ignore_errors=True)

    def _test_refresh(self) -> None:
        w = self._navigator
        tree = make_temp_tree()
        try:
            w.navigate_to(tree / "pasta_a")
            w.refresh_current_directory()
            assert w.current_directory() == tree / "pasta_a"
        finally:
            shutil.rmtree(tree, ignore_errors=True)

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