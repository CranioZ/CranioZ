"""Dialog for selecting an Editor to attach to an Area."""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass

from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtGui import QIcon, QKeyEvent
from PySide6.QtWidgets import (
    QAbstractItemView,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QVBoxLayout,
    QWidget,
)

from cranioz.editors.core.editor.editor_catalog import EditorDescriptor
from cranioz.infrastructure.i18n import tr
from cranioz.ui.dialogs.base.base_dialog import BaseDialog
from cranioz.ui.icons.provider import IconProvider
from cranioz.ui.widgets.advanced.search_field import SearchField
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

_DEFAULT_TITLE = "Add Editor to {area}"
_DEFAULT_CONTEXT = "Choose an editor to add to the {area} Area."
_DEFAULT_PRIMARY = "Add"
_DEFAULT_SEARCH = "Search editors"
_DEFAULT_EMPTY = "No editors are available for this Area."
_DEFAULT_NO_MATCHES = "No editors match the current search."
_DEFAULT_REQUIRED = "Select an editor."
_DEFAULT_LIST = "Available editors"
_DEFAULT_NOTICE = (
    "The Area changed while this dialog was open. The available editors were refreshed."
)


@dataclass(frozen=True)
class EditorSelectionRequest:
    """Immutable result identifying the Editor and target Area."""

    area_id: str
    editor_id: str


