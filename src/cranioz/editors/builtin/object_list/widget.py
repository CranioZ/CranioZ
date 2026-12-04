"""Object list widget backed by the read-only Scene query."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QAction, QFont, QIcon
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QToolButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from cranioz.application.scene.scene_query import SceneQuery
from cranioz.domain.geometry.mesh import Mesh
from cranioz.domain.imaging.volume import Volume
from cranioz.domain.scene.domain_object_store import DomainObjectStore
from cranioz.infrastructure.i18n.translation_service import TranslationService
from cranioz.ui.icons.provider import IconProvider
from cranioz.ui.icons.state import IconState

_OBJECT_ID_ROLE = int(Qt.ItemDataRole.UserRole)
_ACTION_GLYPHS = {
    "object_list_expand_all": "⌄",
    "object_list_collapse_all": "⌃",
    "object_list_focus": "◎",
    "object_list_import": "⇩",
    "object_list_more": "⋮",
}


@dataclass(frozen=True)
class _ObjectRow:
    object_id: str
    display_name: str
    kind_key: str
    kind_label: str


class ObjectListWidget(QWidget):
    """List and filter the objects that belong to the active Scene."""

    import_requested = Signal()
    object_activated = Signal(str)
    selection_changed = Signal(object)

    def __init__(
        self,
        *,
        scene_query: SceneQuery | None,
        domain_object_store: DomainObjectStore | None,
        translation_service: TranslationService | None = None,
        icon_provider: IconProvider | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._scene_query = scene_query
        self._domain_object_store = domain_object_store
        self._translation_service = translation_service
        self._icon_provider = icon_provider
        self._items_by_object_id: dict[str, QTreeWidgetItem] = {}

        self.setObjectName("object_list_widget")
        self._build_ui()
        self.refresh()

    # ----- Public API ------------------------------------------------

    def refresh(self) -> None:
        """Rebuild the list from the current Scene membership."""
        selected_id = self.selected_object_id()
        self._render(selected_id)

    def selected_object_id(self) -> str | None:
        item = self._tree.currentItem()
        if item is None or item.parent() is None:
            return None
        value = item.data(0, _OBJECT_ID_ROLE)
        return value if isinstance(value, str) else None

    def tree_widget(self) -> QTreeWidget:
        return self._tree

    def filter_field(self) -> QLineEdit:
        return self._filter

    def import_button(self) -> QToolButton:
        return self._import_button

    def more_button(self) -> QToolButton:
        return self._more_button

    def expand_all(self) -> None:
        for index in range(self._tree.topLevelItemCount()):
            item = self._tree.topLevelItem(index)
            if item is not None:
                item.setExpanded(True)

    def collapse_all(self) -> None:
        for index in range(self._tree.topLevelItemCount()):
            item = self._tree.topLevelItem(index)
            if item is not None:
                item.setExpanded(False)

    def focus_selected(self) -> None:
        item = self._tree.currentItem()
        if item is None or item.parent() is None:
            item = self._first_object_item()
        if item is None:
            return
        self._tree.setCurrentItem(item)
        self._tree.scrollToItem(item)
        self._tree.setFocus(Qt.FocusReason.OtherFocusReason)

    # ----- UI construction ------------------------------------------

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(6)
        root.addLayout(self._build_header())
        root.addWidget(self._build_filter())
        root.addWidget(self._build_tree(), 1)
        root.addWidget(self._build_empty_state(), 1)

    def _build_header(self) -> QHBoxLayout:
        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        header.setSpacing(6)

        self._import_button = self._make_tool_button(
            "object_list_import",
            "object_list.action.import",
            "Import objects",
            self._request_import,
        )
        self._import_button.setObjectName("object_list.import")
        header.addWidget(self._import_button)
        header.addStretch(1)

        center_actions = QHBoxLayout()
        center_actions.setContentsMargins(0, 0, 0, 0)
        center_actions.setSpacing(6)
        focus_button = self._make_tool_button(
            "object_list_focus",
            "object_list.action.focus",
            "Focus selected object",
            self.focus_selected,
        )
        focus_button.setObjectName("object_list.focus")
        center_actions.addWidget(focus_button)
        expand_button = self._make_tool_button(
            "object_list_expand_all",
            "object_list.action.expand_all",
            "Expand all groups",
            self.expand_all,
        )
        expand_button.setObjectName("object_list.expand_all")
        center_actions.addWidget(expand_button)
        collapse_button = self._make_tool_button(
            "object_list_collapse_all",
            "object_list.action.collapse_all",
            "Collapse all groups",
            self.collapse_all,
        )
        collapse_button.setObjectName("object_list.collapse_all")
        center_actions.addWidget(collapse_button)
        header.addLayout(center_actions)
        header.addStretch(1)

        self._more_button = self._build_more_menu()
        header.addWidget(self._more_button)
        return header

    def _request_import(self) -> None:
        self.import_requested.emit()

    def _make_tool_button(
        self,
        icon_name: str,
        tooltip_key: str,
        tooltip_source: str,
        slot: Callable[[], None],
    ) -> QToolButton:
        button = QToolButton(self)
        button.setProperty("class", "compact-icon")
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        tooltip = self._tr(tooltip_key, tooltip_source)
        button.setToolTip(tooltip)
        button.setAccessibleName(tooltip)
        icon = self._icon(icon_name)
        if icon is not None:
            button.setIcon(icon)
        else:
            button.setText(_ACTION_GLYPHS.get(icon_name, "•"))
        button.clicked.connect(slot)
        return button

    def _build_more_menu(self) -> QToolButton:
        button = QToolButton(self)
        button.setObjectName("object_list.more")
        button.setProperty("class", "compact-icon")
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        tooltip = self._tr("object_list.action.more", "More object actions")
        button.setToolTip(tooltip)
        button.setAccessibleName(tooltip)
        icon = self._icon("object_list_more")
        if icon is not None:
            button.setIcon(icon)
        else:
            button.setText(_ACTION_GLYPHS["object_list_more"])

        menu = QMenu(button)
        refresh_action = QAction(
            self._tr("object_list.refresh", "Refresh object list"),
            menu,
        )
        refresh_action.triggered.connect(self.refresh)
        menu.addAction(refresh_action)
        button.clicked.connect(lambda: menu.exec(button.mapToGlobal(button.rect().bottomLeft())))
        return button

    def _build_filter(self) -> QLineEdit:
        self._filter = QLineEdit()
        self._filter.setObjectName("object_list.filter")
        self._filter.setClearButtonEnabled(True)
        placeholder = self._tr("object_list.search.placeholder", "Filter objects")
        self._filter.setPlaceholderText(placeholder)
        self._filter.setAccessibleName(
            self._tr("object_list.search.accessible_name", "Filter scene objects")
        )
        icon = self._icon("object_list_search")
        if icon is not None:
            self._filter.addAction(icon, QLineEdit.ActionPosition.LeadingPosition)
        self._filter.textChanged.connect(self._on_filter_changed)
        return self._filter

    def _build_tree(self) -> QTreeWidget:
        self._tree = QTreeWidget()
        self._tree.setObjectName("object_list.tree")
        self._tree.setHeaderHidden(True)
        self._tree.setRootIsDecorated(True)
        self._tree.setIndentation(12)
        self._tree.setUniformRowHeights(True)
        self._tree.setAlternatingRowColors(True)
        self._tree.setSelectionMode(QTreeWidget.SelectionMode.SingleSelection)
        self._tree.setAccessibleName(
            self._tr("object_list.tree.accessible_name", "Objects in the scene")
        )
        self._tree.currentItemChanged.connect(self._on_current_item_changed)
        self._tree.itemDoubleClicked.connect(self._on_item_double_clicked)
        return self._tree

    def _build_empty_state(self) -> QLabel:
        self._empty = QLabel()
        self._empty.setObjectName("object_list.empty")
        self._empty.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        self._empty.setWordWrap(True)
        self._empty.hide()
        return self._empty

    # ----- Rendering ------------------------------------------------

    def _render(self, selected_id: str | None) -> None:
        rows = self._collect_rows()
        query = self._filter.text().strip().casefold()
        visible_rows = [row for row in rows if not query or self._matches(row, query)]

        self._tree.clear()
        self._items_by_object_id.clear()

        grouped: dict[str, list[_ObjectRow]] = defaultdict(list)
        for row in visible_rows:
            grouped[row.kind_key].append(row)

        for kind_key in self._kind_order(grouped):
            group_item = QTreeWidgetItem([self._group_label(kind_key)])
            group_item.setFlags(
                group_item.flags() & ~Qt.ItemFlag.ItemIsSelectable & ~Qt.ItemFlag.ItemIsDragEnabled
            )
            group_font = group_item.font(0)
            group_font.setWeight(QFont.Weight.DemiBold)
            group_item.setFont(0, group_font)
            self._tree.addTopLevelItem(group_item)

            for row in sorted(grouped[kind_key], key=lambda value: value.display_name.casefold()):
                object_item = QTreeWidgetItem([row.display_name])
                object_item.setData(0, _OBJECT_ID_ROLE, row.object_id)
                object_item.setToolTip(
                    0,
                    self._tr(
                        "object_list.object.tooltip",
                        "{name}\nID: {id}\nType: {type}",
                        name=row.display_name,
                        id=row.object_id,
                        type=row.kind_label,
                    ),
                )
                icon = self._object_icon(row.kind_key)
                if icon is not None:
                    object_item.setIcon(0, icon)
                group_item.addChild(object_item)
                self._items_by_object_id[row.object_id] = object_item
            group_item.setExpanded(True)

        self._tree.setVisible(bool(visible_rows))
        self._empty.setVisible(not visible_rows)
        if not rows:
            self._empty.setText(self._tr("object_list.empty.scene", "No objects in the scene."))
        elif not visible_rows:
            self._empty.setText(
                self._tr(
                    "object_list.empty.filter",
                    "No objects match the current filter.",
                )
            )

        if selected_id is not None:
            selected_item = self._items_by_object_id.get(selected_id)
            if selected_item is not None:
                self._tree.setCurrentItem(selected_item)

    def _collect_rows(self) -> list[_ObjectRow]:
        if self._scene_query is None:
            return []

        rows: list[_ObjectRow] = []
        for object_id in self._scene_query.list_objects():
            payload = self._resolve_payload(object_id)
            kind_key = self._kind_key(payload)
            rows.append(
                _ObjectRow(
                    object_id=object_id,
                    display_name=self._display_name(object_id, payload),
                    kind_key=kind_key,
                    kind_label=self._kind_label(kind_key, payload),
                )
            )
        return rows

    def _resolve_payload(self, object_id: str) -> Any:
        if self._domain_object_store is not None and self._domain_object_store.contains(object_id):
            return self._domain_object_store.get(object_id)
        if self._scene_query is not None:
            return self._scene_query.get_object(object_id)
        return None

    def _display_name(self, object_id: str, payload: Any) -> str:
        for attribute in ("display_name", "name", "label", "title"):
            value = self._safe_attribute(payload, attribute)
            if isinstance(value, str) and value.strip():
                return value.strip()

        metadata = self._safe_attribute(payload, "metadata")
        for attribute in ("series_description", "study_description"):
            value = self._safe_attribute(metadata, attribute)
            if isinstance(value, str) and value.strip():
                return value.strip()
        return object_id

    @staticmethod
    def _safe_attribute(value: Any, name: str) -> Any:
        if value is None:
            return None
        try:
            return getattr(value, name, None)
        except Exception:
            return None

    @staticmethod
    def _kind_key(payload: Any) -> str:
        if isinstance(payload, Volume):
            return "volume"
        if isinstance(payload, Mesh):
            return "mesh"
        return "object"

    def _kind_label(self, kind_key: str, payload: Any) -> str:
        if kind_key == "volume":
            return self._tr("object_list.type.volume", "Volume")
        if kind_key == "mesh":
            return self._tr("object_list.type.mesh", "Mesh")
        if payload is not None and type(payload) is not str:
            return type(payload).__name__
        return self._tr("object_list.type.object", "Object")

    def _group_label(self, kind_key: str) -> str:
        if kind_key == "volume":
            return self._tr("object_list.group.volumes", "Volumes")
        if kind_key == "mesh":
            return self._tr("object_list.group.meshes", "Meshes")
        return self._tr("object_list.group.others", "Other objects")

    @staticmethod
    def _kind_order(grouped: dict[str, list[_ObjectRow]]) -> tuple[str, ...]:
        preferred = tuple(key for key in ("volume", "mesh", "object") if key in grouped)
        remaining = tuple(sorted(set(grouped) - set(preferred)))
        return preferred + remaining

    @staticmethod
    def _matches(row: _ObjectRow, query: str) -> bool:
        haystack = " ".join(
            (row.display_name, row.object_id, row.kind_label, row.kind_key)
        ).casefold()
        return query in haystack

    def _object_icon(self, kind_key: str) -> QIcon | None:
        name = {
            "volume": "object_volume",
            "mesh": "object_mesh",
            "object": "object_group",
        }.get(kind_key, "object_group")
        return self._icon(name)

    def _icon(self, name: str) -> QIcon | None:
        if self._icon_provider is None:
            return None
        icon = self._icon_provider.icon(name, state=IconState.DEFAULT)
        return None if icon.isNull() else icon

    def _first_object_item(self) -> QTreeWidgetItem | None:
        for index in range(self._tree.topLevelItemCount()):
            group = self._tree.topLevelItem(index)
            if group is not None and group.childCount() > 0:
                child = group.child(0)
                if child is not None:
                    return child
        return None

    def _tr(self, key: str, source: str, **params: Any) -> str:
        if self._translation_service is None:
            try:
                return source.format(**params)
            except (KeyError, IndexError, ValueError):
                return source
        return self._translation_service.tr(key, source, **params)

    # ----- Events ---------------------------------------------------

    def _on_filter_changed(self, _text: str) -> None:
        self._render(self.selected_object_id())

    def _on_current_item_changed(
        self,
        current: QTreeWidgetItem | None,
        _previous: QTreeWidgetItem | None,
    ) -> None:
        if current is None or current.parent() is None:
            self.selection_changed.emit(None)
            return
        value = current.data(0, _OBJECT_ID_ROLE)
        self.selection_changed.emit(value if isinstance(value, str) else None)

    def _on_item_double_clicked(self, item: QTreeWidgetItem, _column: int) -> None:
        if item.parent() is None:
            return
        value = item.data(0, _OBJECT_ID_ROLE)
        if isinstance(value, str):
            self.object_activated.emit(value)
