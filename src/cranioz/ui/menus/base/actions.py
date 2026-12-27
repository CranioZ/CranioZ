"""Integration boundary between menus and the application action system."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable

from cranioz.ui.menus.base.definition import MenuItemDef


class MenuActionError(Exception):
    """Base error for action resolution and invocation through menus."""


class MenuActionNotFoundError(MenuActionError, KeyError):
    """Raised when an action identifier cannot be resolved."""


@dataclass(frozen=True)
class MenuActionState:
    """Presentation state resolved from the authoritative action system."""

    enabled: bool = True
    visible: bool = True
    checked: bool = False
    shortcut: str | None = None
    label: str | None = None

    def __post_init__(self) -> None:
        if self.shortcut == "":
            raise ValueError("shortcut must be None or a non-empty string")
        if self.label == "":
            raise ValueError("label must be None or a non-empty string")


@runtime_checkable
class MenuActionProvider(Protocol):
    """Adapter used by the menu presentation layer.

    The implementation belongs to the application's Action/Command
    infrastructure. Menus only render the supplied state and forward
    activation; they never execute Commands or mutate domain state.
    """

    def state(self, action_id: str) -> MenuActionState:
        """Return the current state for ``action_id``."""
        ...

    def invoke(self, action_id: str) -> None:
        """Ask the action system to invoke ``action_id``."""
        ...


@runtime_checkable
class MenuDynamicItemProvider(Protocol):
    """Optional adapter supplying items resolved when a submenu opens.

    Dynamic items are appended after the submenu's declared children and
    rebuilt every time the submenu is shown. They must use the same
    declarative contract as static items.
    """

    def dynamic_items(self, submenu_item_id: str) -> tuple[MenuItemDef, ...]:
        """Return the dynamic children for ``submenu_item_id``."""
        ...


@runtime_checkable
class MenuSubmenuStateProvider(Protocol):
    """Optional adapter resolving state for submenu rows.

    Submenus have no ``action_id`` in the declarative model, so providers
    that need contextual availability for a submenu expose it explicitly.
    """

    def submenu_state(self, submenu_item_id: str) -> MenuActionState:
        """Return presentation state for the submenu ``submenu_item_id``."""
        ...