class AddEditorDialog(BaseDialog[EditorSelectionRequest]):
    """Select one compatible Editor for an existing Area."""

    def __init__(
        self,
        target_area: Area,
        *,
        items: Iterable[EditorDescriptor],
        icon_provider: IconProvider,
        title: str = _DEFAULT_TITLE,
        context_text: str = _DEFAULT_CONTEXT,
        notice: str | None = None,
        parent: QWidget | None = None,
        window_icon: QIcon | None = None,
    ) -> None:
        super().__init__(
            title.format(area=target_area.title),
            parent=parent,
            window_icon=window_icon,
        )
        self.setObjectName("cranioz.dialog.add_editor")

        self._target_area = target_area
        self._items = tuple(items)
        self._validate_items()
        self._title_source = title
        self._context_source = context_text
        self._notice_source = notice
        self._rows_by_editor_id: dict[str, QListWidgetItem] = {}
        self._category_headers: dict[str, QListWidgetItem] = {}

        content = QWidget(self)
        content.setObjectName("cranioz.dialog.add_editor.content")
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(8)

        self._context_label = QLabel(content)
        self._context_label.setObjectName("cranioz.dialog.add_editor.context")
        self._context_label.setWordWrap(True)

        self._notice_label = QLabel(content)
        self._notice_label.setObjectName("cranioz.dialog.add_editor.notice")
        self._notice_label.setProperty("class", "feedback_warning")
        self._notice_label.setWordWrap(True)
        self._notice_label.hide()

        self._search = SearchField(icon_provider, parent=content)
        self._search.setObjectName("cranioz.dialog.add_editor.search")
        self._search.text_changed.connect(self._apply_filter)

        self._list = QListWidget(content)
        self._list.setObjectName("cranioz.dialog.add_editor.list")
        self._list.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self._list.setUniformItemSizes(False)
        self._list.setWordWrap(True)
        self._list.setMinimumHeight(180)
        self._list.itemSelectionChanged.connect(self._update_primary_state)
        self._list.installEventFilter(self)

        self._empty_label = QLabel(content)
        self._empty_label.setObjectName("cranioz.dialog.add_editor.empty")
        self._empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._empty_label.setWordWrap(True)
        self._empty_label.setMinimumHeight(180)

        content_layout.addWidget(self._context_label)
        content_layout.addWidget(self._notice_label)
        content_layout.addWidget(self._search)
        content_layout.addWidget(self._list, 1)
        content_layout.addWidget(self._empty_label, 1)
        self.set_content(content)

        self.add_cancel_action()
        self.set_primary_action(_DEFAULT_PRIMARY, enabled=False)
        self._populate_items()
        self.retranslate_ui()

    # ----- Translation ----------------------------------------------

    def retranslate_ui(self) -> None:
        super().retranslate_ui()
        area_title = self._target_area.title
        title = tr(_TITLE_KEY, self._title_source, area=area_title)
        context_text = tr(_CONTEXT_KEY, self._context_source, area=area_title)
        primary_action = tr(_PRIMARY_KEY, _DEFAULT_PRIMARY)
        search_placeholder = tr(_SEARCH_KEY, _DEFAULT_SEARCH)

        self.setWindowTitle(title)
        self.setAccessibleName(title)
        self._context_label.setText(context_text)
        self._search.set_placeholder_text(search_placeholder)
        self._list.setAccessibleName(tr(_LIST_KEY, _DEFAULT_LIST))
        self.set_primary_action(primary_action, enabled=False)

        for category, header in self._category_headers.items():
            header.setText(tr(self._category_key(category), category))

        if self._notice_source:
            self._notice_label.setText(tr(_NOTICE_KEY, self._notice_source, area=area_title))
            self._notice_label.show()
        else:
            self._notice_label.clear()
            self._notice_label.hide()

        self._apply_filter(self._search.text())

    # ----- Items and filtering --------------------------------------

    def _validate_items(self) -> None:
        seen: set[str] = set()
        for descriptor in self._items:
            if not descriptor.editor_id:
                raise ValueError("editor_id must not be empty")
            if not descriptor.title:
                raise ValueError(f"title must not be empty for editor_id {descriptor.editor_id!r}")
            if not descriptor.category:
                raise ValueError(
                    f"category must not be empty for editor_id {descriptor.editor_id!r}"
                )
            if descriptor.editor_id in seen:
                raise ValueError(f"editor_id must be unique: {descriptor.editor_id!r}")
            seen.add(descriptor.editor_id)

    def _populate_items(self) -> None:
        grouped: dict[str, list[EditorDescriptor]] = {}
        for descriptor in self._items:
            grouped.setdefault(descriptor.category, []).append(descriptor)

        for category, descriptors in grouped.items():
            header = QListWidgetItem(category, self._list)
            header.setFlags(header.flags() & ~Qt.ItemFlag.ItemIsSelectable)
            header.setData(Qt.ItemDataRole.AccessibleTextRole, category)
            font = header.font()
            font.setBold(True)
            header.setFont(font)
            self._category_headers[category] = header

            for descriptor in descriptors:
                display_text = descriptor.title
                if descriptor.description:
                    display_text = f"{descriptor.title}\n{descriptor.description}"
                item = QListWidgetItem(display_text, self._list)
                item.setData(Qt.ItemDataRole.UserRole, descriptor.editor_id)
                item.setData(Qt.ItemDataRole.AccessibleTextRole, display_text)
                if not descriptor.enabled:
                    flags = item.flags() & ~Qt.ItemFlag.ItemIsSelectable
                    flags &= ~Qt.ItemFlag.ItemIsEnabled
                    item.setFlags(flags)
                    item.setToolTip(descriptor.reason)
                elif descriptor.description:
                    item.setToolTip(descriptor.description)
                self._rows_by_editor_id[descriptor.editor_id] = item

    def _apply_filter(self, text: str) -> None:
        terms = tuple(term for term in text.casefold().split() if term)
        visible_count = 0
        selectable_count = 0
        visible_categories: set[str] = set()

        for descriptor in self._items:
            item = self._rows_by_editor_id[descriptor.editor_id]
            matches = self._matches(descriptor, terms)
            item.setHidden(not matches)
            if not matches:
                item.setSelected(False)
                continue
            visible_count += 1
            visible_categories.add(descriptor.category)
            if descriptor.enabled:
                selectable_count += 1

        for category, header in self._category_headers.items():
            header.setHidden(category not in visible_categories)

        has_query = bool(terms)
        self._list.setVisible(visible_count > 0)
        self._empty_label.setVisible(visible_count == 0)
        if visible_count == 0:
            if has_query:
                empty_text = tr(_NO_MATCHES_KEY, _DEFAULT_NO_MATCHES)
            else:
                empty_text = tr(_EMPTY_KEY, _DEFAULT_EMPTY)
            self._empty_label.setText(empty_text)
        else:
            self._empty_label.clear()

        self._list.setAccessibleDescription(self._empty_label.text() if visible_count == 0 else "")
        self._update_primary_state(selectable_count)

    @staticmethod
    def _matches(
        descriptor: EditorDescriptor,
        terms: tuple[str, ...],
    ) -> bool:
        fields = (
            descriptor.title,
            descriptor.description,
            descriptor.category,
            *descriptor.tags,
        )
        haystack = " ".join(fields).casefold()
        return all(term in haystack for term in terms)

    @staticmethod
    def _category_key(category: str) -> str:
        slug = "_".join(part for part in re.split(r"[^a-z0-9]+", category.casefold()) if part)
        return f"workspace.add_editor.category.{slug or 'general'}"

    # ----- Selection and result -------------------------------------

    def _selected_editor_id(self) -> str | None:
        for item in self._list.selectedItems():
            if item.isHidden() or not (item.flags() & Qt.ItemFlag.ItemIsSelectable):
                continue
            editor_id = item.data(Qt.ItemDataRole.UserRole)
            if isinstance(editor_id, str) and editor_id:
                return editor_id
        return None

    def _update_primary_state(self, selectable_count: int | None = None) -> None:
        if self._primary_button is None:
            return
        if self._selected_editor_id() is not None:
            self.set_primary_action_enabled(True)
            return
        if selectable_count is None:
            selectable_count = sum(
                1
                for descriptor in self._items
                if descriptor.enabled
                and not self._rows_by_editor_id[descriptor.editor_id].isHidden()
            )
        if selectable_count == 0:
            self.set_primary_action_enabled(False)
            return
        self.set_primary_action_enabled(
            False,
            tr(_REQUIRED_KEY, _DEFAULT_REQUIRED),
        )

    def _build_request(self) -> EditorSelectionRequest | None:
        editor_id = self._selected_editor_id()
        if editor_id is None:
            return None
        return EditorSelectionRequest(
            area_id=self._target_area.area_id,
            editor_id=editor_id,
        )

    # ----- Keyboard -------------------------------------------------

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # noqa: N802
        """Accept Enter from the list when a valid Editor is selected."""
        if (
            watched is self._list
            and event.type() == QEvent.Type.KeyPress
            and isinstance(event, QKeyEvent)
            and event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter)
            and self._selected_editor_id() is not None
        ):
            self._on_primary_clicked()
            event.accept()
            return True
        return super().eventFilter(watched, event)
