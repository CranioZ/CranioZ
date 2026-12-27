"""Shared model for the object list: roles, columns, enums and row data."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from PySide6.QtCore import Qt

from cranioz.ui.menus.base.definition import MenuDef, MenuItemDef, MenuItemKind

_OBJECT_ID_ROLE = int(Qt.ItemDataRole.UserRole)
_VISIBILITY_ROLE = _OBJECT_ID_ROLE + 1
_COLOR_ROLE = _OBJECT_ID_ROLE + 2
_LOCKED_ROLE = _OBJECT_ID_ROLE + 3
_OPACITY_ROLE = _OBJECT_ID_ROLE + 4
_TAGS_ROLE = _OBJECT_ID_ROLE + 5

_VISIBILITY_COLUMN = 1
_COLOR_COLUMN = 2
_LOCK_COLUMN = 3
_OPACITY_COLUMN = 4
_TAGS_COLUMN = 5

_PROPERTY_COLUMN_COUNT = 6
_FULL_PROPERTY_COLUMNS_MIN_WIDTH = 560

_PROPERTY_CONTAINERS = (
    "properties",
    "display_properties",
    "presentation",
    "display",
    "metadata",
)

_DEFAULT_COLOR_TOKENS = (
    "interactive_default",
    "interactive_hover",
    "feedback_information",
    "feedback_warning",
    "text_secondary",
)

_ACTION_GLYPHS = {
    "object_list_expand_all": "⌄",
    "object_list_collapse_all": "⌃",
    "object_list_focus": "◎",
    "object_list_import": "⇩",
    "object_list_more": "⋮",
}

_MORE_MENU_ID = "object_list.more"
_SORT_MENU_ID = "object_list.sort"
_SORT_RADIO_GROUP = "object_list.sort"

MORE_MENU = MenuDef(
    id=_MORE_MENU_ID,
    items=(
        MenuItemDef(
            id="object_list.sort",
            kind=MenuItemKind.SUBMENU,
            label_key="object_list.menu.sort",
            label_source="Sort",
            icon_id="object_list_sort",
            target_menu_id=_SORT_MENU_ID,
        ),
    ),
)

SORT_ACTIONS = {
    "object_list.sort.alphabetical": "alphabetical",
    "object_list.sort.newest_first": "newest_first",
    "object_list.sort.oldest_first": "oldest_first",
}

SORT_MENU = MenuDef(
    id=_SORT_MENU_ID,
    items=(
        MenuItemDef(
            id="object_list.sort.alphabetical",
            kind=MenuItemKind.RADIO,
            label_key="object_list.menu.sort_alphabetical",
            label_source="Alphabetical",
            icon_id="object_list_sort_alpha",
            action_id="object_list.sort.alphabetical",
            radio_group=_SORT_RADIO_GROUP,
            order=10,
        ),
        MenuItemDef(
            id="object_list.sort.newest_first",
            kind=MenuItemKind.RADIO,
            label_key="object_list.menu.sort_newest_first",
            label_source="Newest first",
            icon_id="object_list_sort_newest",
            action_id="object_list.sort.newest_first",
            radio_group=_SORT_RADIO_GROUP,
            order=20,
        ),
        MenuItemDef(
            id="object_list.sort.oldest_first",
            kind=MenuItemKind.RADIO,
            label_key="object_list.menu.sort_oldest_first",
            label_source="Oldest first",
            icon_id="object_list_sort_oldest",
            action_id="object_list.sort.oldest_first",
            radio_group=_SORT_RADIO_GROUP,
            order=30,
        ),
    ),
)


class ObjectListSortMode(StrEnum):
    """Ordering applied to objects within each type group."""

    ALPHABETICAL = "alphabetical"
    NEWEST_FIRST = "newest_first"
    OLDEST_FIRST = "oldest_first"


@dataclass(frozen=True)
class ObjectDisplayProperties:
    visible: bool
    color: str
    manipulation_locked: bool
    opacity: float
    tags: tuple[str, ...]


@dataclass(frozen=True)
class ObjectRow:
    object_id: str
    display_name: str
    kind_key: str
    kind_label: str
    scene_index: int
    created_at: datetime | None
    properties: ObjectDisplayProperties
    parent_id: str | None = None
