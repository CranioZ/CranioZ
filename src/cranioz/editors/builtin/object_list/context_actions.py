"""Handling of object context actions (state, labels, invocation)."""

from __future__ import annotations

import json
import logging
import os
import sys
import uuid
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import TYPE_CHECKING, Any

from PySide6.QtCore import QByteArray, QMimeData, QProcess, QUrl
from PySide6.QtGui import QColor, QDesktopServices
from PySide6.QtWidgets import QApplication, QColorDialog, QInputDialog, QMessageBox, QWidget

from cranioz.application.scene.commands.scene_commands import (
    CreateGroupCommand,
    DeleteObjectCommand,
    DuplicateObjectCommand,
    RenameObjectCommand,
    SetObjectColorCommand,
    SetObjectLockCommand,
    SetObjectTagsCommand,
    SetObjectVisibilityCommand,
    SetParentCommand,
)
from cranioz.domain.scene.domain_object_store import DomainObjectStore
from cranioz.editors.builtin.object_list.context_menu import ObjectContextAction
from cranioz.editors.builtin.object_list.model import (
    _LOCK_COLUMN,
    _LOCKED_ROLE,
    _VISIBILITY_COLUMN,
    _VISIBILITY_ROLE,
)
from cranioz.ui.menus.base.actions import MenuActionState

if TYPE_CHECKING:
    from cranioz.application.commands.dispatcher import CommandDispatcher
    from cranioz.application.scene.scene_query import SceneQuery

_logger = logging.getLogger(__name__)

_CLIPBOARD_MIME_TYPE = "application/x-cranioz-object-id"

