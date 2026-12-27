"""Contract tests for declarative menu definitions."""

from __future__ import annotations

import dataclasses

import pytest

from cranioz.ui.menus.base.definition import (
    MenuContribution,
    MenuDef,
    MenuDefinitionError,
    MenuItemDef,
    MenuItemKind,
)


def _action(item_id: str = "item.new", *, action_id: str = "action.new") -> MenuItemDef:
    return MenuItemDef(
        id=item_id,
        kind=MenuItemKind.ACTION,
        label_key=f"menu.{item_id}",
        label_source="New",
        action_id=action_id,
    )


def test_definitions_are_immutable() -> None:
    item = _action()
    menu = MenuDef(id="menu.file", items=(item,))

    with pytest.raises(dataclasses.FrozenInstanceError):
        item.icon_id = "new"  # type: ignore[misc]

    assert menu.items == (item,)


def test_action_requires_action_id() -> None:
    with pytest.raises(MenuDefinitionError, match="action_id"):
        MenuItemDef(
            id="item.new",
            kind=MenuItemKind.ACTION,
            label_key="menu.new",
            label_source="New",
        )


def test_radio_requires_radio_group() -> None:
    with pytest.raises(MenuDefinitionError, match="radio_group"):
        MenuItemDef(
            id="item.radio",
            kind=MenuItemKind.RADIO,
            label_key="menu.radio",
            label_source="Radio",
            action_id="action.radio",
        )


def test_submenu_requires_exactly_one_content_source() -> None:
    with pytest.raises(MenuDefinitionError, match="exactly one"):
        MenuItemDef(
            id="item.submenu",
            kind=MenuItemKind.SUBMENU,
            label_key="menu.submenu",
            label_source="More",
        )

    with pytest.raises(MenuDefinitionError, match="exactly one"):
        MenuItemDef(
            id="item.submenu",
            kind=MenuItemKind.SUBMENU,
            label_key="menu.submenu",
            label_source="More",
            children=(_action(),),
            target_menu_id="menu.more",
        )


def test_duplicate_item_ids_are_rejected_across_nested_items() -> None:
    duplicate = _action("item.duplicate", action_id="action.other")
    submenu = MenuItemDef(
        id="item.more",
        kind=MenuItemKind.SUBMENU,
        label_key="menu.more",
        label_source="More",
        children=(duplicate,),
    )

    with pytest.raises(MenuDefinitionError, match="duplicate menu item id"):
        MenuDef(
            id="menu.file",
            items=(_action(), submenu, duplicate),
        )


def test_contribution_validates_identity_and_target() -> None:
    with pytest.raises(MenuDefinitionError, match="contribution_id"):
        MenuContribution(
            contribution_id="",
            target_menu_id="menu.file",
        )

    with pytest.raises(MenuDefinitionError, match="target_menu_id"):
        MenuContribution(
            contribution_id="contribution.test",
            target_menu_id="",
        )
