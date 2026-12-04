"""Dialog for selecting an Editor to attach to an Area."""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QWidget

from cranioz.editors.core.editor.editor_catalog import EditorDescriptor
from cranioz.infrastructure.i18n import tr
from cranioz.ui.dialogs.base.selection_dialog_base import (
    ItemDescriptor as SelectionItemDescriptor,
)
from cranioz.ui.dialogs.base.selection_dialog_base import SelectionDialogBase
from cranioz.ui.icons.provider import IconProvider
from cranioz.ui.workspace.areas.area import Area

_TITLE_KEY = "workspace.add_editor.title"
_CONTEXT_KEY = "workspace.add_editor.context"
_PRIMARY_KEY = "workspace.add_editor.primary"
_SEARCH_KEY = "workspace.add_editor.search"
_EMPTY_KEY = "workspace.add_editor.empty"
_NO_MATCHES_KEY = "workspace.add_editor.no_matches"
_REQUIRED_KEY = "workspace.add_editor.required"
_LIST_KEY = "workspace.add_editor.list"
_NOTICE_KEY = "workspace.add_editor.notice"
_SHOW_SEARCH_KEY = "workspace.add_editor.show_search"
_HIDE_SEARCH_KEY = "workspace.add_editor.hide_search"

_DEFAULT_TITLE = "Editor list"
_DEFAULT_PRIMARY = "Add"
_DEFAULT_SEARCH = "Search editors"
_DEFAULT_EMPTY = "No editors are available for this Area."
_DEFAULT_NO_MATCHES = "No editors match the current search."
_DEFAULT_REQUIRED = "Select an editor."
_DEFAULT_LIST = "Available editors"
_DEFAULT_SHOW_SEARCH = "Show search"
_DEFAULT_HIDE_SEARCH = "Hide search"


@dataclass(frozen=True)
class EditorSelectionRequest:
    """Immutable result identifying the Editor and target Area."""

    area_id: str
    editor_id: str


class AddEditorDialog(SelectionDialogBase[EditorSelectionRequest]):
    """Select one compatible Editor for an existing Area."""

    def __init__(
        self,
        target_area: Area,
        *,
        items: Iterable[EditorDescriptor],
        icon_provider: IconProvider,
        title: str = _DEFAULT_TITLE,
        context_text: str | None = None,
        notice: str | None = None,
        parent: QWidget | None = None,
        window_icon: QIcon | None = None,
    ) -> None:
        self._target_area = target_area
        editor_descriptors = tuple(items)
        self._categories = {
            descriptor.editor_id: descriptor.category for descriptor in editor_descriptors
        }
        self._titles = {
            descriptor.editor_id: descriptor.title for descriptor in editor_descriptors
        }
        selection_items = tuple(
            SelectionItemDescriptor(
                item_id=descriptor.editor_id,
                title=tr(
                    self._editor_title_key(descriptor.editor_id),
                    descriptor.title,
                ),
                description=descriptor.description,
                group=tr(self._category_key(descriptor.category), descriptor.category),
                tags=descriptor.tags,
                enabled=descriptor.enabled,
                reason=descriptor.reason,
            )
            for descriptor in editor_descriptors
        )
        super().__init__(
            title,
            dialog_name="add_editor",
            items=selection_items,
            primary_action=_DEFAULT_PRIMARY,
            icon_provider=icon_provider,
            context_text=context_text,
            notice=notice,
            empty_message=_DEFAULT_EMPTY,
            search_placeholder=_DEFAULT_SEARCH,
            title_key=_TITLE_KEY,
            primary_action_key=_PRIMARY_KEY,
            empty_message_key=_EMPTY_KEY,
            search_placeholder_key=_SEARCH_KEY,
            required_message=_DEFAULT_REQUIRED,
            required_message_key=_REQUIRED_KEY,
            list_accessible_name=_DEFAULT_LIST,
            list_accessible_name_key=_LIST_KEY,
            context_key=_CONTEXT_KEY,
            notice_key=_NOTICE_KEY,
            show_search_text=_DEFAULT_SHOW_SEARCH,
            show_search_key=_SHOW_SEARCH_KEY,
            hide_search_text=_DEFAULT_HIDE_SEARCH,
            hide_search_key=_HIDE_SEARCH_KEY,
            no_matches_message=_DEFAULT_NO_MATCHES,
            no_matches_key=_NO_MATCHES_KEY,
            translation_params={"area": target_area.title},
            compact_cards=True,
            emphasize_card_group=True,
            show_card_description=False,
            search_at_top=True,
            show_required_message=False,
            parent=parent,
            window_icon=window_icon,
        )
        self.resize(620, 260)

    def retranslate_ui(self) -> None:
        super().retranslate_ui()
        for editor_id, category in self._categories.items():
            card = self.selection_card(editor_id)
            card.set_group_text(tr(self._category_key(category), category))
            card.set_title_text(tr(self._editor_title_key(editor_id), self._titles[editor_id]))

    def _request_from_selection(
        self,
        item_ids: tuple[str, ...],
    ) -> EditorSelectionRequest | None:
        if not item_ids:
            return None
        return EditorSelectionRequest(
            area_id=self._target_area.area_id,
            editor_id=item_ids[0],
        )

    @staticmethod
    def _category_key(category: str) -> str:
        return f"workspace.add_editor.category.{AddEditorDialog._translation_slug(category)}"

    @staticmethod
    def _editor_title_key(editor_id: str) -> str:
        identifier = editor_id.removeprefix("editor.")
        slug = AddEditorDialog._translation_slug(identifier)
        return f"workspace.add_editor.editor.{slug}"

    @staticmethod
    def _translation_slug(value: str) -> str:
        parts = (part for part in re.split(r"[^a-z0-9]+", value.casefold()) if part)
        return "_".join(parts) or "general"