_UNIMPLEMENTED_ACTIONS = {
    "object_list.object.export",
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
        selected_object_ids: Callable[[], tuple[str, ...]],
        read_selected_flag: Callable[[int, int], bool | None],
        refresh: Callable[[], None],
        on_mutated: Callable[[], None] | None = None,
        scene_query: SceneQuery | None = None,
    ) -> None:
        self._parent = parent
        self._command_dispatcher = command_dispatcher
        self._domain_object_store = domain_object_store
        self._tr = tr
        self._selected_object_id = selected_object_id
        self._selected_object_ids = selected_object_ids
        self._read_selected_flag = read_selected_flag
        self._refresh = refresh
        self._on_mutated = on_mutated
        self._scene_query = scene_query

    def context_action_state(self, action: ObjectContextAction) -> MenuActionState:
        selected_ids = self._selected_object_ids()
        if not action.requires_selection:
            enabled = True
        elif action.allows_multiple:
            enabled = len(selected_ids) >= 1
        else:
            enabled = len(selected_ids) == 1
        return MenuActionState(
            enabled=enabled,
            shortcut=action.shortcut or None,
            label=self.context_action_label(action),
        )

    def context_action_label(self, action: ObjectContextAction) -> str:
        if len(self._selected_object_ids()) == 1:
            visibility = self._read_selected_flag(_VISIBILITY_COLUMN, _VISIBILITY_ROLE)
            if (
                action.action_id == "object_list.object.toggle_visibility"
                and visibility is not None
            ):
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
        object_ids = self._selected_object_ids()
        if action.requires_selection:
            if not object_ids:
                return
            if not action.allows_multiple and len(object_ids) != 1:
                return
        action_id = action.action_id
        if action_id in _UNIMPLEMENTED_ACTIONS:
            _logger.info(
                "Object Manager action requested: action_id=%s object_ids=%s",
                action_id,
                object_ids,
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
            "Object Manager action requested: action_id=%s object_ids=%s",
            action_id,
            object_ids,
        )
        try:
            if not action.requires_selection:
                mutated = self._dispatch_selection_independent(dispatcher, store, action)
            elif action.allows_multiple:
                mutated = self._dispatch_multi_object_action(
                    dispatcher,
                    store,
                    action,
                    object_ids,
                )
            else:
                mutated = self._dispatch_object_action(
                    dispatcher,
                    store,
                    action,
                    object_ids[0],
                )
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

    # ----- Object tags ----------------------------------------------

    def selected_object_tags(self) -> tuple[str, ...]:
        """Return the sorted tags of the single selected object, if any."""
        object_ids = self._selected_object_ids()
        store = self._domain_object_store
        if len(object_ids) != 1 or store is None or not store.contains(object_ids[0]):
            return ()
        return tuple(sorted(store.get_record(object_ids[0]).tags))

    def tag_action_state(self, tag: str) -> MenuActionState:
        """Resolve menu state for a dynamic tag entry."""
        object_ids = self._selected_object_ids()
        store = self._domain_object_store
        if len(object_ids) != 1 or store is None or not store.contains(object_ids[0]):
            return MenuActionState(enabled=False, checked=False, label=tag)
        record = store.get_record(object_ids[0])
        return MenuActionState(
            enabled=True,
            checked=tag in record.tags,
            label=tag,
        )

    def invoke_tag_action(self, tag: str) -> None:
        """Toggle the association of ``tag`` with the single selected object."""
        object_ids = self._selected_object_ids()
        store = self._domain_object_store
        if len(object_ids) != 1 or store is None or not store.contains(object_ids[0]):
            return
        record = store.get_record(object_ids[0])
        if tag in record.tags:
            new_tags = tuple(existing for existing in record.tags if existing != tag)
        else:
            new_tags = (*record.tags, tag)
        if new_tags == record.tags:
            return
        self._apply_property_command(
            SetObjectTagsCommand(
                object_id=object_ids[0],
                old_tags=record.tags,
                new_tags=new_tags,
            )
        )

    # ----- Direct property-cell mutations ---------------------------

    def toggle_visibility(self, object_id: str) -> None:
        """Toggle the visibility of a stored object from its property cell."""
        self._mutate_object(object_id, self._toggle_visibility_command)

    def toggle_lock(self, object_id: str) -> None:
        """Toggle the manipulation lock of a stored object from its property cell."""
        self._mutate_object(object_id, self._toggle_lock_command)

    def pick_color(self, object_id: str, current_color: str | None = None) -> None:
        """Open a color picker and persist the chosen display color."""
        store = self._domain_object_store
        if store is None or not store.contains(object_id):
            _logger.warning(
                "Object Manager cannot change color of %s: store missing or object unknown",
                object_id,
            )
            return
        record = store.get_record(object_id)
        initial = QColor(current_color) if current_color else QColor()
        if not initial.isValid():
            initial = QColor(record.color) if record.color else QColor("#ffffff")
        chosen = QColorDialog.getColor(
            initial,
            self._parent,
            self._tr("object_list.property.color_picker", "Select object color"),
        )
        if not chosen.isValid():
            return
        new_color = chosen.name()
        if new_color == record.color:
            return
        self._apply_property_command(
            SetObjectColorCommand(
                object_id=object_id,
                old_color=record.color,
                new_color=new_color,
            )
        )

    @staticmethod
    def _toggle_visibility_command(object_id: str, record: Any) -> SetObjectVisibilityCommand:
        return SetObjectVisibilityCommand(
            object_id=object_id,
            old_visible=record.visible,
            new_visible=not record.visible,
        )

    @staticmethod
    def _toggle_lock_command(object_id: str, record: Any) -> SetObjectLockCommand:
        return SetObjectLockCommand(
            object_id=object_id,
            old_locked=record.manipulation_locked,
            new_locked=not record.manipulation_locked,
        )

    def _mutate_object(
        self,
        object_id: str,
        build_command: Callable[[str, Any], Any],
    ) -> None:
        store = self._domain_object_store
        if store is None or not store.contains(object_id):
            _logger.warning(
                "Object Manager cannot mutate %s: store missing or object unknown",
                object_id,
            )
            return
        self._apply_property_command(build_command(object_id, store.get_record(object_id)))

    def _apply_property_command(self, command: Any) -> None:
        dispatcher = self._command_dispatcher
        if dispatcher is None:
            _logger.warning(
                "Object Manager cannot dispatch %s: dispatcher missing",
                type(command).__name__,
            )
            return
        try:
            dispatcher.dispatch(command)
        except Exception as exc:
            _logger.exception("Object Manager failed to apply %s", type(command).__name__)
            QMessageBox.critical(
                self._parent,
                self._tr(
                    "object_list.property.update_failed_title",
                    "Could not update property",
                ),
                self._tr(
                    "object_list.menu.action_failed",
                    "Action failed: {error}",
                ).format(error=str(exc)),
            )
            return
        self._refresh()
        if self._on_mutated is not None:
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
                self._duplicate_object_recursively(
                    dispatcher,
                    store,
                    object_id,
                    new_name.strip(),
                )
                mutated = True
        elif action_id == "object_list.object.tags.create":
            new_tag, ok = QInputDialog.getText(
                self._parent,
                self.context_action_label(action),
                self._tr("object_list.menu.tags_new_tag_prompt", "Tag name:"),
            )
            tag = new_tag.strip()
            if ok and tag and tag not in record.tags:
                dispatcher.dispatch(
                    SetObjectTagsCommand(
                        object_id=object_id,
                        old_tags=record.tags,
                        new_tags=(*record.tags, tag),
                    )
                )
                mutated = True
        elif action_id == "object_list.object.copy":
            self._copy_object(store, object_id)
        elif action_id == "object_list.object.show_in_explorer":
            self._show_in_explorer(store, object_id, action)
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

    def _duplicate_object_recursively(
        self,
        dispatcher: CommandDispatcher,
        store: DomainObjectStore,
        source_object_id: str,
        new_display_name: str,
    ) -> str | None:
        """Duplica um objeto e, se for grupo, todos os seus filhos recursivamente.

        Cada filho duplicado é reassociado ao novo objeto pai através de
        ``SetParentCommand``, preservando a hierarquia do grupo.

        Retorna o ID do novo objeto duplicado, ou None em caso de falha.
        """
        scene_id = (
            getattr(self._scene_query, "scene_id", None) if self._scene_query is not None else None
        )
        if not isinstance(scene_id, str) or not scene_id:
            _logger.warning(
                "Object Manager cannot duplicate %s: scene_id unavailable",
                source_object_id,
            )
            return None

        # Duplica o objeto corrente
        new_object_id = str(uuid.uuid4())
        dispatcher.dispatch(
            DuplicateObjectCommand(
                source_object_id=source_object_id,
                new_object_id=new_object_id,
                new_display_name=new_display_name,
            )
        )

        # Duplica filhos diretos recursivamente, reassociando ao novo grupo
        for child_id in self._get_children_ids(source_object_id):
            child_record = store.get_record(child_id)
            new_child_id = self._duplicate_object_recursively(
                dispatcher,
                store,
                child_id,
                f"{child_record.display_name} (copy)",
            )
            if new_child_id is not None:
                dispatcher.dispatch(
                    SetParentCommand(
                        scene_id=scene_id,
                        child_id=new_child_id,
                        parent_id=new_object_id,
                    )
                )

        return new_object_id

    def _get_children_ids(self, parent_id: str) -> tuple[str, ...]:
        """Retorna os IDs dos filhos diretos de ``parent_id`` na Scene."""
        scene_query = self._scene_query
        if scene_query is None:
            return ()
        children: list[str] = []
        for object_id in scene_query.list_objects():
            try:
                if scene_query.get_parent(object_id) == parent_id:
                    children.append(object_id)
            except Exception as exc:
                _logger.debug(
                    "Object Manager cannot determine parent of %s: %s",
                    object_id,
                    exc,
                )
                continue
        return tuple(children)

    def _dispatch_selection_independent(
        self,
        dispatcher: CommandDispatcher,
        store: DomainObjectStore,
        action: ObjectContextAction,
    ) -> bool:
        return self._paste_object(dispatcher, store, action)

    def _dispatch_multi_object_action(
        self,
        dispatcher: CommandDispatcher,
        store: DomainObjectStore,
        action: ObjectContextAction,
        object_ids: tuple[str, ...],
    ) -> bool:
        action_id = action.action_id
        if action_id == "object_list.object.delete":
            for object_id in object_ids:
                dispatcher.dispatch(DeleteObjectCommand(object_id=object_id))
            return True
        if action_id == "object_list.object.toggle_visibility":
            for object_id in object_ids:
                record = store.get_record(object_id)
                dispatcher.dispatch(self._toggle_visibility_command(object_id, record))
            return True
        if action_id == "object_list.object.toggle_lock":
            for object_id in object_ids:
                record = store.get_record(object_id)
                dispatcher.dispatch(self._toggle_lock_command(object_id, record))
            return True
        if action_id == "object_list.object.create_group":
            return self._create_group(dispatcher, store, object_ids, action)
        return False

    def _copy_object(self, store: DomainObjectStore, object_id: str) -> None:
        record = store.get_record(object_id)
        payload = json.dumps(
            {"object_id": object_id, "display_name": record.display_name},
            ensure_ascii=False,
        ).encode("utf-8")
        mime = QMimeData()
        mime.setData(_CLIPBOARD_MIME_TYPE, QByteArray(payload))
        QApplication.clipboard().setMimeData(mime)
        _logger.info("Object copied to clipboard: object_id=%s", object_id)

    def _paste_object(
        self,
        dispatcher: CommandDispatcher,
        store: DomainObjectStore,
        action: ObjectContextAction,
    ) -> bool:
        payload = _read_clipboard_object()
        source_id = payload.get("object_id") if payload is not None else None
        if not isinstance(source_id, str) or not store.contains(source_id):
            QMessageBox.information(
                self._parent,
                self.context_action_label(action),
                self._tr(
                    "object_list.menu.paste_unavailable",
                    "The clipboard does not contain a CranioZ object.",
                ),
            )
            return False
        record = store.get_record(source_id)
        clipboard_name = payload.get("display_name") if payload is not None else None
        source_name = (
            clipboard_name
            if isinstance(clipboard_name, str) and clipboard_name.strip()
            else record.display_name
        )
        if not source_name or source_name == source_id:
            new_name = f"{source_id} (copy)"
        else:
            new_name = f"{source_name} (copy)"
        new_object_id = str(uuid.uuid4())
        dispatcher.dispatch(
            DuplicateObjectCommand(
                source_object_id=source_id,
                new_object_id=new_object_id,
                new_display_name=new_name,
            )
        )
        _logger.info(
            "Object pasted from clipboard: source_id=%s new_object_id=%s",
            source_id,
            new_object_id,
        )
        return True

    def _create_group(
        self,
        dispatcher: CommandDispatcher,
        store: DomainObjectStore,
        object_ids: tuple[str, ...],
        action: ObjectContextAction,
    ) -> bool:
        scene_id = (
            getattr(self._scene_query, "scene_id", None) if self._scene_query is not None else None
        )
        if not isinstance(scene_id, str) or not scene_id:
            QMessageBox.information(
                self._parent,
                self.context_action_label(action),
                self._tr(
                    "object_list.menu.action_unavailable",
                    "This action is not available yet.",
                ),
            )
            return False
        group_id = str(uuid.uuid4())
        base_name = self._tr("object_list.group.default_name", "Group")
        group_name = _unique_name(store, base_name)
        dispatcher.dispatch(
            CreateGroupCommand(
                scene_id=scene_id,
                group_id=group_id,
                display_name=group_name,
            )
        )
        for object_id in object_ids:
            dispatcher.dispatch(
                SetParentCommand(
                    scene_id=scene_id,
                    child_id=object_id,
                    parent_id=group_id,
                )
            )
        _logger.info(
            "Object group created: group_id=%s child_ids=%s",
            group_id,
            object_ids,
        )
        return True

    def _show_in_explorer(
        self,
        store: DomainObjectStore,
        object_id: str,
        action: ObjectContextAction,
    ) -> None:
        record = store.get_record(object_id)
        reference: str | None = None
        if record.import_metadata is not None:
            # Import provenance is the canonical source location.
            reference = record.import_metadata.source_reference
        else:
            # Fall back to payload inspection for legacy/placeholder objects.
            reference = _source_reference(record.payload)
        if reference is None:
            QMessageBox.information(
                self._parent,
                self.context_action_label(action),
                self._tr(
                    "object_list.menu.source_not_available",
                    "The source location is not available for this object.",
                ),
            )
            return
        path = Path(reference)
        if not path.exists():
            QMessageBox.information(
                self._parent,
                self.context_action_label(action),
                self._tr(
                    "object_list.menu.source_not_found",
                    "Source not found: {path}",
                ).format(path=reference),
            )
            return
        _reveal_in_file_explorer(path)
        _logger.info("Object source revealed: object_id=%s path=%s", object_id, path)


