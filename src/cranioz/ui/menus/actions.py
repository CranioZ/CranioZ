"""Integration boundary between menus and the application action system."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable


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
