"""Declarative context menu for objects in the object list."""

from __future__ import annotations

from dataclasses import dataclass

from cranioz.ui.menus.base.definition import MenuDef, MenuItemDef, MenuItemKind

OBJECT_CONTEXT_MENU_ID = "object_list.context"
OBJECT_TAGS_SUBMENU_ID = "object_list.object.tags"
OBJECT_TAG_CREATE_ACTION_ID = "object_list.object.tags.create"
OBJECT_TAG_TOGGLE_ACTION_PREFIX = "object_list.object.tags.toggle:"


@dataclass(frozen=True)
class ObjectContextAction:
    """Metadata for a contextual object action.

    ``requires_selection`` declares whether the action operates on the
    selected object. Actions that do not require a selection (for example,
    ``paste``) remain enabled when the context menu is opened over empty
    space.

    ``allows_multiple`` declares whether the action applies to every
    selected object. Actions that need a single object (for example,
    dialogs or single-object clipboard payloads) are enabled only when
    exactly one object is selected.
    """

    action_id: str
    label_key: str
    label_source: str
    icon_id: str
    shortcut: str
    requires_selection: bool = True
    allows_multiple: bool = True


CONTEXT_ACTIONS: tuple[ObjectContextAction, ...] = (
    ObjectContextAction(
        action_id="object_list.object.import",
        label_key="object_list.menu.import",
        label_source="Import objects",
        icon_id="object_list_import",
        shortcut="Ctrl+I",
        requires_selection=False,
    ),
    ObjectContextAction(
        action_id="object_list.object.copy",
        label_key="object_list.menu.copy",
        label_source="Copy",
        icon_id="object_list_copy",
        shortcut="Ctrl+C",
        allows_multiple=False,
    ),
    ObjectContextAction(
        action_id="object_list.object.paste",
        label_key="object_list.menu.paste",
        label_source="Paste",
        icon_id="object_list_paste",
        shortcut="Ctrl+V",
        requires_selection=False,
    ),
    ObjectContextAction(
        action_id="object_list.object.duplicate",
        label_key="object_list.menu.duplicate",
        label_source="Duplicate",
        icon_id="object_list_duplicate",
        shortcut="Ctrl+D",
        allows_multiple=False,
    ),
    ObjectContextAction(
        action_id="object_list.object.rename",
        label_key="object_list.menu.rename",
        label_source="Rename",
        icon_id="object_list_rename",
        shortcut="Shift+F2",
        allows_multiple=False,
    ),
    ObjectContextAction(
        action_id="object_list.object.delete",
        label_key="object_list.menu.delete",
        label_source="Delete",
        icon_id="object_list_delete",
        shortcut="Del",
    ),
    ObjectContextAction(
        action_id="object_list.object.create_group",
        label_key="object_list.menu.create_group",
        label_source="Create group",
        icon_id="object_list_group",
        shortcut="Ctrl+G",
    ),
    ObjectContextAction(
        action_id="object_list.object.export",
        label_key="object_list.menu.export",
        label_source="Export",
        icon_id="object_list_export",
        shortcut="Ctrl+E",
        allows_multiple=False,
    ),
    ObjectContextAction(
        action_id="object_list.object.show_in_explorer",
        label_key="object_list.menu.show_in_explorer",
        label_source="Show in Explorer",
        icon_id="object_list_explorer",
        shortcut="F11",
        allows_multiple=False,
    ),
    ObjectContextAction(
        action_id="object_list.object.toggle_visibility",
        label_key="object_list.menu.show_hide",
        label_source="Show / Hide",
        icon_id="object_list_show_hide",
        shortcut="",
    ),
    ObjectContextAction(
        action_id="object_list.object.toggle_lock",
        label_key="object_list.menu.lock_unlock",
        label_source="Lock / Unlock",
        icon_id="object_list_lock_unlock",
        shortcut="",
    ),
    ObjectContextAction(
        action_id="object_list.object.boolean",
        label_key="object_list.menu.boolean_operations",
        label_source="Boolean operations",
        icon_id="object_list_boolean",
        shortcut="",
        allows_multiple=False,
    ),
    ObjectContextAction(
        action_id="object_list.object.material",
        label_key="object_list.menu.material",
        label_source="Material",
        icon_id="object_list_material",
        shortcut="",
        allows_multiple=False,
    ),
    ObjectContextAction(
        action_id="object_list.object.properties",
        label_key="object_list.menu.properties",
        label_source="Properties",
        icon_id="object_list_properties",
        shortcut="",
        allows_multiple=False,
    ),
    ObjectContextAction(
        action_id=OBJECT_TAG_CREATE_ACTION_ID,
        label_key="object_list.menu.tags_create",
        label_source="Create new tag",
        icon_id="object_list_tags",
        shortcut="",
        allows_multiple=False,
    ),
)

CONTEXT_ACTIONS_BY_ID = {action.action_id: action for action in CONTEXT_ACTIONS}


def _item(action: ObjectContextAction, order: int) -> MenuItemDef:
    return MenuItemDef(
        id=action.action_id,
        kind=MenuItemKind.ACTION,
        label_key=action.label_key,
        label_source=action.label_source,
        icon_id=action.icon_id,
        action_id=action.action_id,
        order=order,
    )


def _separator(item_id: str, order: int) -> MenuItemDef:
    return MenuItemDef(
        id=item_id,
        kind=MenuItemKind.SEPARATOR,
        order=order,
    )


OBJECT_CONTEXT_MENU = MenuDef(
    id=OBJECT_CONTEXT_MENU_ID,
    items=(
        _item(CONTEXT_ACTIONS[0], 10),
        _separator("object_list.context.separator.import", 20),
        _item(CONTEXT_ACTIONS[1], 30),
        _item(CONTEXT_ACTIONS[2], 40),
        _item(CONTEXT_ACTIONS[3], 50),
        _item(CONTEXT_ACTIONS[4], 60),
        _item(CONTEXT_ACTIONS[5], 70),
        _separator("object_list.context.separator.group", 80),
        _item(CONTEXT_ACTIONS[6], 90),
        _separator("object_list.context.separator.export", 100),
        _item(CONTEXT_ACTIONS[7], 110),
        _item(CONTEXT_ACTIONS[8], 120),
        _separator("object_list.context.separator.state", 130),
        _item(CONTEXT_ACTIONS[9], 140),
        _item(CONTEXT_ACTIONS[10], 150),
        _separator("object_list.context.separator.boolean", 160),
        _item(CONTEXT_ACTIONS[11], 170),
        _separator("object_list.context.separator.tags_before", 180),
        MenuItemDef(
            id=OBJECT_TAGS_SUBMENU_ID,
            kind=MenuItemKind.SUBMENU,
            label_key="object_list.menu.tags",
            label_source="Tags",
            icon_id="object_list_tags",
            children=(_item(CONTEXT_ACTIONS[14], 10),),
            order=190,
        ),
        _separator("object_list.context.separator.tags_after", 200),
        _item(CONTEXT_ACTIONS[12], 210),
        _item(CONTEXT_ACTIONS[13], 220),
    ),
)


__all__ = [
    "CONTEXT_ACTIONS",
    "CONTEXT_ACTIONS_BY_ID",
    "OBJECT_CONTEXT_MENU",
    "OBJECT_CONTEXT_MENU_ID",
    "OBJECT_TAGS_SUBMENU_ID",
    "OBJECT_TAG_CREATE_ACTION_ID",
    "OBJECT_TAG_TOGGLE_ACTION_PREFIX",
    "ObjectContextAction",
]
