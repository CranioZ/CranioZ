"""Shared declarative menu system.

The package separates menu definitions and composition from Qt
presentation. Action state and execution are supplied through an
injected adapter so the menu system does not own application behavior.
"""

from cranioz.ui.menus.base.actions import (
    MenuActionError,
    MenuActionNotFoundError,
    MenuActionProvider,
    MenuActionState,
    MenuDynamicItemProvider,
    MenuSubmenuStateProvider,
)
from cranioz.ui.menus.base.composer import (
    ComposedMenu,
    MenuComposer,
    MenuCompositionError,
)
from cranioz.ui.menus.base.definition import (
    MenuContribution,
    MenuDef,
    MenuDefinitionError,
    MenuItemDef,
    MenuItemKind,
)
from cranioz.ui.menus.base.presentation import QtMenuPresenter
from cranioz.ui.menus.base.registry import (
    MenuConflictError,
    MenuNotFoundError,
    MenuRegistrationError,
    MenuRegistry,
)

__all__ = [
    "ComposedMenu",
    "MenuActionError",
    "MenuActionNotFoundError",
    "MenuActionProvider",
    "MenuActionState",
    "MenuComposer",
    "MenuCompositionError",
    "MenuConflictError",
    "MenuContribution",
    "MenuDef",
    "MenuDefinitionError",
    "MenuDynamicItemProvider",
    "MenuItemDef",
    "MenuItemKind",
    "MenuNotFoundError",
    "MenuRegistrationError",
    "MenuRegistry",
    "MenuSubmenuStateProvider",
    "QtMenuPresenter",
]
