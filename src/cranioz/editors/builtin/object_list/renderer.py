"""Tree rendering for the object list."""

from __future__ import annotations

import logging
from collections import defaultdict
from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QIcon
from PySide6.QtWidgets import QLabel, QTreeWidget, QTreeWidgetItem

from cranioz.editors.builtin.object_list.model import (
    _ACTION_GLYPHS,
    _COLOR_COLUMN,
    _COLOR_ROLE,
    _LOCK_COLUMN,
    _LOCKED_ROLE,
    _OBJECT_ID_ROLE,
    _OPACITY_COLUMN,
    _OPACITY_ROLE,
    _TAGS_COLUMN,
    _TAGS_ROLE,
    _VISIBILITY_COLUMN,
    _VISIBILITY_ROLE,
    ObjectRow,
)
from cranioz.infrastructure.i18n.translation_service import TranslationService
from cranioz.ui.icons.provider import IconProvider
from cranioz.ui.icons.state import IconState
from cranioz.ui.theme.service import ThemeService

_logger = logging.getLogger(__name__)


class ObjectTreeRenderer:
    """Build the tree view from a list of object rows."""

    def __init__(
        self,
        *,
        tree: QTreeWidget,
        empty_label: QLabel,
        translation_service: TranslationService | None,
        icon_provider: IconProvider | None,
        theme_service: ThemeService | None,
    ) -> None:
        self._tree = tree
        self._empty = empty_label
        self._translation_service = translation_service
        self._icon_provider = icon_provider
        self._theme_service = theme_service
        self.items_by_object_id: dict[str, QTreeWidgetItem] = {}

    # ----- Public ------------------------------------------------------

    def render(
        self,
        visible_rows: list[ObjectRow],
        selected_id: str | None,
        total_row_count: int,
        *,
        selected_ids: tuple[str, ...] = (),
    ) -> None:
        rows_by_id = {row.object_id: row for row in visible_rows}
        children: dict[str | None, list[ObjectRow]] = defaultdict(list)
        for row in visible_rows:
            parent_id = row.parent_id
            if parent_id == row.object_id or parent_id not in rows_by_id:
                parent_id = None
            children[parent_id].append(row)

        grouped: dict[str, list[ObjectRow]] = defaultdict(list)
        for row in children.get(None, ()):
            grouped[row.kind_key].append(row)

        self._tree.clear()
        self.items_by_object_id.clear()

        for kind_key in self._kind_order(grouped):
            group_item = QTreeWidgetItem([self._group_label(kind_key), "", "", "", "", ""])
            group_item.setFlags(group_item.flags() & ~Qt.ItemFlag.ItemIsDragEnabled)
            group_font = group_item.font(0)
            group_font.setWeight(QFont.Weight.DemiBold)
            group_item.setFont(0, group_font)
            self._tree.addTopLevelItem(group_item)

            for row in grouped[kind_key]:
                self._add_object_item(group_item, row, children, set())
            group_item.setExpanded(True)

        self._tree.setVisible(bool(visible_rows))
        self._empty.setVisible(not visible_rows)
        if total_row_count == 0:
            self._empty.setText(self._tr("object_list.empty.scene", "No objects in the scene."))
        elif not visible_rows:
            self._empty.setText(
                self._tr(
                    "object_list.empty.filter",
                    "No objects match the current filter.",
                )
            )
        else:
            self._empty.hide()

        if selected_id is not None:
            selected_item = self.items_by_object_id.get(selected_id)
            if selected_item is not None:
                self._tree.setCurrentItem(selected_item)
        for object_id in selected_ids:
            selected_item = self.items_by_object_id.get(object_id)
            if selected_item is not None:
                selected_item.setSelected(True)

    def _add_object_item(
        self,
        parent_item: QTreeWidgetItem,
        row: ObjectRow,
        children: dict[str | None, list[ObjectRow]],
        visited: set[str],
    ) -> QTreeWidgetItem:
        object_item = QTreeWidgetItem([row.display_name, "", "", "", "", ""])
        object_item.setData(0, _OBJECT_ID_ROLE, row.object_id)
        self.apply_properties(object_item, row)
        object_item.setToolTip(
            0,
            self._tr(
                "object_list.object.properties_tooltip",
                "{name}\nID: {id}\nType: {type}\n"
                "Visibility: {visibility}\nColor: {color}\n"
                "Manipulation: {manipulation}\nOpacity: {opacity}\n"
                "Tags: {tags}",
                name=row.display_name,
                id=row.object_id,
                type=row.kind_label,
                visibility=self.visibility_label(row.properties.visible),
                color=row.properties.color.upper(),
                manipulation=self.lock_label(row.properties.manipulation_locked),
                opacity=f"{round(row.properties.opacity * 100)}%",
                tags=self._tags_text(row.properties.tags),
            ),
        )
        icon = self._object_icon(row.kind_key)
        if icon is not None:
            object_item.setIcon(0, icon)
        parent_item.addChild(object_item)
        self.items_by_object_id[row.object_id] = object_item
        visited.add(row.object_id)
        for child in children.get(row.object_id, ()):
            if child.object_id not in visited:
                self._add_object_item(object_item, child, children, visited)
        object_item.setExpanded(True)
        return object_item

    def apply_properties(
        self,
        item: QTreeWidgetItem,
        row: ObjectRow,
    ) -> None:
        properties = row.properties
        item.setData(_VISIBILITY_COLUMN, _VISIBILITY_ROLE, properties.visible)
        item.setData(_COLOR_COLUMN, _COLOR_ROLE, properties.color)
        item.setData(_LOCK_COLUMN, _LOCKED_ROLE, properties.manipulation_locked)
        item.setData(_OPACITY_COLUMN, _OPACITY_ROLE, properties.opacity)
        item.setData(_TAGS_COLUMN, _TAGS_ROLE, list(properties.tags))

        self.set_property_icon(
            item,
            _VISIBILITY_COLUMN,
            "object_list_visibility_on" if properties.visible else "object_list_visibility_off",
            self.visibility_label(properties.visible),
        )
        item.setText(_COLOR_COLUMN, properties.color.upper())
        item.setToolTip(_COLOR_COLUMN, properties.color.upper())

        self.set_property_icon(
            item,
            _LOCK_COLUMN,
            "object_list_lock" if properties.manipulation_locked else "object_list_unlock",
            self.lock_label(properties.manipulation_locked),
        )

        opacity_text = f"{round(properties.opacity * 100)}%"
        item.setText(_OPACITY_COLUMN, opacity_text)
        item.setToolTip(_OPACITY_COLUMN, opacity_text)

        tags_text = self._tags_text(properties.tags)
        item.setText(_TAGS_COLUMN, tags_text)
        item.setToolTip(_TAGS_COLUMN, tags_text)
        for column in (
            _VISIBILITY_COLUMN,
            _COLOR_COLUMN,
            _LOCK_COLUMN,
            _OPACITY_COLUMN,
        ):
            item.setTextAlignment(column, Qt.AlignmentFlag.AlignCenter)

    def set_property_icon(
        self,
        item: QTreeWidgetItem,
        column: int,
        icon_name: str,
        tooltip: str,
    ) -> None:
        icon = self._icon(icon_name, size=16)
        if icon is not None:
            item.setIcon(column, icon)
        else:
            item.setText(column, _ACTION_GLYPHS.get(icon_name, "•"))
        item.setToolTip(column, tooltip)
        item.setData(column, Qt.ItemDataRole.AccessibleTextRole, tooltip)

    def visibility_label(self, visible: bool) -> str:
        if visible:
            return self._tr("object_list.property.visible", "Visible")
        return self._tr("object_list.property.hidden", "Hidden")

    def lock_label(self, locked: bool) -> str:
        if locked:
            return self._tr("object_list.property.locked", "Locked")
        return self._tr("object_list.property.unlocked", "Unlocked")

    def first_object_item(self) -> QTreeWidgetItem | None:
        for index in range(self._tree.topLevelItemCount()):
            group = self._tree.topLevelItem(index)
            if group is not None and group.childCount() > 0:
                child = group.child(0)
                if child is not None:
                    return child
        return None

    # ----- Internals ---------------------------------------------------

    def _kind_order(self, grouped: dict[str, list[ObjectRow]]) -> tuple[str, ...]:
        preferred = tuple(
            key
            for key in (
                "group",
                "volume",
                "scans",
                "teeth",
                "radiographs",
                "photographs",
                "mesh",
                "meshes",
                "graphics",
                "facial_implants",
                "dental_implants",
                "articulators",
                "object",
            )
            if key in grouped
        )
        remaining = tuple(sorted(set(grouped) - set(preferred)))
        return preferred + remaining

    def _group_label(self, kind_key: str) -> str:
        group_map = {
            "scans": self._tr("object_list.group.scans", "Scans"),
            "volume": self._tr("object_list.group.volumes", "Volumes"),
            "teeth": self._tr("object_list.group.teeth", "Teeth"),
            "radiographs": self._tr("object_list.group.radiographs", "Radiographs"),
            "photographs": self._tr("object_list.group.photographs", "Photographs"),
            "mesh": self._tr("object_list.group.meshes", "Meshes"),
            "meshes": self._tr("object_list.group.meshes", "Meshes"),
            "graphics": self._tr("object_list.group.graphics", "Graphics"),
            "facial_implants": self._tr("object_list.group.facial_implants", "Facial Implants"),
            "dental_implants": self._tr("object_list.group.dental_implants", "Dental Implants"),
            "articulators": self._tr("object_list.group.articulators", "Articulators"),
            "group": self._tr("object_list.group.groups", "Groups"),
        }
        return group_map.get(kind_key, self._tr("object_list.group.others", "Other objects"))

    def _tags_text(self, tags: tuple[str, ...]) -> str:
        return ", ".join(tags) if tags else self._tr("object_list.property.none", "—")

    def _object_icon(self, kind_key: str) -> QIcon | None:
        name = {
            "volume": "object_volume",
            "mesh": "object_mesh",
            "object": "object_group",
        }.get(kind_key, "object_group")
        return self._icon(name)

    def _icon(self, name: str, *, size: int | None = None) -> QIcon | None:
        if self._icon_provider is None:
            return None
        icon = self._icon_provider.icon(name, size=size, state=IconState.DEFAULT)
        return None if icon.isNull() else icon

    def _tr(self, key: str, source: str, **params: Any) -> str:
        if self._translation_service is None:
            try:
                return source.format(**params)
            except (KeyError, IndexError, ValueError):
                return source
        return self._translation_service.tr(key, source, **params)
