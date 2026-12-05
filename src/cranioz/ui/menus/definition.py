"""Immutable menu definitions, independent of Qt widgets."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field
from enum import StrEnum


class MenuItemKind(StrEnum):
    """Semantic behavior of a menu item."""

    ACTION = "action"
    CHECKABLE = "checkable"
    RADIO = "radio"
    SEPARATOR = "separator"
    SECTION = "section"
    SUBMENU = "submenu"


_ACTION_KINDS = frozenset(
    {
        MenuItemKind.ACTION,
        MenuItemKind.CHECKABLE,
        MenuItemKind.RADIO,
    }
)
_LABELED_KINDS = frozenset(
    {
        MenuItemKind.ACTION,
        MenuItemKind.CHECKABLE,
        MenuItemKind.RADIO,
        MenuItemKind.SECTION,
        MenuItemKind.SUBMENU,
    }
)


class MenuDefinitionError(ValueError):
    """Raised when a declarative menu definition is structurally invalid."""


def _require_identifier(value: str, field_name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise MenuDefinitionError(f"{field_name} must be a non-empty string")


def _validate_label(item: MenuItemDef) -> None:
    if item.kind not in _LABELED_KINDS:
        return
    _require_identifier(item.label_key, "label_key")
    _require_identifier(item.label_source, "label_source")


def _validate_action_fields(item: MenuItemDef) -> None:
    if item.kind in _ACTION_KINDS:
        _require_identifier(item.action_id or "", f"item {item.id!r} action_id")
        if item.children:
            raise MenuDefinitionError(f"action item {item.id!r} cannot have children")
        if item.target_menu_id is not None:
            raise MenuDefinitionError(f"action item {item.id!r} cannot reference a menu")
    elif item.action_id is not None:
        raise MenuDefinitionError(f"non-action item {item.id!r} cannot have action_id")

    if item.kind is MenuItemKind.RADIO:
        _require_identifier(item.radio_group or "", f"item {item.id!r} radio_group")
    elif item.radio_group is not None:
        raise MenuDefinitionError(f"item {item.id!r} is not radio but has radio_group")


def _validate_item(item: MenuItemDef) -> None:
    _require_identifier(item.id, "id")
    if not isinstance(item.kind, MenuItemKind):
        raise MenuDefinitionError(f"item {item.id!r} has an invalid kind")
    if not isinstance(item.order, int) or isinstance(item.order, bool):
        raise MenuDefinitionError(f"item {item.id!r} order must be an integer")

    _validate_label(item)
    _validate_action_fields(item)

    if item.kind is MenuItemKind.SUBMENU:
        has_children = bool(item.children)
        has_reference = item.target_menu_id is not None
        if has_children == has_reference:
            raise MenuDefinitionError(
                f"submenu {item.id!r} must define exactly one of children or target_menu_id"
            )
    elif item.children:
        raise MenuDefinitionError(f"item {item.id!r} is not a submenu but has children")

    for child in item.children:
        _validate_item(child)


def _walk_items(items: tuple[MenuItemDef, ...]) -> Iterator[MenuItemDef]:
    for item in items:
        yield item
        yield from _walk_items(item.children)


def _validate_unique_item_ids(items: tuple[MenuItemDef, ...]) -> None:
    seen: set[str] = set()
    for item in _walk_items(items):
        if item.id in seen:
            raise MenuDefinitionError(f"duplicate menu item id: {item.id!r}")
        seen.add(item.id)


@dataclass(frozen=True)
class MenuItemDef:
    """Declarative description of one menu item."""

    id: str
    kind: MenuItemKind
    label_key: str = ""
    label_source: str = ""
    icon_id: str | None = None
    action_id: str | None = None
    children: tuple[MenuItemDef, ...] = ()
    group: str | None = None
    order: int = 0
    target_menu_id: str | None = None
    radio_group: str | None = None

    def __post_init__(self) -> None:
        _validate_item(self)


@dataclass(frozen=True)
class MenuDef:
    """Declarative definition of a menu."""

    id: str
    items: tuple[MenuItemDef, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        _require_identifier(self.id, "menu id")
        for item in self.items:
            _validate_item(item)
        _validate_unique_item_ids(self.items)


@dataclass(frozen=True)
class MenuContribution:
    """Content contributed to an existing menu by a component or module."""

    contribution_id: str
    target_menu_id: str
    items: tuple[MenuItemDef, ...] = field(default_factory=tuple)
    group: str | None = None
    order: int = 0
    priority: int = 0

    def __post_init__(self) -> None:
        _require_identifier(self.contribution_id, "contribution_id")
        _require_identifier(self.target_menu_id, "target_menu_id")
        if not isinstance(self.order, int) or isinstance(self.order, bool):
            raise MenuDefinitionError("contribution order must be an integer")
        if not isinstance(self.priority, int) or isinstance(self.priority, bool):
            raise MenuDefinitionError("contribution priority must be an integer")
        for item in self.items:
            _validate_item(item)
        _validate_unique_item_ids(self.items)
