"""Menu definitions and the shared menu action provider for the object list."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from cranioz.editors.builtin.object_list.context_menu import (
    CONTEXT_ACTIONS_BY_ID,
    OBJECT_TAG_CREATE_ACTION_ID,
    OBJECT_TAG_TOGGLE_ACTION_PREFIX,
    OBJECT_TAGS_SUBMENU_ID,
    ObjectContextAction,
)
from cranioz.editors.builtin.object_list.model import (
    ObjectListSortMode,
)
from cranioz.ui.menus.base.actions import (
    MenuActionNotFoundError,
    MenuActionState,
)
from cranioz.ui.menus.base.definition import (
    MenuItemDef,
    MenuItemKind,
)

SORT_MODE_BY_ACTION_ID = {
    "object_list.sort.alphabetical": ObjectListSortMode.ALPHABETICAL,
    "object_list.sort.newest_first": ObjectListSortMode.NEWEST_FIRST,
    "object_list.sort.oldest_first": ObjectListSortMode.OLDEST_FIRST,
}


@runtime_checkable
class ObjectListMenuHost(Protocol):
    """Host surface consumed by ObjectListMenuActionProvider."""

    def sort_mode(self) -> ObjectListSortMode: ...

    def set_sort_mode(self, mode: ObjectListSortMode) -> None: ...

    def context_action_state(self, action: ObjectContextAction) -> MenuActionState: ...

    def invoke_context_action(self, action: ObjectContextAction) -> None: ...

    def selected_object_tags(self) -> tuple[str, ...]: ...

    def tag_action_state(self, tag: str) -> MenuActionState: ...

    def invoke_tag_action(self, tag: str) -> None: ...


class ObjectListMenuActionProvider:
    """Expose object-list state and actions to the shared menu presentation."""

    def __init__(self, host: ObjectListMenuHost) -> None:
        self._host = host

    def state(self, action_id: str) -> MenuActionState:
        mode = SORT_MODE_BY_ACTION_ID.get(action_id)
        if mode is not None:
            return MenuActionState(checked=self._host.sort_mode() is mode)
        if action_id.startswith(OBJECT_TAG_TOGGLE_ACTION_PREFIX):
            tag = action_id.removeprefix(OBJECT_TAG_TOGGLE_ACTION_PREFIX)
            return self._host.tag_action_state(tag)
        context_action = CONTEXT_ACTIONS_BY_ID.get(action_id)
        if context_action is not None:
            return self._host.context_action_state(context_action)
        raise MenuActionNotFoundError(action_id)

    def invoke(self, action_id: str) -> None:
        mode = SORT_MODE_BY_ACTION_ID.get(action_id)
        if mode is not None:
            self._host.set_sort_mode(mode)
            return
        if action_id.startswith(OBJECT_TAG_TOGGLE_ACTION_PREFIX):
            tag = action_id.removeprefix(OBJECT_TAG_TOGGLE_ACTION_PREFIX)
            self._host.invoke_tag_action(tag)
            return
        context_action = CONTEXT_ACTIONS_BY_ID.get(action_id)
        if context_action is not None:
            self._host.invoke_context_action(context_action)
            return
        raise MenuActionNotFoundError(action_id)

    def submenu_state(self, submenu_item_id: str) -> MenuActionState:
        """Expose contextual availability for the tags submenu."""
        if submenu_item_id == OBJECT_TAGS_SUBMENU_ID:
            create_state = self.state(OBJECT_TAG_CREATE_ACTION_ID)
            return MenuActionState(
                enabled=create_state.enabled,
                visible=create_state.visible,
            )
        return MenuActionState()

    def dynamic_items(self, submenu_item_id: str) -> tuple[MenuItemDef, ...]:
        """Build the dynamic separator and tag entries for the tags submenu."""
        if submenu_item_id != OBJECT_TAGS_SUBMENU_ID:
            return ()
        tags = self._host.selected_object_tags()
        if not tags:
            return ()
        items: list[MenuItemDef] = [
            MenuItemDef(
                id="object_list.context.separator.tags",
                kind=MenuItemKind.SEPARATOR,
                order=0,
            )
        ]
        for index, tag in enumerate(tags, start=1):
            action_id = f"{OBJECT_TAG_TOGGLE_ACTION_PREFIX}{tag}"
            items.append(
                MenuItemDef(
                    id=f"object_list.object.tags.item.{index}",
                    kind=MenuItemKind.CHECKABLE,
                    label_key="object_list.menu.tag_item",
                    label_source=tag,
                    action_id=action_id,
                    order=index * 10,
                )
            )
        return tuple(items)
