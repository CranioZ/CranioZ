"""Reusable dialog for selecting one or more stable item identifiers."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QWidget

from cranioz.ui.dialogs.base.selection_dialog_base import (
    ItemDescriptor,
    SelectionDialogBase,
)
from cranioz.ui.icons.provider import IconProvider

_TITLE_KEY = "dialogs.item_selection.title"
_PRIMARY_KEY = "dialogs.item_selection.primary"
_SEARCH_KEY = "dialogs.item_selection.search"
_EMPTY_KEY = "dialogs.item_selection.empty"
_REQUIRED_KEY = "dialogs.item_selection.required"
_LIST_KEY = "dialogs.item_selection.list"
_SHOW_SEARCH_KEY = "dialogs.item_selection.search.show"
_HIDE_SEARCH_KEY = "dialogs.item_selection.search.hide"

_DEFAULT_PRIMARY = "Add"
_DEFAULT_EMPTY_MESSAGE = "No items are available."
_DEFAULT_SEARCH_PLACEHOLDER = "Search items"
_DEFAULT_REQUIRED_MESSAGE = "Select an item."
_DEFAULT_LIST_ACCESSIBLE_NAME = "Items"


@dataclass(frozen=True)
class ItemSelectionRequest:
    """Immutable result containing selected item identifiers."""

    item_ids: tuple[str, ...]


class ItemSelectionDialog(SelectionDialogBase[ItemSelectionRequest]):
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
        required_message: str = _DEFAULT_REQUIRED_MESSAGE,
        required_message_key: str = _REQUIRED_KEY,
        list_accessible_name: str = _DEFAULT_LIST_ACCESSIBLE_NAME,
        list_accessible_name_key: str = _LIST_KEY,
        show_search_text: str = "Show search",
        show_search_key: str = _SHOW_SEARCH_KEY,
        hide_search_text: str = "Hide search",
        hide_search_key: str = _HIDE_SEARCH_KEY,
        parent: QWidget | None = None,
        window_icon: QIcon | None = None,
    ) -> None:
        super().__init__(
            title,
            dialog_name="item_selection",
            items=items,
            primary_action=primary_action,
            icon_provider=icon_provider,
            allow_multiple=allow_multiple,
            empty_message=(_DEFAULT_EMPTY_MESSAGE if empty_message is None else empty_message),
            search_placeholder=(
                _DEFAULT_SEARCH_PLACEHOLDER if search_placeholder is None else search_placeholder
            ),
            title_key=title_key,
            primary_action_key=primary_action_key,
            empty_message_key=empty_message_key,
            search_placeholder_key=search_placeholder_key,
            required_message=required_message,
            required_message_key=required_message_key,
            list_accessible_name=list_accessible_name,
            list_accessible_name_key=list_accessible_name_key,
            show_search_text=show_search_text,
            show_search_key=show_search_key,
            hide_search_text=hide_search_text,
            hide_search_key=hide_search_key,
            parent=parent,
            window_icon=window_icon,
        )

    def _request_from_selection(
        self,
        item_ids: tuple[str, ...],
    ) -> ItemSelectionRequest | None:
        if not item_ids:
            return None
        return ItemSelectionRequest(item_ids=item_ids)
