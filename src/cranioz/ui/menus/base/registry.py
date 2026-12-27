"""Registry and lifecycle for menu definitions and contributions."""

from __future__ import annotations

from cranioz.ui.menus.base.definition import MenuContribution, MenuDef


class MenuRegistrationError(ValueError):
    """Raised when menu registration would create an invalid lifecycle state."""


class MenuConflictError(MenuRegistrationError):
    """Raised when an identifier is registered with different content."""


class MenuNotFoundError(KeyError):
    """Raised when a requested menu does not exist."""


class MenuRegistry:
    """Stores menu definitions and their contributions.

    Registering identical content under an existing identifier is
    idempotent. Registering different content under that identifier raises
    ``MenuConflictError`` instead of silently overriding it.
    """

    def __init__(self) -> None:
        self._menus: dict[str, MenuDef] = {}
        self._contributions: dict[str, MenuContribution] = {}

    def register_menu(self, menu: MenuDef) -> None:
        current = self._menus.get(menu.id)
        if current is None:
            self._menus[menu.id] = menu
            return
        if current != menu:
            raise MenuConflictError(f"menu already registered with different content: {menu.id}")

    def unregister_menu(self, menu_id: str) -> None:
        """Remove a menu.

        Removal is a no-op for an unknown menu. A menu with registered
        contributions cannot be removed until those contributions are
        explicitly unregistered.
        """
        if menu_id not in self._menus:
            return
        dependents = tuple(
            contribution.contribution_id
            for contribution in self._contributions.values()
            if contribution.target_menu_id == menu_id
        )
        if dependents:
            joined = ", ".join(dependents)
            raise MenuRegistrationError(
                f"cannot unregister menu {menu_id!r}; contributions still target it: {joined}"
            )
        del self._menus[menu_id]

    def menu(self, menu_id: str) -> MenuDef:
        try:
            return self._menus[menu_id]
        except KeyError as exc:
            raise MenuNotFoundError(f"menu not registered: {menu_id}") from exc

    def menus(self) -> tuple[MenuDef, ...]:
        return tuple(self._menus.values())

    def register_contribution(self, contribution: MenuContribution) -> None:
        if contribution.target_menu_id not in self._menus:
            raise MenuRegistrationError(
                f"contribution {contribution.contribution_id!r} targets unknown menu "
                f"{contribution.target_menu_id!r}"
            )

        current = self._contributions.get(contribution.contribution_id)
        if current is None:
            self._contributions[contribution.contribution_id] = contribution
            return
        if current != contribution:
            raise MenuConflictError(
                "menu contribution already registered with different content: "
                f"{contribution.contribution_id}"
            )

    def unregister_contribution(self, contribution_id: str) -> None:
        """Remove a contribution. Removal is a no-op when the ID is unknown."""
        self._contributions.pop(contribution_id, None)

    def contribution(self, contribution_id: str) -> MenuContribution:
        try:
            return self._contributions[contribution_id]
        except KeyError as exc:
            raise KeyError(f"menu contribution not registered: {contribution_id}") from exc

    def contributions_for(self, menu_id: str) -> tuple[MenuContribution, ...]:
        return tuple(
            contribution
            for contribution in self._contributions.values()
            if contribution.target_menu_id == menu_id
        )
