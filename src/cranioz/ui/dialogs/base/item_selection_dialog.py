"""Reusable dialog for selecting one or more stable item identifiers."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QAbstractItemView,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QVBoxLayout,
    QWidget,
)

from cranioz.infrastructure.i18n import tr
from cranioz.ui.dialogs.base.base_dialog import BaseDialog
from cranioz.ui.icons.provider import IconProvider
from cranioz.ui.widgets.advanced.search_field import SearchField

_TITLE_KEY = "dialogs.item_selection.title"
_PRIMARY_KEY = "dialogs.item_selection.primary"
_SEARCH_KEY = "dialogs.item_selection.search"
_EMPTY_KEY = "dialogs.item_selection.empty"
_NO_MATCHES_KEY = "dialogs.item_selection.no_matches"
_SINGLE_REQUIRED_KEY = "dialogs.item_selection.required.single"
_MULTIPLE_REQUIRED_KEY = "dialogs.item_selection.required.multiple"
_LIST_KEY = "dialogs.item_selection.list"

_DEFAULT_EMPTY_MESSAGE = "No items are available."
_DEFAULT_SEARCH_PLACEHOLDER = "Search items"


@dataclass(frozen=True)
class ItemDescriptor:
    """Presentation metadata for one selectable item."""

    item_id: str
    title: str
    description: str = ""
    tags: tuple[str, ...] = ()
    enabled: bool = True
    reason: str = ""


@dataclass(frozen=True)
class ItemSelectionRequest:
    """Immutable result containing selected item identifiers."""

    item_ids: tuple[str, ...]


class ItemSelectionDialog(BaseDialog[ItemSelectionRequest]):
    """Select one or more items from a supplied, ordered collection.

    The dialog only filters presentation data. Callers remain responsible for
    resolving the returned identifiers and validating them against current
    application state.
    """

    def __init__(
        self,
        title: str,
        *,
        items: Iterable[ItemDescriptor],
        primary_action: str,
        icon_provider: IconProvider,
        allow_multiple: bool = False,
        empty_message: str | None = None,
        search_placeholder: str | None = None,
        title_key: str = _TITLE_KEY,
        primary_action_key: str = _PRIMARY_KEY,
        empty_message_key: str = _EMPTY_KEY,
        search_placeholder_key: str = _SEARCH_KEY,
        parent: QWidget | None = None,
        window_icon: QIcon | None = None,
    ) -> None:
        super().__init__(title, parent=parent, window_icon=window_icon)
        self.setObjectName("cranioz.dialog.item_selection")

        self._items = tuple(items)
        self._validate_items()
        self._allow_multiple = allow_multiple

        self._title_source = title
        self._title_key = title_key
        self._primary_source = primary_action
        self._primary_key = primary_action_key
        self._empty_source = _DEFAULT_EMPTY_MESSAGE if empty_message is None else empty_message
        self._empty_key = empty_message_key
        self._search_source = (
            _DEFAULT_SEARCH_PLACEHOLDER if search_placeholder is None else search_placeholder
        )
        self._search_key = search_placeholder_key

        content = QWidget(self)
        content.setObjectName("cranioz.dialog.item_selection.content")
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(8)

        self._search = SearchField(icon_provider, parent=content)
        self._search.setObjectName("cranioz.dialog.item_selection.search")
        self._search.text_changed.connect(self._apply_filter)

        self._list = QListWidget(content)
        self._list.setObjectName("cranioz.dialog.item_selection.list")
        self._list.setSelectionMode(
            QAbstractItemView.SelectionMode.ExtendedSelection
            if allow_multiple
            else QAbstractItemView.SelectionMode.SingleSelection
        )
        self._list.setUniformItemSizes(False)
        self._list.setWordWrap(True)
        self._list.setMinimumHeight(180)
        self._list.itemSelectionChanged.connect(self._update_primary_state)

        self._empty_label = QLabel(content)
        self._empty_label.setObjectName("cranioz.dialog.item_selection.empty")
        self._empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._empty_label.setWordWrap(True)
        self._empty_label.setMinimumHeight(180)

        content_layout.addWidget(self._search)
        content_layout.addWidget(self._list, 1)
        content_layout.addWidget(self._empty_label, 1)
        self.set_content(content)

        self.add_cancel_action()
        self.set_primary_action(primary_action, enabled=False)
        self._populate_items()
        self.retranslate_ui()

    # ----- Public result --------------------------------------------

    def is_multiple_selection(self) -> bool:
        return self._allow_multiple

    # ----- Translation ----------------------------------------------

    def retranslate_ui(self) -> None:
        super().retranslate_ui()
        title = tr(self._title_key, self._title_source)
        primary_action = tr(self._primary_key, self._primary_source)
        search_placeholder = tr(self._search_key, self._search_source)

        self.setWindowTitle(title)
        self.setAccessibleName(title)
        self._list.setAccessibleName(tr(_LIST_KEY, "Items"))
        self._search.set_placeholder_text(search_placeholder)
        self.set_primary_action(primary_action, enabled=False)
        self._apply_filter(self._search.text())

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

    def _populate_items(self) -> None:
        for descriptor in self._items:
            display_text = descriptor.title
            if descriptor.description:
                display_text = f"{descriptor.title}\n{descriptor.description}"

            item = QListWidgetItem(display_text, self._list)
            item.setData(Qt.ItemDataRole.UserRole, descriptor.item_id)
            item.setData(Qt.ItemDataRole.AccessibleTextRole, display_text)
            if not descriptor.enabled:
                flags = item.flags() & ~Qt.ItemFlag.ItemIsSelectable
                flags &= ~Qt.ItemFlag.ItemIsEnabled
                item.setFlags(flags)
                item.setToolTip(descriptor.reason)
            elif descriptor.description:
                item.setToolTip(descriptor.description)

    def _apply_filter(self, text: str) -> None:
        terms = tuple(term for term in text.casefold().split() if term)
        visible_count = 0
        selectable_count = 0
        descriptors = {descriptor.item_id: descriptor for descriptor in self._items}

        for index in range(self._list.count()):
            item = self._list.item(index)
            item_id = item.data(Qt.ItemDataRole.UserRole)
            descriptor = descriptors.get(item_id)
            if descriptor is None:
                item.setHidden(True)
                item.setSelected(False)
                continue

            matches = self._matches(descriptor, terms)
            item.setHidden(not matches)
            if not matches:
                item.setSelected(False)
                continue
            visible_count += 1
            if descriptor.enabled:
                selectable_count += 1

        has_query = bool(terms)
        self._list.setVisible(visible_count > 0)
        self._empty_label.setVisible(visible_count == 0)
        if visible_count == 0:
            if has_query:
                empty_text = tr(
                    _NO_MATCHES_KEY,
                    "No items match the current search.",
                )
            else:
                empty_text = tr(self._empty_key, self._empty_source)
            self._empty_label.setText(empty_text)

        self._list.setAccessibleDescription(self._empty_label.text() if visible_count == 0 else "")
        self._update_primary_state(selectable_count)

    @staticmethod
    def _matches(descriptor: ItemDescriptor, terms: tuple[str, ...]) -> bool:
        fields = (descriptor.title, descriptor.description, *descriptor.tags)
        haystack = " ".join(fields).casefold()
        return all(term in haystack for term in terms)

    # ----- Selection and result -------------------------------------

    def _selected_ids(self) -> tuple[str, ...]:
        selected = {
            item.data(Qt.ItemDataRole.UserRole)
            for item in self._list.selectedItems()
            if not item.isHidden()
        }
        return tuple(
            descriptor.item_id
            for descriptor in self._items
            if descriptor.item_id in selected and descriptor.enabled
        )

    def _update_primary_state(self, selectable_count: int | None = None) -> None:
        if self._primary_button is None:
            return
        if self._selected_ids():
            self.set_primary_action_enabled(True)
            return
        if selectable_count is None:
            selectable_count = sum(
                1
                for index in range(self._list.count())
                if not self._list.item(index).isHidden()
                and bool(self._list.item(index).flags() & Qt.ItemFlag.ItemIsSelectable)
            )
        if selectable_count == 0:
            self.set_primary_action_enabled(False)
            return

        key = _MULTIPLE_REQUIRED_KEY if self._allow_multiple else _SINGLE_REQUIRED_KEY
        source = "Select at least one item." if self._allow_multiple else "Select an item."
        self.set_primary_action_enabled(False, tr(key, source))

    def _build_request(self) -> ItemSelectionRequest | None:
        item_ids = self._selected_ids()
        if not item_ids:
            return None
        return ItemSelectionRequest(item_ids=item_ids)
