"""Data source selection panel for import.

The origin structure (file, multiple files, directory or compound)
is determined exclusively by the `source_structure` of the
selected subcategory definition. The panel does not infer formats nor read files.
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QFileDialog,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from cranioz.application.importing.contracts import (
    ImportOrigin,
    ImportSource,
    SourceStructure,
)
from cranioz.application.importing.definitions.model import ImportSubcategoryDefinition
from cranioz.infrastructure.i18n.translation_service import TranslationService


class ImportSourcePanel(QWidget):
    """Responsive panel for selecting files/directories."""

    source_changed = Signal(object)  # Emits ImportSource | None

    def __init__(
        self,
        translation_service: TranslationService | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._tr_service = translation_service
        self._definition: ImportSubcategoryDefinition | None = None
        self._selected_paths: tuple[Path, ...] = ()

        self._setup_ui()
        self._set_empty_state()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(1)

        # Empty state (no subcategory selected)
        self._empty_label = QLabel()
        self._empty_label.setWordWrap(True)
        self._empty_label.setStyleSheet("color: palette(disabled-text); font-size: 14px;")
        layout.addWidget(self._empty_label)

        # Selection area
        self._selection_widget = QWidget()
        self._selection_widget.setObjectName("cranioz.import_dialog.source_selection")
        selection_layout = QVBoxLayout(self._selection_widget)
        selection_layout.setContentsMargins(0, 0, 0, 0)
        selection_layout.setSpacing(1)

        self._pick_button = QPushButton()
        self._pick_button.clicked.connect(self._on_pick_clicked)

        self._selection_label = QLabel()
        self._selection_label.setWordWrap(True)
        self._selection_label.setStyleSheet("font-family: monospace; padding: 8px;")

        selection_layout.addWidget(self._pick_button)
        selection_layout.addWidget(self._selection_label)
        selection_layout.addStretch(1)
        layout.addWidget(self._selection_widget)

        # Preview placeholder (deferred to 4B.3.3+)
        self._preview_placeholder = QLabel()
        self._preview_placeholder.setAlignment(
            self._preview_placeholder.alignment() | 0x0080  # Qt.AlignHCenter
        )
        self._preview_placeholder.setStyleSheet(
            "border: 1px dashed palette(mid); padding: 32px; color: palette(disabled-text);"
        )
        layout.addWidget(self._preview_placeholder)

    def set_definition(self, definition: ImportSubcategoryDefinition | None) -> None:
        """Updates the panel for the selected subcategory (or empty state)."""
        self._definition = definition
        self._selected_paths = ()

        if definition is None:
            self._set_empty_state()
            self._emit_source()
            return

        self._empty_label.hide()
        self._selection_widget.show()
        self._preview_placeholder.show()

        self._preview_placeholder.setText(
            self._tr(
                "import_dialog.source.preview_unavailable", "Preview not available in this version."
            )
        )

        if definition.source_structure == SourceStructure.FILE:
            self._pick_button.setText(
                self._tr("import_dialog.source.pick_file", "Choose file...")
            )
            self._pick_button.setEnabled(True)
        elif definition.source_structure == SourceStructure.FILES:
            self._pick_button.setText(
                self._tr("import_dialog.source.pick_files", "Choose files...")
            )
            self._pick_button.setEnabled(True)
        elif definition.source_structure == SourceStructure.DIRECTORY:
            self._pick_button.setText(
                self._tr("import_dialog.source.pick_directory", "Choose folder...")
            )
            self._pick_button.setEnabled(True)
        else:  # SourceStructure.COMPOUND
            self._pick_button.setText(
                self._tr("import_dialog.source.pick_compound", "Select compound origin...")
            )
            self._pick_button.setEnabled(False)
            self._preview_placeholder.setText(
                self._tr(
                    "import_dialog.source.compound_unsupported",
                    "Compound structure not yet supported.",
                )
            )

        self._update_selection_label()
        self._emit_source()

    def _set_empty_state(self) -> None:
        self._empty_label.show()
        self._empty_label.setText(
            self._tr(
                "import_dialog.source.no_selection",
                "Data source.",
            )
        )
        self._selection_widget.hide()
        self._preview_placeholder.hide()

    def _on_pick_clicked(self) -> None:
        if self._definition is None:
            return

        title = self._pick_button.text()
        structure = self._definition.source_structure

        # Builds the accepted formats filter
        formats = " ".join(f"*.{fmt}" for fmt in self._definition.accepted_formats)
        filter_str = f"Supported formats ({formats})" if formats else "All files (*)"

        if structure == SourceStructure.FILE:
            path, _ = QFileDialog.getOpenFileName(self, title, "", filter_str)
            self._selected_paths = (Path(path),) if path else ()
        elif structure == SourceStructure.FILES:
            paths, _ = QFileDialog.getOpenFileNames(self, title, "", filter_str)
            self._selected_paths = tuple(Path(p) for p in paths)
        elif structure == SourceStructure.DIRECTORY:
            path = QFileDialog.getExistingDirectory(self, title, "")
            self._selected_paths = (Path(path),) if path else ()

        self._update_selection_label()
        self._emit_source()

    def _update_selection_label(self) -> None:
        if not self._selected_paths:
            self._selection_label.setText(
                self._tr("import_dialog.source.nothing_selected", "No item selected.")
            )
            return

        if self._definition and self._definition.source_structure == SourceStructure.FILES:
            count = len(self._selected_paths)
            self._selection_label.setText(
                self._tr(
                    "import_dialog.source.files_selected",
                    "{count} file(s) selected.",
                    count=count,
                )
            )
        else:
            self._selection_label.setText(str(self._selected_paths[0]))

    def _emit_source(self) -> None:
        if self._definition is None or not self._selected_paths:
            self.source_changed.emit(None)
            return

        source = ImportSource(
            origin=ImportOrigin.FROM_FILE,
            structure=self._definition.source_structure,
            paths=self._selected_paths,
        )
        self.source_changed.emit(source)

    def _tr(self, key: str, source: str, **params: object) -> str:
        if self._tr_service is None:
            try:
                return source.format(**params) if params else source
            except (KeyError, IndexError, ValueError):
                return source
        return self._tr_service.tr(key, source, **params)

    def retranslate_ui(self) -> None:
        """Updates texts without losing the current selection."""
        self._empty_label.setText(
            self._tr(
                "import_dialog.source.no_selection",
                "Select a category and subcategory to choose the data source.",
            )
        )

        if self._definition is None:
            self._selection_label.setText(
                self._tr("import_dialog.source.nothing_selected", "No item selected.")
            )
            return

        self._preview_placeholder.setText(
            self._tr(
                "import_dialog.source.preview_unavailable", "Preview not available in this version."
            )
        )

        if self._definition.source_structure == SourceStructure.FILE:
            self._pick_button.setText(
                self._tr("import_dialog.source.pick_file", "Choose file...")
            )
        elif self._definition.source_structure == SourceStructure.FILES:
            self._pick_button.setText(
                self._tr("import_dialog.source.pick_files", "Choose files...")
            )
        elif self._definition.source_structure == SourceStructure.DIRECTORY:
            self._pick_button.setText(
                self._tr("import_dialog.source.pick_directory", "Choose folder...")
            )
        else:  # SourceStructure.COMPOUND
            self._pick_button.setText(
                self._tr("import_dialog.source.pick_compound", "Select compound origin...")
            )
            self._preview_placeholder.setText(
                self._tr(
                    "import_dialog.source.compound_unsupported",
                    "Compound structure not yet supported.",
                )
            )

        self._update_selection_label()
