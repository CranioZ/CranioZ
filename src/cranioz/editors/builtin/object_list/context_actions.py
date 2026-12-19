"""Handling of object context actions (state, labels, invocation)."""

from __future__ import annotations

import logging
import uuid
from collections.abc import Callable
from typing import TYPE_CHECKING

from PySide6.QtWidgets import QInputDialog, QMessageBox, QWidget

from cranioz.application.scene.commands.scene_commands import (
    DeleteObjectCommand,
    DuplicateObjectCommand,
    RenameObjectCommand,
    SetObjectLockCommand,
    SetObjectVisibilityCommand,
)
from cranioz.domain.scene.domain_object_store import DomainObjectStore
from cranioz.editors.builtin.object_list.context_menu import ObjectContextAction
from cranioz.editors.builtin.object_list.model import (
    _LOCK_COLUMN,
    _LOCKED_ROLE,
    _VISIBILITY_COLUMN,
    _VISIBILITY_ROLE,
)
from cranioz.ui.menus import MenuActionState

if TYPE_CHECKING:
    from cranioz.application.commands.dispatcher import CommandDispatcher

_logger = logging.getLogger(__name__)

_UNIMPLEMENTED_ACTIONS = {
    "object_list.object.copy",
    "object_list.object.paste",
    "object_list.object.export",
    "object_list.object.show_in_explorer",
    "object_list.object.create_group",
    "object_list.object.boolean",
}


class ObjectActionController:
    """Resolve state/labels and dispatch object context actions."""

    def __init__(
        self,
        *,
        parent: QWidget,
        command_dispatcher: CommandDispatcher | None,
        domain_object_store: DomainObjectStore | None,
        tr: Callable[..., str],
        selected_object_id: Callable[[], str | None],
        read_selected_flag: Callable[[int, int], bool | None],
        refresh: Callable[[], None],
        on_mutated: Callable[[], None] | None = None,
    ) -> None:
        self._parent = parent
        self._command_dispatcher = command_dispatcher
        self._domain_object_store = domain_object_store
        self._tr = tr
        self._selected_object_id = selected_object_id
        self._read_selected_flag = read_selected_flag
        self._refresh = refresh
        self._on_mutated = on_mutated

    def context_action_state(self, action: ObjectContextAction) -> MenuActionState:
        return MenuActionState(
            enabled=self._selected_object_id() is not None,
            shortcut=action.shortcut or None,
            label=self.context_action_label(action),
        )

    def context_action_label(self, action: ObjectContextAction) -> str:
        visibility = self._read_selected_flag(_VISIBILITY_COLUMN, _VISIBILITY_ROLE)
        if action.action_id == "object_list.object.toggle_visibility" and visibility is not None:
            if visibility:
                return self._tr("object_list.menu.hide", "Hide")
            return self._tr("object_list.menu.show", "Show")
        locked = self._read_selected_flag(_LOCK_COLUMN, _LOCKED_ROLE)
        if action.action_id == "object_list.object.toggle_lock" and locked is not None:
            if locked:
                return self._tr("object_list.menu.unlock", "Unlock")
            return self._tr("object_list.menu.lock", "Lock")
        return self._tr(action.label_key, action.label_source)

    def invoke_context_action(self, action: ObjectContextAction) -> None:
        object_id = self._selected_object_id()
        if object_id is None:
            return
        action_id = action.action_id
        if action_id in _UNIMPLEMENTED_ACTIONS:
            _logger.info(
                "Object Manager action requested: action_id=%s object_id=%s",
                action_id,
                object_id,
            )
            QMessageBox.information(
                self._parent,
                self.context_action_label(action),
                self._tr(
                    "object_list.menu.action_unavailable",
                    "This action is not available yet.",
                ),
            )
            return
        dispatcher = self._command_dispatcher
        store = self._domain_object_store
        if dispatcher is None or store is None:
            _logger.warning(
                "Object Manager cannot dispatch %s: dispatcher or store missing",
                action_id,
            )
            return
        _logger.info(
            "Object Manager action requested: action_id=%s object_id=%s",
            action_id,
            object_id,
        )
        try:
            mutated = self._dispatch_object_action(dispatcher, store, action, object_id)
        except Exception as exc:
            QMessageBox.critical(
                self._parent,
                self.context_action_label(action),
                self._tr(
                    "object_list.menu.action_failed",
                    "Action failed: {error}",
                ).format(error=str(exc)),
            )
            return
        self._refresh()
        if mutated and self._on_mutated is not None:
            self._on_mutated()

    def _dispatch_object_action(
        self,
        dispatcher: CommandDispatcher,
        store: DomainObjectStore,
        action: ObjectContextAction,
        object_id: str,
    ) -> bool:
        record = store.get_record(object_id)
        action_id = action.action_id
        mutated = False
        if action_id == "object_list.object.rename":
            new_name, ok = QInputDialog.getText(
                self._parent,
                self._tr("object_list.menu.rename", "Rename"),
                self._tr("object_list.menu.rename_new_name", "New name:"),
                text=record.display_name,
            )
            if ok and new_name.strip():
                dispatcher.dispatch(
                    RenameObjectCommand(
                        object_id=object_id,
                        old_display_name=record.display_name,
                        new_display_name=new_name.strip(),
                    )
                )
                mutated = True
        elif action_id == "object_list.object.toggle_visibility":
            dispatcher.dispatch(
                SetObjectVisibilityCommand(
                    object_id=object_id,
                    old_visible=record.visible,
                    new_visible=not record.visible,
                )
            )
            mutated = True
        elif action_id == "object_list.object.toggle_lock":
            dispatcher.dispatch(
                SetObjectLockCommand(
                    object_id=object_id,
                    old_locked=record.manipulation_locked,
                    new_locked=not record.manipulation_locked,
                )
            )
            mutated = True
        elif action_id == "object_list.object.delete":
            dispatcher.dispatch(DeleteObjectCommand(object_id=object_id))
            mutated = True
        elif action_id == "object_list.object.duplicate":
            default_name = (
                f"{record.display_name} (copy)"
                if record.display_name != object_id
                else f"{object_id} (copy)"
            )
            new_name, ok = QInputDialog.getText(
                self._parent,
                self._tr("object_list.menu.duplicate", "Duplicate"),
                self._tr("object_list.menu.duplicate_new_name", "New name:"),
                text=default_name,
            )
            if ok and new_name.strip():
                dispatcher.dispatch(
                    DuplicateObjectCommand(
                        source_object_id=object_id,
                        new_object_id=str(uuid.uuid4()),
                        new_display_name=new_name.strip(),
                    )
                )
                mutated = True
        else:
            QMessageBox.information(
                self._parent,
                self.context_action_label(action),
                self._tr(
                    "object_list.menu.action_unavailable",
                    "This action is not available yet.",
                ),
            )
        return mutated
