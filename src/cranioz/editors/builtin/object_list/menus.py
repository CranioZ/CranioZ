"""Menu definitions and the shared menu action provider for the object list."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from cranioz.editors.builtin.object_list.context_menu import (
    CONTEXT_ACTIONS_BY_ID,
    ObjectContextAction,
)
from cranioz.editors.builtin.object_list.model import (
    ObjectListSortMode,
)
from cranioz.ui.menus import MenuActionNotFoundError, MenuActionState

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


class ObjectListMenuActionProvider:
    """Expose object-list state and actions to the shared menu presentation."""

    def __init__(self, host: ObjectListMenuHost) -> None:
        self._host = host

    def state(self, action_id: str) -> MenuActionState:
        mode = SORT_MODE_BY_ACTION_ID.get(action_id)
        if mode is not None:
            return MenuActionState(checked=self._host.sort_mode() is mode)
        context_action = CONTEXT_ACTIONS_BY_ID.get(action_id)
        if context_action is not None:
            return self._host.context_action_state(context_action)
        raise MenuActionNotFoundError(action_id)

    def invoke(self, action_id: str) -> None:
        mode = SORT_MODE_BY_ACTION_ID.get(action_id)
        if mode is not None:
            self._host.set_sort_mode(mode)
            return
        context_action = CONTEXT_ACTIONS_BY_ID.get(action_id)
        if context_action is not None:
            self._host.invoke_context_action(context_action)
            return
        raise MenuActionNotFoundError(action_id)