def _read_clipboard_object() -> dict[str, Any] | None:
    mime = QApplication.clipboard().mimeData()
    if mime is None or not mime.hasFormat(_CLIPBOARD_MIME_TYPE):
        return None
    try:
        raw = bytes(mime.data(_CLIPBOARD_MIME_TYPE).data()).decode("utf-8")
        parsed = json.loads(raw)
    except (UnicodeDecodeError, ValueError, TypeError):
        return None
    return parsed if isinstance(parsed, dict) else None


def _unique_name(store: DomainObjectStore, base_name: str) -> str:
    existing = {store.get_record(object_id).display_name for object_id in store.list_ids()}
    if base_name not in existing:
        return base_name
    suffix = 1
    while f"{base_name} {suffix}" in existing:
        suffix += 1
    return f"{base_name} {suffix}"


def _source_reference(payload: Any) -> str | None:
    owners: list[Any] = [payload]
    for attribute in ("provenance", "metadata", "import_metadata"):
        nested = _safe_attribute(payload, attribute)
        if nested is not None:
            owners.append(nested)
    for owner in owners:
        if owner is None:
            continue
        for attribute in ("source_reference", "source_path", "file_path", "path"):
            value = _safe_member(owner, attribute)
            if isinstance(value, Path):
                return str(value)
            if isinstance(value, str) and value.strip():
                return value.strip()
    return None


def _safe_attribute(value: Any, name: str) -> Any:
    if value is None:
        return None
    try:
        return getattr(value, name, None)
    except Exception:
        return None


def _safe_member(value: Any, name: str) -> Any:
    if isinstance(value, Mapping):
        try:
            return value.get(name)
        except Exception:
            return None
    return _safe_attribute(value, name)


def _reveal_in_file_explorer(path: Path) -> None:
    if sys.platform == "win32":
        if path.is_dir():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))
        else:
            QProcess.startDetached(
                "explorer.exe",
                [f"/select,{os.path.normpath(str(path))}"],
            )
    elif sys.platform == "darwin":
        arguments = ["-R", str(path)] if path.is_file() else [str(path)]
        QProcess.startDetached("open", arguments)
    else:
        target = path if path.is_dir() else path.parent
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(target)))
