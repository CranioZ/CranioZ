"""Registry lifecycle and deterministic composition tests."""

from __future__ import annotations

import pytest

from cranioz.ui.menus.base.composer import MenuComposer, MenuCompositionError
from cranioz.ui.menus.base.definition import (
    MenuContribution,
    MenuDef,
    MenuItemDef,
    MenuItemKind,
)
from cranioz.ui.menus.base.registry import (
    MenuConflictError,
    MenuRegistrationError,
    MenuRegistry,
)


def _action(
    item_id: str,
    *,
    group: str | None = None,
    order: int = 0,
) -> MenuItemDef:
    return MenuItemDef(
        id=item_id,
        kind=MenuItemKind.ACTION,
        label_key=f"menu.{item_id}",
        label_source=item_id,
        action_id=f"action.{item_id}",
        group=group,
        order=order,
    )


def test_identical_registration_is_idempotent_and_conflicts_are_rejected() -> None:
    registry = MenuRegistry()
    menu = MenuDef(id="menu.file", items=(_action("new"),))
    registry.register_menu(menu)
    registry.register_menu(menu)

    conflicting = MenuDef(id="menu.file", items=(_action("open"),))
    with pytest.raises(MenuConflictError):
        registry.register_menu(conflicting)

    contribution = MenuContribution(
        contribution_id="contribution.file",
        target_menu_id="menu.file",
        items=(_action("export"),),
    )
    registry.register_contribution(contribution)
    registry.register_contribution(contribution)

    conflicting_contribution = MenuContribution(
        contribution_id="contribution.file",
        target_menu_id="menu.file",
        items=(_action("import_file"),),
    )
    with pytest.raises(MenuConflictError):
        registry.register_contribution(conflicting_contribution)


def test_contribution_requires_existing_target() -> None:
    registry = MenuRegistry()

    with pytest.raises(MenuRegistrationError, match="unknown menu"):
        registry.register_contribution(
            MenuContribution(
                contribution_id="contribution.orphan",
                target_menu_id="menu.missing",
            )
        )


def test_menu_with_contributions_cannot_be_removed() -> None:
    registry = MenuRegistry()
    registry.register_menu(MenuDef(id="menu.file"))
    registry.register_contribution(
        MenuContribution(
            contribution_id="contribution.file",
            target_menu_id="menu.file",
        )
    )

    with pytest.raises(MenuRegistrationError, match="still target"):
        registry.unregister_menu("menu.file")

    registry.unregister_contribution("contribution.file")
    registry.unregister_menu("menu.file")
    assert registry.menus() == ()


def test_composition_has_stable_group_and_item_order() -> None:
    registry = MenuRegistry()
    registry.register_menu(
        MenuDef(
            id="menu.main",
            items=(
                _action("view_base", group="view", order=10),
                _action("edit_base", group="edit", order=20),
            ),
        )
    )
    registry.register_contribution(
        MenuContribution(
            contribution_id="contribution.tools_properties",
            target_menu_id="menu.main",
            group="tools_properties",
            order=0,
            items=(
                _action("tools_base", order=0),
                _action("tools_later", order=5),
            ),
        )
    )
    registry.register_contribution(
        MenuContribution(
            contribution_id="contribution.view",
            target_menu_id="menu.main",
            group="view",
            order=1,
            items=(_action("view_added", order=15),),
        )
    )

    composed = MenuComposer(registry).compose("menu.main")

    assert tuple(item.id for item in composed.items) == (
        "view_base",
        "view_added",
        "edit_base",
        "tools_base",
        "tools_later",
    )


def test_priority_breaks_equal_contribution_order() -> None:
    registry = MenuRegistry()
    registry.register_menu(MenuDef(id="menu.main"))
    registry.register_contribution(
        MenuContribution(
            contribution_id="contribution.low",
            target_menu_id="menu.main",
            order=10,
            priority=1,
            items=(_action("low"),),
        )
    )
    registry.register_contribution(
        MenuContribution(
            contribution_id="contribution.high",
            target_menu_id="menu.main",
            order=10,
            priority=10,
            items=(_action("high"),),
        )
    )

    composed = MenuComposer(registry).compose("menu.main")

    assert tuple(item.id for item in composed.items) == ("high", "low")


def test_duplicate_composed_item_ids_are_rejected() -> None:
    registry = MenuRegistry()
    registry.register_menu(MenuDef(id="menu.main", items=(_action("duplicate"),)))
    registry.register_contribution(
        MenuContribution(
            contribution_id="contribution.duplicate",
            target_menu_id="menu.main",
            items=(_action("duplicate"),),
        )
    )

    with pytest.raises(MenuCompositionError, match="duplicate item identifiers"):
        MenuComposer(registry).compose("menu.main")


def test_unknown_and_cyclic_submenu_references_are_rejected() -> None:
    registry = MenuRegistry()
    registry.register_menu(
        MenuDef(
            id="menu.a",
            items=(
                MenuItemDef(
                    id="item.to_b",
                    kind=MenuItemKind.SUBMENU,
                    label_key="menu.b",
                    label_source="B",
                    target_menu_id="menu.b",
                ),
            ),
        )
    )
    registry.register_menu(
        MenuDef(
            id="menu.b",
            items=(
                MenuItemDef(
                    id="item.to_a",
                    kind=MenuItemKind.SUBMENU,
                    label_key="menu.a",
                    label_source="A",
                    target_menu_id="menu.a",
                ),
            ),
        )
    )

    with pytest.raises(MenuCompositionError, match="cyclic"):
        MenuComposer(registry).compose("menu.a")

    registry.unregister_menu("menu.a")
    registry.register_menu(
        MenuDef(
            id="menu.a",
            items=(
                MenuItemDef(
                    id="item.missing",
                    kind=MenuItemKind.SUBMENU,
                    label_key="menu.missing",
                    label_source="Missing",
                    target_menu_id="menu.missing",
                ),
            ),
        )
    )
    with pytest.raises(MenuCompositionError, match="unknown menu"):
        MenuComposer(registry).compose("menu.a")
