"""Compatibility exports for the menu registry."""

from cranioz.ui.menus.base.registry import (
    MenuConflictError,
    MenuNotFoundError,
    MenuRegistrationError,
    MenuRegistry,
)

__all__ = [
    "MenuConflictError",
    "MenuNotFoundError",
    "MenuRegistrationError",
    "MenuRegistry",
]
