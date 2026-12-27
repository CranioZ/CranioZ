"""Base building blocks for declarative menus."""

from cranioz.ui.menus.base.actions import (
    MenuActionError,
    MenuActionNotFoundError,
    MenuActionProvider,
    MenuActionState,
    MenuDynamicItemProvider,
    MenuSubmenuStateProvider,
)
from cranioz.ui.menus.base.composer import ComposedMenu, MenuComposer, MenuCompositionError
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
