"""Import origin selector."""

from __future__ import annotations

from typing import Final

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QStandardItemModel
from PySide6.QtWidgets import QComboBox, QWidget

from cranioz.application.importing.contracts import ImportOrigin
from cranioz.infrastructure.i18n.translation_service import TranslationService

# Origins implemented in this version. Everything else is shown disabled.
_ENABLED_ORIGINS: Final[frozenset[ImportOrigin]] = frozenset({ImportOrigin.FROM_FILE})


def _is_origin_enabled(origin: ImportOrigin) -> bool:
    """Returns whether the given origin is implemented in this version."""
    return origin in _ENABLED_ORIGINS


class ImportOriginSelector(QComboBox):
    """Combo box for selecting the source of the data to be imported."""

    origin_selected = Signal(object)  # Emits ImportOrigin | None

    def __init__(
        self,
        translation_service: TranslationService | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._tr_service = translation_service
        self._updating = False
        self._setup_ui()
        self.currentIndexChanged.connect(self._on_index_changed)

    def _setup_ui(self) -> None:
        self.setPlaceholderText(self._tr("import_dialog.validation.select_origin", "Selecione..."))

        # Adds items based on the ImportOrigin Enum.
        # Only origins accepted by _is_origin_enabled are enabled in this version.
        model = self.model()
        for origin in ImportOrigin:
            label = self._tr(f"import_dialog.sources.{origin.value}", origin.value.title())
            self.addItem(label, origin)

            if not _is_origin_enabled(origin):
                # Disables unimplemented items
                index = self.count() - 1
                if isinstance(model, QStandardItemModel):
                    item = model.item(index)
                    if item is not None:
                        item.setEnabled(False)
                self.setItemData(
                    index,
                    self._tr(
                        "import_dialog.sources.project.unavailable",
                        "Disponível em versão futura",
                    ),
                    Qt.ItemDataRole.ToolTipRole,
                )

    def _on_index_changed(self, index: int) -> None:
        if self._updating:
            return
        if index < 0:
            self.origin_selected.emit(None)
            return
        origin = self.itemData(index)
        self.origin_selected.emit(origin)

    def reset(self) -> None:
        """Resets the selection to the initial (empty) state."""
        self._updating = True
        self.setCurrentIndex(-1)
        self._updating = False
        self.origin_selected.emit(None)

    def _tr(self, key: str, source: str) -> str:
        if self._tr_service is None:
            return source
        return self._tr_service.tr(key, source)

    def retranslate_ui(self) -> None:
        current_data = self.currentData()
        self._updating = True
        self.clear()
        self._setup_ui()

        if current_data is not None:
            index = self.findData(current_data)
            if index >= 0:
                self.setCurrentIndex(index)
        self._updating = False
