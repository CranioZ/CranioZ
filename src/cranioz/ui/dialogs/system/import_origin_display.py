"""Origin selection display for the import dialog.

Shows operational origins as selectable cards in the ``FONTE DOS DADOS`` panel.
"""

from __future__ import annotations

from typing import Final

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QLabel, QPushButton, QVBoxLayout, QWidget

from cranioz.application.importing.contracts import ImportOrigin
from cranioz.infrastructure.i18n.translation_service import TranslationService

_ENABLED_ORIGINS: Final[frozenset[ImportOrigin]] = frozenset({ImportOrigin.FROM_FILE})


def _is_origin_enabled(origin: ImportOrigin) -> bool:
    return origin in _ENABLED_ORIGINS


_ORIGIN_LABEL_KEYS: Final[dict[ImportOrigin, str]] = {
    ImportOrigin.FROM_FILE: "import_dialog.sources.file",
    ImportOrigin.FROM_PROJECT: "import_dialog.sources.project",
    ImportOrigin.FROM_LIBRARY: "import_dialog.sources.library",
    ImportOrigin.ONLINE: "import_dialog.sources.online",
    ImportOrigin.GENERATED: "import_dialog.sources.generated",
}


class ImportOriginCard(QPushButton):
    """Selectable origin card."""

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
    """Displays origin options as clickable cards.

    Only origins present in ``allowed_origins`` are shown/enabled.
    """

    origin_selected = Signal(object)

    def __init__(
        self,
        translation_service: TranslationService | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._tr_service = translation_service
        self._selected_origin: ImportOrigin | None = None
        self._cards: dict[ImportOrigin, ImportOriginCard] = {}
        self._allowed_origins: frozenset[ImportOrigin] = frozenset()

        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setObjectName("cranioz.import_dialog.origin_panel")

        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(1)

        self._title_label = QLabel()
        self._title_label.setObjectName("cranioz.import_dialog.origin_title")
        layout.addWidget(self._title_label)

        self._cards_container = QWidget()
        self._cards_layout = QVBoxLayout(self._cards_container)
        self._cards_layout.setContentsMargins(2, 2, 2, 2)
        self._cards_layout.setSpacing(1)
        layout.addWidget(self._cards_container)

        layout.addStretch(1)

        self._build_origin_cards()
        self._set_empty_state()

    def _build_origin_cards(self) -> None:
        for origin in ImportOrigin:
            if self._allowed_origins and origin not in self._allowed_origins:
                continue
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

    def set_allowed_origins(self, origins: frozenset[ImportOrigin]) -> None:
        """Set the operational origins for the current subcategory.

        Cards not in this set are hidden; cards in the set but not yet
        implemented are shown disabled.
        """
        self._allowed_origins = origins
        self._rebuild_cards()

    def _rebuild_cards(self) -> None:
        # Remove existing cards from layout and clear the dict
        while self._cards_layout.count():
            item = self._cards_layout.takeAt(0)
            if item is None:
                continue
            widget = item.widget()
            if widget is not None:
                widget.setParent(None)
                widget.deleteLater()
        self._cards.clear()
        self._build_origin_cards()

    def _set_empty_state(self) -> None:
        self._title_label.setText(
            self._tr(
                "import_dialog.origin.title",
                "Fonte:",
            )
        )
        self._allowed_origins = frozenset()
        self._rebuild_cards()
        self._cards_container.hide()

    def show_origins(self, allowed_origins: frozenset[ImportOrigin]) -> None:
        """Show origin cards for the given operational origins.

        Only origins in ``allowed_origins`` are displayed; implemented ones
        are enabled, future ones disabled.
        """
        self._title_label.setText(
            self._tr(
                "import_dialog.origin.title",
                "Fonte:",
            )
        )
        self.set_allowed_origins(allowed_origins)
        self._cards_container.show()
        self._update_card_states()

    def _update_card_states(self) -> None:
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
            self._selected_origin = None
        else:
            self._selected_origin = origin
        self._update_card_states()
        self.origin_selected.emit(self._selected_origin)

    def set_selected_origin(self, origin: ImportOrigin | None) -> None:
        if self._selected_origin == origin:
            return
        self._selected_origin = origin
        self._update_card_states()

    def reset(self) -> None:
        self._selected_origin = None
        self._set_empty_state()
        self.origin_selected.emit(None)

    def _tr(self, key: str, source: str) -> str:
        if self._tr_service is None:
            return source
        return self._tr_service.tr(key, source)

    def retranslate_ui(self) -> None:
        if self._cards_container.isHidden():
            self._title_label.setText(
                self._tr(
                    "import_dialog.origin.title",
                    "Fonte:",
                )
            )
            return

        self._title_label.setText(
            self._tr(
                "import_dialog.origin.title",
                "Fonte:",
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
