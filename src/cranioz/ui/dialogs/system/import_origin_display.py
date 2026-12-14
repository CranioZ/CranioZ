"""Origin selection display for the import dialog.

Shows the operational origins as selectable cards/links in the
``FONTE DOS DADOS`` panel. This replaces the former
``ImportOriginSelector`` (QComboBox) and provides a progressive
selection surface per ``architecture/import_objets/import_objects.md``
§4.2.
"""

from __future__ import annotations

from typing import Final

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from cranioz.application.importing.contracts import ImportOrigin
from cranioz.infrastructure.i18n.translation_service import TranslationService

# Origins implemented in this version. Everything else is shown disabled.
_ENABLED_ORIGINS: Final[frozenset[ImportOrigin]] = frozenset({ImportOrigin.FROM_FILE})


def _is_origin_enabled(origin: ImportOrigin) -> bool:
    """Returns whether the given origin is implemented in this version."""
    return origin in _ENABLED_ORIGINS


# Maps each ImportOrigin to its translation key in the import_dialog catalog.
# The catalog uses short segment names (e.g. "sources.file") not the enum
# value (e.g. "from_file").
_ORIGIN_LABEL_KEYS: Final[dict[ImportOrigin, str]] = {
    ImportOrigin.FROM_FILE: "import_dialog.sources.file",
    ImportOrigin.FROM_PROJECT: "import_dialog.sources.project",
    ImportOrigin.FROM_LIBRARY: "import_dialog.sources.library",
    ImportOrigin.ONLINE: "import_dialog.sources.online",
    ImportOrigin.GENERATED: "import_dialog.sources.generated",
}


