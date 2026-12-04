"""Shared card-based selection dialog composition."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Generic, TypeVar

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QIcon, QKeyEvent, QMouseEvent
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QSizePolicy,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from cranioz.infrastructure.i18n import tr
from cranioz.ui.dialogs.base.base_dialog import BaseDialog
from cranioz.ui.icons.provider import IconProvider
from cranioz.ui.icons.state import IconState
from cranioz.ui.widgets.advanced.search_field import SearchField

TRequest = TypeVar("TRequest")

_NO_MATCHES_KEY = "dialogs.selection.no_matches"
_SHOW_SEARCH_KEY = "dialogs.selection.search.show"
_HIDE_SEARCH_KEY = "dialogs.selection.search.hide"
_DEFAULT_NO_MATCHES = "No items match the current search."
_DEFAULT_SHOW_SEARCH = "Show search"
_DEFAULT_HIDE_SEARCH = "Hide search"


@dataclass(frozen=True)
class ItemDescriptor:
    """Presentation metadata for one selectable item."""

    item_id: str
    title: str
    description: str = ""
    group: str = ""
    tags: tuple[str, ...] = ()
    enabled: bool = True
    reason: str = ""


class SelectionCard(QFrame):
    """Selectable card used by card-based selection dialogs."""

    clicked = Signal(str)
    double_clicked = Signal(str)

    def __init__(
        self,
        descriptor: ItemDescriptor,
        parent: QWidget | None = None,
        *,
        compact: bool = False,
        emphasize_group: bool = False,
        show_description: bool = True,
    ) -> None:
        super().__init__(parent)
        self._descriptor = descriptor
        self._selected = False

        self.setObjectName(f"cranioz.dialog.selection.card.{descriptor.item_id}")
        self.setProperty("class", "selection_card")
        self.setProperty("item_id", descriptor.item_id)
        self.setProperty("selected", False)
        self.setProperty("disabled", not descriptor.enabled)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setFocusPolicy(
            Qt.FocusPolicy.StrongFocus if descriptor.enabled else Qt.FocusPolicy.NoFocus
        )
        self.setCursor(
            Qt.CursorShape.PointingHandCursor
            if descriptor.enabled
            else Qt.CursorShape.ForbiddenCursor
        )
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.setMinimumSize(190, 64 if compact else 112)
        self.setMaximumHeight(88 if compact else 180)
        self.setAccessibleName(descriptor.title)
        self.setAccessibleDescription(descriptor.reason or descriptor.description)
        if descriptor.reason:
            self.setToolTip(descriptor.reason)
        elif descriptor.description:
            self.setToolTip(descriptor.description)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 6 if compact else 10, 12, 6 if compact else 10)
        layout.setSpacing(2 if compact else 4)

        self._group_label = QLabel(descriptor.group, self)
        self._group_label.setObjectName("cranioz.dialog.selection.card.group")
        self._group_label.setProperty("role", "title" if emphasize_group else "caption")
        self._group_label.setWordWrap(True)
        self._group_label.setVisible(bool(descriptor.group))

        self._title_label = QLabel(descriptor.title, self)
        self._title_label.setObjectName("cranioz.dialog.selection.card.title")
        self._title_label.setProperty("role", "subtitle" if emphasize_group else "title")
        self._title_label.setWordWrap(True)

        self._description_label = QLabel(descriptor.description, self)
        self._description_label.setObjectName("cranioz.dialog.selection.card.description")
        self._description_label.setProperty("role", "subtitle")
        self._description_label.setWordWrap(True)
        self._description_label.setVisible(bool(descriptor.description) and show_description)

        layout.addWidget(self._group_label)
        layout.addWidget(self._title_label)
        layout.addWidget(self._description_label)
        layout.addStretch(1)

    @property
    def item_id(self) -> str:
        return self._descriptor.item_id

    @property
    def descriptor(self) -> ItemDescriptor:
        return self._descriptor

    def is_selected(self) -> bool:
        return self._selected

    def set_selected(self, selected: bool) -> None:
        if not self._descriptor.enabled:
            selected = False
        if self._selected == selected:
            return
        self._selected = selected
        self.setProperty("selected", selected)
        self._refresh_style()

    def set_group_text(self, text: str) -> None:
        self._group_label.setText(text)
        self._group_label.setVisible(bool(text))

    def set_title_text(self, text: str) -> None:
        self._title_label.setText(text)
        self.setAccessibleName(text)

    def _refresh_style(self) -> None:
        style = self.style()
        style.unpolish(self)
        style.polish(self)
        self.update()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if self._descriptor.enabled and event.button() == Qt.MouseButton.LeftButton:
            self.setFocus(Qt.FocusReason.MouseFocusReason)
            self.clicked.emit(self._descriptor.item_id)
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if self._descriptor.enabled and event.button() == Qt.MouseButton.LeftButton:
            self.double_clicked.emit(self._descriptor.item_id)
            event.accept()
            return
        super().mouseDoubleClickEvent(event)

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802
        if self._descriptor.enabled and event.key() in (
            Qt.Key.Key_Space,
            Qt.Key.Key_Return,
            Qt.Key.Key_Enter,
        ):
            self.clicked.emit(self._descriptor.item_id)
            if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                self.double_clicked.emit(self._descriptor.item_id)
            event.accept()
            return
        super().keyPressEvent(event)


class SelectionDialogBase(BaseDialog[TRequest], Generic[TRequest]):
    """Shared card-grid dialog with an initially collapsed search field."""

    def __init__(  # noqa: PLR0915
        self,
        title: str,
        *,
        dialog_name: str,
        items: Iterable[ItemDescriptor],
        primary_action: str,
        icon_provider: IconProvider,
        allow_multiple: bool = False,
        context_text: str | None = None,
        notice: str | None = None,
        empty_message: str,
        search_placeholder: str,
        title_key: str,
        primary_action_key: str,
        empty_message_key: str,
        search_placeholder_key: str,
        required_message: str,
        required_message_key: str,
        list_accessible_name: str,
        list_accessible_name_key: str,
        context_key: str | None = None,
        notice_key: str | None = None,
        show_search_text: str = _DEFAULT_SHOW_SEARCH,
        show_search_key: str = _SHOW_SEARCH_KEY,
        hide_search_text: str = _DEFAULT_HIDE_SEARCH,
        hide_search_key: str = _HIDE_SEARCH_KEY,
        no_matches_message: str = _DEFAULT_NO_MATCHES,
        no_matches_key: str = _NO_MATCHES_KEY,
        translation_params: Mapping[str, object] | None = None,
        compact_cards: bool = False,
        emphasize_card_group: bool = False,
        show_card_description: bool = True,
        search_at_top: bool = False,
        show_required_message: bool = True,
        parent: QWidget | None = None,
        window_icon: QIcon | None = None,
    ) -> None:
        super().__init__(title, parent=parent, window_icon=window_icon)
        self.setObjectName(f"cranioz.dialog.{dialog_name}")

        self._items = tuple(items)
        self._validate_items()
        self._allow_multiple = allow_multiple
        self._dialog_name = dialog_name
        self._title_source = title
        self._title_key = title_key
        self._primary_source = primary_action
        self._primary_key = primary_action_key
        self._context_source = context_text
        self._context_key_override = context_key
        self._notice_source = notice
        self._notice_key_override = notice_key
        self._empty_source = empty_message
        self._empty_key = empty_message_key
        self._search_source = search_placeholder
        self._search_key = search_placeholder_key
        self._required_source = required_message
        self._required_key = required_message_key
        self._list_accessible_source = list_accessible_name
        self._list_accessible_key = list_accessible_name_key
        self._show_search_source = show_search_text
        self._show_search_key = show_search_key
        self._hide_search_source = hide_search_text
        self._hide_search_key = hide_search_key
        self._no_matches_source = no_matches_message
        self._no_matches_key = no_matches_key
        self._translation_params = dict(translation_params or {})
        self._compact_cards = compact_cards
        self._emphasize_card_group = emphasize_card_group
        self._show_card_description = show_card_description
        self._search_at_top = search_at_top
        self._show_required_message = show_required_message
        self._descriptors_by_id = {item.item_id: item for item in self._items}
        self._cards_by_id: dict[str, SelectionCard] = {}

        content = QWidget(self)
        content.setObjectName(f"cranioz.dialog.{dialog_name}.content")
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(8)

        self._context_label = QLabel(content)
        self._context_label.setObjectName(f"cranioz.dialog.{dialog_name}.context")
        self._context_label.setProperty("role", "subtitle")
        self._context_label.setWordWrap(True)
        self._context_label.setVisible(bool(context_text))

        self._notice_label = QLabel(content)
        self._notice_label.setObjectName(f"cranioz.dialog.{dialog_name}.notice")
        self._notice_label.setProperty("class", "feedback_warning")
        self._notice_label.setWordWrap(True)
        self._notice_label.setVisible(bool(notice))

        self._scroll_area = QScrollArea(content)
        self._scroll_area.setObjectName(f"cranioz.dialog.{dialog_name}.scroll")
        self._scroll_area.setWidgetResizable(True)
        self._scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        self._scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll_area.setMinimumHeight(150)

        card_container = QWidget(self._scroll_area)
        card_container.setObjectName(f"cranioz.dialog.{dialog_name}.cards")
        self._card_layout = QGridLayout(card_container)
        self._card_layout.setContentsMargins(0, 0, 0, 0)
        self._card_layout.setHorizontalSpacing(8)
        self._card_layout.setVerticalSpacing(8)
        self._card_layout.setColumnStretch(0, 1)
        self._card_layout.setColumnStretch(1, 1)
        self._scroll_area.setWidget(card_container)

        self._empty_label = QLabel(content)
        self._empty_label.setObjectName(f"cranioz.dialog.{dialog_name}.empty")
        self._empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._empty_label.setWordWrap(True)
        self._empty_label.setMinimumHeight(150)

        self._search_row = QHBoxLayout()
        self._search_row.setContentsMargins(0, 0, 0, 0)
        self._search_row.setSpacing(4)

        self._search_toggle = QToolButton(content)
        self._search_toggle.setObjectName(f"cranioz.dialog.{dialog_name}.search_toggle")
        self._search_toggle.setAutoRaise(True)
        self._search_toggle.setCheckable(True)
        self._search_toggle.setCursor(Qt.CursorShape.PointingHandCursor)
        self._search_toggle.setIcon(icon_provider.icon("search", state=IconState.DEFAULT))
        if self._search_toggle.icon().isNull():
            self._search_toggle.setText(icon_provider.text_glyph("search") or "?")
        self._search_toggle.toggled.connect(self._set_search_visible)

        self._search = SearchField(
            icon_provider,
            parent=content,
            show_search_button=False,
        )
        self._search.setObjectName(f"cranioz.dialog.{dialog_name}.search")
        self._search.text_changed.connect(self._apply_filter)
        self._search.setVisible(False)

        self._search_row.addWidget(self._search_toggle)
        self._search_row.addWidget(self._search, 1)
        self._search_row.setAlignment(
            self._search_toggle,
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
        )
        self._search_row.setStretch(1, 0)

        content_layout.addWidget(self._context_label)
        content_layout.addWidget(self._notice_label)
        if self._search_at_top:
            content_layout.addLayout(self._search_row)
        content_layout.addWidget(self._scroll_area, 1)
        content_layout.addWidget(self._empty_label, 1)
        if not self._search_at_top:
            content_layout.addLayout(self._search_row)
        self.set_content(content)

        self.add_cancel_action()
        self.set_primary_action(primary_action, enabled=False)
        self._populate_cards()
        self.resize(700, 340)
        self.retranslate_ui()

    def is_multiple_selection(self) -> bool:
        return self._allow_multiple

    def selected_item_ids(self) -> tuple[str, ...]:
        selected = {item_id for item_id, card in self._cards_by_id.items() if card.is_selected()}
        return tuple(
            descriptor.item_id
            for descriptor in self._items
            if descriptor.item_id in selected and descriptor.enabled
        )

    def selection_card(self, item_id: str) -> SelectionCard:
        return self._cards_by_id[item_id]

    # ----- Translation ----------------------------------------------

    def retranslate_ui(self) -> None:
        super().retranslate_ui()
        params = self._translation_params
        title = tr(self._title_key, self._title_source, **params)
        primary_action = tr(self._primary_key, self._primary_source, **params)
        search_placeholder = tr(self._search_key, self._search_source, **params)

        self.setWindowTitle(title)
        self.setAccessibleName(title)
        self._context_label.setText(
            tr(self._context_key(), self._context_source, **params) if self._context_source else ""
        )
        self._notice_label.setText(
            tr(self._notice_key(), self._notice_source, **params) if self._notice_source else ""
        )
        self._search.set_placeholder_text(search_placeholder)
        self._scroll_area.setAccessibleName(
            tr(self._list_accessible_key, self._list_accessible_source, **params)
        )
        self.set_primary_action(primary_action, enabled=False)
        self._update_search_toggle_text()
        self._apply_filter(self._search.text())

    def _context_key(self) -> str:
        if self._context_key_override is not None:
            return self._context_key_override
        return f"cranioz.dialog.{self._dialog_name}.context"

    def _notice_key(self) -> str:
        if self._notice_key_override is not None:
            return self._notice_key_override
        return f"cranioz.dialog.{self._dialog_name}.notice"

    # ----- Items and filtering --------------------------------------

    def _validate_items(self) -> None:
        seen: set[str] = set()
        for descriptor in self._items:
            if not descriptor.item_id:
                raise ValueError("item_id must not be empty")
            if not descriptor.title:
                raise ValueError(f"title must not be empty for item_id {descriptor.item_id!r}")
            if descriptor.item_id in seen:
                raise ValueError(f"item_id must be unique: {descriptor.item_id!r}")
            seen.add(descriptor.item_id)

    def _populate_cards(self) -> None:
        for index, descriptor in enumerate(self._items):
            card = SelectionCard(
                descriptor,
                self._scroll_area.widget(),
                compact=self._compact_cards,
                emphasize_group=self._emphasize_card_group,
                show_description=self._show_card_description,
            )
            card.clicked.connect(self._on_card_clicked)
            card.double_clicked.connect(self._on_card_double_clicked)
            self._cards_by_id[descriptor.item_id] = card
            self._card_layout.addWidget(card, index // 2, index % 2)
        self._card_layout.setRowStretch((len(self._items) + 1) // 2, 1)

    def _on_card_clicked(self, item_id: str) -> None:
        card = self._cards_by_id[item_id]
        if not card.descriptor.enabled:
            return
        if self._allow_multiple:
            card.set_selected(not card.is_selected())
        else:
            for other in self._cards_by_id.values():
                other.set_selected(other is card)
        self._update_primary_state()

    def _on_card_double_clicked(self, item_id: str) -> None:
        if not self._allow_multiple and self._cards_by_id[item_id].is_selected():
            self._on_primary_clicked()

    def _apply_filter(self, text: str) -> None:
        terms = tuple(term for term in text.casefold().split() if term)
        visible_count = 0
        selectable_count = 0

        for descriptor in self._items:
            card = self._cards_by_id[descriptor.item_id]
            matches = self._matches(descriptor, terms)
            card.setVisible(matches)
            if not matches:
                card.set_selected(False)
                continue
            visible_count += 1
            if descriptor.enabled:
                selectable_count += 1

        has_query = bool(terms)
        self._scroll_area.setVisible(visible_count > 0)
        self._empty_label.setVisible(visible_count == 0)
        if visible_count == 0:
            key = self._no_matches_key if has_query else self._empty_key
            source = self._no_matches_source if has_query else self._empty_source
            self._empty_label.setText(tr(key, source, **self._translation_params))
        else:
            self._empty_label.clear()

        self._scroll_area.setAccessibleDescription(
            self._empty_label.text() if visible_count == 0 else ""
        )
        self._update_primary_state(selectable_count)

    @staticmethod
    def _matches(descriptor: ItemDescriptor, terms: tuple[str, ...]) -> bool:
        fields = (
            descriptor.title,
            descriptor.description,
            descriptor.group,
            *descriptor.tags,
        )
        haystack = " ".join(fields).casefold()
        return all(term in haystack for term in terms)

    def _set_search_visible(self, visible: bool) -> None:
        if not visible:
            self._search.clear()
        self._search.setVisible(visible)
        self._search_row.setStretch(1, 1 if visible else 0)
        self._update_search_toggle_text()
        if visible:
            self._search.focus_input()

    def _update_search_toggle_text(self) -> None:
        key = self._hide_search_key if self._search.isVisible() else self._show_search_key
        source = self._hide_search_source if self._search.isVisible() else self._show_search_source
        text = tr(key, source, **self._translation_params)
        self._search_toggle.setToolTip(text)
        self._search_toggle.setAccessibleName(text)

    # ----- Selection and result -------------------------------------

    def _update_primary_state(self, selectable_count: int | None = None) -> None:
        if self._primary_button is None:
            return
        if self.selected_item_ids():
            self.set_primary_action_enabled(True)
            return
        if selectable_count is None:
            selectable_count = sum(
                1
                for descriptor in self._items
                if descriptor.enabled and not self._cards_by_id[descriptor.item_id].isHidden()
            )
        if selectable_count == 0:
            self.set_primary_action_enabled(False)
            return
        reason = tr(
            self._required_key,
            self._required_source,
            **self._translation_params,
        )
        self.set_primary_action_enabled(
            False,
            reason,
            show_reason=self._show_required_message,
        )

    def _build_request(self) -> TRequest | None:
        item_ids = self.selected_item_ids()
        if not item_ids:
            return None
        return self._request_from_selection(item_ids)

    def _request_from_selection(self, item_ids: tuple[str, ...]) -> TRequest | None:
        return None
