"""Object list widget backed by the read-only Scene query."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QAction, QActionGroup, QFont, QIcon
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
from cranioz.ui.menus import (
    MenuActionNotFoundError,
    MenuActionState,
    MenuDef,
    MenuItemDef,
    MenuItemKind,
    MenuRegistry,
    QtMenuPresenter,
)
from cranioz.ui.theme.service import ThemeService

_OBJECT_ID_ROLE = int(Qt.ItemDataRole.UserRole)
_ACTION_GLYPHS = {
    "object_list_expand_all": "⌄",
    "object_list_collapse_all": "⌃",
    "object_list_focus": "◎",
    "object_list_import": "⇩",
    "object_list_more": "⋮",
}
_MORE_MENU_ID = "object_list.more"
_SORT_MENU_ID = "object_list.sort"
_SORT_RADIO_GROUP = "object_list.sort"
_MORE_MENU = MenuDef(
    id=_MORE_MENU_ID,
    items=(
        MenuItemDef(
            id="object_list.sort",
            kind=MenuItemKind.SUBMENU,
            label_key="object_list.menu.sort",
            label_source="Sort",
            icon_id="object_list_sort",
            target_menu_id=_SORT_MENU_ID,
        ),
    ),
)


class ObjectListSortMode(StrEnum):
    """Ordering applied to objects within each type group."""

    ALPHABETICAL = "alphabetical"
    NEWEST_FIRST = "newest_first"
    OLDEST_FIRST = "oldest_first"


_SORT_ACTIONS = {
    "object_list.sort.alphabetical": ObjectListSortMode.ALPHABETICAL,
    "object_list.sort.newest_first": ObjectListSortMode.NEWEST_FIRST,
    "object_list.sort.oldest_first": ObjectListSortMode.OLDEST_FIRST,
}
_SORT_MENU = MenuDef(
    id=_SORT_MENU_ID,
    items=(
        MenuItemDef(
            id="object_list.sort.alphabetical",
            kind=MenuItemKind.RADIO,
            label_key="object_list.menu.sort_alphabetical",
            label_source="Alphabetical",
            icon_id="object_list_sort_alpha",
            action_id="object_list.sort.alphabetical",
            radio_group=_SORT_RADIO_GROUP,
            order=10,
        ),
        MenuItemDef(
            id="object_list.sort.newest_first",
            kind=MenuItemKind.RADIO,
            label_key="object_list.menu.sort_newest_first",
            label_source="Newest first",
            icon_id="object_list_sort_newest",
            action_id="object_list.sort.newest_first",
            radio_group=_SORT_RADIO_GROUP,
            order=20,
        ),
        MenuItemDef(
            id="object_list.sort.oldest_first",
            kind=MenuItemKind.RADIO,
            label_key="object_list.menu.sort_oldest_first",
            label_source="Oldest first",
            icon_id="object_list_sort_oldest",
            action_id="object_list.sort.oldest_first",
            radio_group=_SORT_RADIO_GROUP,
            order=30,
        ),
    ),
)


@dataclass(frozen=True)
class _ObjectRow:
    object_id: str
    display_name: str
    kind_key: str
    kind_label: str
    scene_index: int
    created_at: datetime | None


class _ObjectListMenuActionProvider:
    """Expose sorting state and commands to the shared menu presentation."""

    def __init__(self, owner: ObjectListWidget) -> None:
        self._owner = owner

    def state(self, action_id: str) -> MenuActionState:
        mode = _SORT_ACTIONS.get(action_id)
        if mode is None:
            raise MenuActionNotFoundError(action_id)
        return MenuActionState(checked=self._owner.sort_mode() is mode)

    def invoke(self, action_id: str) -> None:
        mode = _SORT_ACTIONS.get(action_id)
        if mode is None:
            raise MenuActionNotFoundError(action_id)
        self._owner.set_sort_mode(mode)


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
        theme_service: ThemeService | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._scene_query = scene_query
        self._domain_object_store = domain_object_store
        self._translation_service = translation_service
        self._icon_provider = icon_provider
        self._theme_service = theme_service
        self._items_by_object_id: dict[str, QTreeWidgetItem] = {}
        self._sort_mode = ObjectListSortMode.ALPHABETICAL
        self._more_menu: QMenu | None = None
        self._menu_presenter: QtMenuPresenter | None = None
        self._fallback_sort_actions: dict[ObjectListSortMode, QAction] = {}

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

    def more_menu(self) -> QMenu | None:
        return self._more_menu

    def sort_mode(self) -> ObjectListSortMode:
        return self._sort_mode

    def set_sort_mode(self, mode: ObjectListSortMode) -> None:
        if self._sort_mode is mode:
            return
        self._sort_mode = mode
        for action_mode, action in self._fallback_sort_actions.items():
            action.setChecked(action_mode is mode)
        self._render(self.selected_object_id())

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

        self._more_menu = self._create_more_menu(button)
        button.clicked.connect(self._show_more_menu)
        return button

    def _show_more_menu(self) -> None:
        menu = self._more_menu
        if menu is None:
            return
        if self._menu_presenter is not None:
            self._menu_presenter.refresh(menu)
        menu.popup(self._more_button.mapToGlobal(self._more_button.rect().bottomLeft()))

    def _create_more_menu(self, button: QToolButton) -> QMenu:
        if self._theme_service is not None and self._icon_provider is not None:
            registry = MenuRegistry()
            registry.register_menu(_MORE_MENU)
            registry.register_menu(_SORT_MENU)
            self._menu_presenter = QtMenuPresenter(
                registry=registry,
                theme_service=self._theme_service,
                icon_provider=self._icon_provider,
                action_provider=_ObjectListMenuActionProvider(self),
                translation_service=self._translation_service,
            )
            return self._menu_presenter.create_menu(_MORE_MENU_ID, parent=button)

        menu = QMenu(button)
        menu.setObjectName(f"menu.{_MORE_MENU_ID}")
        sort_menu = menu.addMenu(self._tr("object_list.menu.sort", "Sort"))
        sort_menu.setObjectName(f"menu.{_SORT_MENU_ID}")
        sort_icon = self._icon("object_list_sort")
        if sort_icon is not None:
            sort_menu.setIcon(sort_icon)
            menu.setIcon(sort_icon)

        group = QActionGroup(sort_menu)
        group.setExclusive(True)
        for item in _SORT_MENU.items:
            action_id = item.action_id
            mode = _SORT_ACTIONS.get(action_id or "")
            if action_id is None or mode is None:
                continue
            action = QAction(self._tr(item.label_key, item.label_source), group)
            action.setObjectName(f"menu.item.{action_id}")
            action.setCheckable(True)
            action.setChecked(mode is self._sort_mode)
            action.setData(action_id)
            if item.icon_id is not None:
                icon = self._icon(item.icon_id)
                if icon is not None:
                    action.setIcon(icon)
            action.triggered.connect(
                lambda _checked=False, selected_mode=mode: self.set_sort_mode(selected_mode)
            )
            sort_menu.addAction(action)
            self._fallback_sort_actions[mode] = action
        return menu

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

            for row in self._sorted_rows(grouped[kind_key]):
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
        if self._scene_query is None or self._domain_object_store is None:
            return []

        rows: list[_ObjectRow] = []
        for scene_index, object_id in enumerate(self._scene_query.list_objects()):
            if not self._domain_object_store.contains(object_id):
                continue
            payload = self._domain_object_store.get(object_id)
            kind_key = self._kind_key(payload)
            rows.append(
                _ObjectRow(
                    object_id=object_id,
                    display_name=self._display_name(object_id, payload),
                    kind_key=kind_key,
                    kind_label=self._kind_label(kind_key, payload),
                    scene_index=scene_index,
                    created_at=self._created_at(payload),
                )
            )
        return rows

    def _sorted_rows(self, rows: list[_ObjectRow]) -> list[_ObjectRow]:
        if self._sort_mode is ObjectListSortMode.ALPHABETICAL:
            return sorted(
                rows,
                key=lambda row: (
                    row.display_name.casefold(),
                    row.object_id.casefold(),
                ),
            )
        newest_first = self._sort_mode is ObjectListSortMode.NEWEST_FIRST
        return sorted(rows, key=lambda row: self._chronological_key(row, newest_first))

    @staticmethod
    def _chronological_key(row: _ObjectRow, newest_first: bool) -> tuple[bool, float, int, str]:
        if row.created_at is None:
            scene_index = -row.scene_index if newest_first else row.scene_index
            return (True, 0.0, scene_index, row.display_name.casefold())
        timestamp = row.created_at.timestamp()
        return (
            False,
            -timestamp if newest_first else timestamp,
            row.scene_index,
            row.display_name.casefold(),
        )

    @classmethod
    def _created_at(cls, payload: Any) -> datetime | None:
        owners = (
            payload,
            cls._safe_attribute(payload, "provenance"),
            cls._safe_attribute(payload, "metadata"),
        )
        attributes = (
            "created_at",
            "creation_timestamp",
            "import_timestamp",
            "imported_at",
        )
        for owner in owners:
            for attribute in attributes:
                value = cls._safe_attribute(owner, attribute)
                parsed = cls._parse_datetime(value)
                if parsed is not None:
                    return parsed
        return None

    @staticmethod
    def _parse_datetime(value: Any) -> datetime | None:
        if isinstance(value, datetime):
            if value.tzinfo is None:
                return value.replace(tzinfo=UTC)
            return value.astimezone(UTC)
        if isinstance(value, str):
            try:
                parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
            except ValueError:
                return None
            return ObjectListWidget._parse_datetime(parsed)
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