class ImportOriginCard(QPushButton):
    """A single origin card displayed in the origin panel."""

    def __init__(
        self,
        origin: ImportOrigin,
        label: str,
        *,
        enabled: bool = False,
        tooltip: str | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._origin = origin
        self.setObjectName("cranioz.import_dialog.origin_card")
        self.setCheckable(True)
        self.setAutoExclusive(False)
        self.setText(label)
        self.setEnabled(enabled)
        if enabled:
            self.setCursor(Qt.CursorShape.PointingHandCursor)
        if tooltip:
            self.setToolTip(tooltip)
            self.setAccessibleDescription(tooltip)
        if not enabled:
            self.setProperty("disabled-origin", "true")


class ImportOriginDisplay(QFrame):
    """Space for displaying origin options in the ``FONTE DOS DADOS`` panel.

    Shows each operational origin as a clickable card. Origins not yet
    implemented are rendered disabled with a ``"Disponível em versão futura"``
    tooltip.
    """

    origin_selected = Signal(object)  # Emits ImportOrigin | None

    def __init__(
        self,
        translation_service: TranslationService | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._tr_service = translation_service
        self._selected_origin: ImportOrigin | None = None
        self._cards: dict[ImportOrigin, ImportOriginCard] = {}

        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setObjectName("cranioz.import_dialog.origin_panel")
        self.setProperty("class", "import_dialog_region")

        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(4)

        self._title_label = QLabel()
        self._title_label.setObjectName("cranioz.import_dialog.origin_title")
        self._title_label.setStyleSheet("font-weight: bold;")
        layout.addWidget(self._title_label)

        self._empty_label = QLabel()
        self._empty_label.setWordWrap(True)
        self._empty_label.setStyleSheet("color: palette(disabled-text); font-size: 13px;")
        self._empty_label.hide()
        layout.addWidget(self._empty_label)

        # Origin cards container
        self._cards_container = QWidget()
        self._cards_layout = QVBoxLayout(self._cards_container)
        self._cards_layout.setContentsMargins(0, 0, 0, 0)
        self._cards_layout.setSpacing(4)
        layout.addWidget(self._cards_container)

        layout.addStretch(1)

        self._build_origin_cards()
        self._set_empty_state()

    def _build_origin_cards(self) -> None:
        """Creates one card per ImportOrigin, enabled/disabled per version."""
        for origin in ImportOrigin:
            enabled = _is_origin_enabled(origin)
            label_key = _ORIGIN_LABEL_KEYS.get(origin, f"import_dialog.sources.{origin.value}")
            label = self._tr(label_key, origin.value.title())

            card = ImportOriginCard(origin, label, enabled=enabled)
            self._cards[origin] = card

            if not enabled:
                card.setToolTip(
                    self._tr(
                        "import_dialog.sources.unavailable",
                        "Available in future version",
                    )
                )
                card.setAccessibleDescription(
                    self._tr(
                        "import_dialog.sources.unavailable",
                        "Available in future version",
                    )
                )

            card.clicked.connect(lambda checked, o=origin: self._on_card_clicked(o))
            self._cards_layout.addWidget(card)

    def _set_empty_state(self) -> None:
        """Show empty state: no category/subcategory selected."""
        self._title_label.setText(
            self._tr(
                "import_dialog.origin.no_subcategory",
                "Select a subcategory to choose the data origin.",
            )
        )
        self._empty_label.setText(
            self._tr(
                "import_dialog.origin.no_subcategory_detail",
                "Choose a subcategory from the tree above to see available origins.",
            )
        )
        self._empty_label.show()
        self._cards_container.hide()

    def show_origins(self) -> None:
        """Show origin cards: subcategory selected, waiting for origin."""
        self._title_label.setText(
            self._tr(
                "import_dialog.origin.select_origin",
                "Choose where to import from:",
            )
        )
        self._empty_label.hide()
        self._cards_container.show()
        self._update_card_states()

    def _update_card_states(self) -> None:
        """Update checked state and styling for all origin cards."""
        for origin, card in self._cards.items():
            card.setChecked(origin == self._selected_origin)
            if _is_origin_enabled(origin):
                card.setProperty("selected-origin", "true" if card.isChecked() else "false")
                card.style().unpolish(card)
                card.style().polish(card)

    def _on_card_clicked(self, origin: ImportOrigin) -> None:
        if not _is_origin_enabled(origin):
            return
        if self._selected_origin == origin:
            # Clicking the same origin deselects it
            self._selected_origin = None
        else:
            self._selected_origin = origin
        self._update_card_states()
        self.origin_selected.emit(self._selected_origin)

    def set_selected_origin(self, origin: ImportOrigin | None) -> None:
        """Programmatically set the selected origin."""
        if self._selected_origin == origin:
            return
        self._selected_origin = origin
        self._update_card_states()

    def reset(self) -> None:
        """Resets to the initial empty state."""
        self._selected_origin = None
        self._set_empty_state()
        self.origin_selected.emit(None)

    def _tr(self, key: str, source: str, **params: object) -> str:
        if self._tr_service is None:
            try:
                return source.format(**params) if params else source
            except (KeyError, IndexError, ValueError):
                return source
        return self._tr_service.tr(key, source, **params)

    def retranslate_ui(self) -> None:
        """Update texts without losing the current selection."""
        if self._cards_container.isHidden():
            self._title_label.setText(
                self._tr(
                    "import_dialog.origin.no_subcategory",
                    "Select a subcategory to choose the data origin.",
                )
            )
            self._empty_label.setText(
                self._tr(
                    "import_dialog.origin.no_subcategory_detail",
                    "Choose a subcategory from the tree above to see available origins.",
                )
            )
            return

        self._title_label.setText(
            self._tr(
                "import_dialog.origin.select_origin",
                "Choose where to import from:",
            )
        )

        for origin, card in self._cards.items():
            enabled = _is_origin_enabled(origin)
            label_key = _ORIGIN_LABEL_KEYS.get(origin, f"import_dialog.sources.{origin.value}")
            card.setText(self._tr(label_key, origin.value.title()))
            if not enabled:
                card.setToolTip(
                    self._tr(
                        "import_dialog.sources.unavailable",
                        "Available in future version",
                    )
                )
                card.setAccessibleDescription(
                    self._tr(
                        "import_dialog.sources.unavailable",
                        "Available in future version",
                    )
                )

        self._update_card_states()
