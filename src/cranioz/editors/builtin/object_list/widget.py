"""Object list widget backed by the read-only Scene query."""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from PySide6.QtCore import QPoint, QSize, Qt, Signal
from PySide6.QtGui import QAction, QActionGroup, QIcon, QResizeEvent
from PySide6.QtWidgets import (
    QHBoxLayout,
    QHeaderView,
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
from cranioz.application.selection.contracts import SelectionServicePort
from cranioz.domain.scene.domain_object_store import DomainObjectStore
from cranioz.editors.builtin.object_list.context_actions import ObjectActionController
from cranioz.editors.builtin.object_list.context_menu import (
    CONTEXT_ACTIONS_BY_ID,
    OBJECT_CONTEXT_MENU,
    OBJECT_CONTEXT_MENU_ID,
)
from cranioz.editors.builtin.object_list.delegate import ObjectPropertyDelegate
from cranioz.editors.builtin.object_list.menus import ObjectListMenuActionProvider
from cranioz.editors.builtin.object_list.model import (
    _ACTION_GLYPHS,
    _COLOR_COLUMN,
    _FULL_PROPERTY_COLUMNS_MIN_WIDTH,
    _LOCK_COLUMN,
    _MORE_MENU_ID,
    _OBJECT_ID_ROLE,
    _OPACITY_COLUMN,
    _PROPERTY_COLUMN_COUNT,
    _SORT_MENU_ID,
    _TAGS_COLUMN,
    _VISIBILITY_COLUMN,
    MORE_MENU,
    SORT_MENU,
    ObjectListSortMode,
    ObjectRow,
)
from cranioz.editors.builtin.object_list.renderer import ObjectTreeRenderer
from cranioz.editors.builtin.object_list.row_provider import ObjectRowProvider
from cranioz.infrastructure.i18n.translation_service import TranslationService
from cranioz.ui.icons.provider import IconProvider
from cranioz.ui.icons.state import IconState
from cranioz.ui.menus import MenuItemKind, MenuRegistry, QtMenuPresenter
from cranioz.ui.theme.service import ThemeService

if TYPE_CHECKING:
    from cranioz.application.commands.dispatcher import CommandDispatcher

_logger = logging.getLogger(__name__)

__all__ = ["ObjectListSortMode", "ObjectListWidget"]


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
        command_dispatcher: CommandDispatcher | None = None,
        selection_service: SelectionServicePort | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._scene_query = scene_query
        self._domain_object_store = domain_object_store
        self._translation_service = translation_service
        self._icon_provider = icon_provider
        self._theme_service = theme_service
        self._command_dispatcher = command_dispatcher
        self._selection_service = selection_service
        self._items_by_object_id: dict[str, QTreeWidgetItem] = {}
        self._sort_mode = ObjectListSortMode.ALPHABETICAL
        self._more_menu: QMenu | None = None
        self._context_menu: QMenu | None = None
        self._menu_presenter: QtMenuPresenter | None = None
        self._fallback_sort_actions: dict[ObjectListSortMode, QAction] = {}
        self._fallback_context_actions: dict[str, QAction] = {}

        self._row_provider = ObjectRowProvider(
            scene_query=scene_query,
            domain_object_store=domain_object_store,
            translation_service=translation_service,
            theme_service=theme_service,
        )
        self._action_controller = ObjectActionController(
            parent=self,
            command_dispatcher=command_dispatcher,
            domain_object_store=domain_object_store,
            tr=self._tr,
            selected_object_id=self.selected_object_id,
            read_selected_flag=self._selected_property_flag,
            refresh=self.refresh,
        )
        self._renderer: ObjectTreeRenderer | None = None

        self.setObjectName("object_list_widget")
        self._build_ui()
        if self._theme_service is not None:
            self._theme_service.theme_changed.connect(self._on_theme_changed)
        if self._selection_service is not None:
            self._selection_service.selection_changed.connect(self._on_service_selection_changed)
        self.refresh()

    # ----- Public API ------------------------------------------------

    def refresh(self) -> None:
        """Rebuild the list from the current Scene membership."""
        selected_id = self.selected_object_id()
        rows = self._collect_rows()
        query = self._filter.text().strip().casefold()
        visible_rows = [row for row in rows if not query or self._row_provider.matches(row, query)]
        visible_rows = self._row_provider.sorted_rows(visible_rows, self._sort_mode)
        assert self._renderer is not None  # noqa: S101
        self._renderer.render(visible_rows, selected_id, len(rows))
        self._items_by_object_id = self._renderer.items_by_object_id
        _logger.debug("Object Manager refreshed: object_count=%d", len(self._items_by_object_id))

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

    def context_menu(self) -> QMenu | None:
        return self._context_menu

    def command_dispatcher(self) -> CommandDispatcher | None:
        return self._command_dispatcher

    def sort_mode(self) -> ObjectListSortMode:
        return self._sort_mode

    def set_sort_mode(self, mode: ObjectListSortMode) -> None:
        if self._sort_mode is mode:
            return
        self._sort_mode = mode
        _logger.info("Object Manager sort changed: mode=%s", mode.value)
        for action_mode, action in self._fallback_sort_actions.items():
            action.setChecked(action_mode is mode)
        self.refresh()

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
            assert self._renderer is not None  # noqa: S101
            item = self._renderer.first_object_item()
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
        tree = self._build_tree()
        root.addWidget(tree, 1)
        root.addWidget(self._build_empty_state(), 1)
        self._renderer = ObjectTreeRenderer(
            tree=tree,
            empty_label=self._empty,
            translation_service=self._translation_service,
            icon_provider=self._icon_provider,
            theme_service=self._theme_service,
        )

    def _build_header(self) -> QHBoxLayout:
        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        header.setSpacing(6)

        self._import_button = self._make_tool_button(
            "object_list_import",
            "object_list.action.import_objets",
            "Import objects",
            self._request_import,
        )
        self._import_button.setObjectName("object_list.import_objets")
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
        _logger.info("Object Manager import requested")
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
            registry.register_menu(MORE_MENU)
            registry.register_menu(SORT_MENU)
            registry.register_menu(OBJECT_CONTEXT_MENU)
            self._menu_presenter = QtMenuPresenter(
                registry=registry,
                theme_service=self._theme_service,
                icon_provider=self._icon_provider,
                action_provider=ObjectListMenuActionProvider(self),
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
        for item in SORT_MENU.items:
            action_id = item.action_id
            mode = self._sort_mode_for(action_id)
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

    @staticmethod
    def _sort_mode_for(action_id: str | None) -> ObjectListSortMode | None:
        mapping = {
            "object_list.sort.alphabetical": ObjectListSortMode.ALPHABETICAL,
            "object_list.sort.newest_first": ObjectListSortMode.NEWEST_FIRST,
            "object_list.sort.oldest_first": ObjectListSortMode.OLDEST_FIRST,
        }
        if action_id is None:
            return None
        return mapping.get(action_id)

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
        self._tree.setColumnCount(_PROPERTY_COLUMN_COUNT)
        self._tree.setHeaderLabels(
            (
                "",
                self._tr("object_list.property.visibility", "Visibility"),
                self._tr("object_list.property.color", "Color"),
                self._tr(
                    "object_list.property.manipulation_lock",
                    "Manipulation lock",
                ),
                self._tr("object_list.property.opacity", "Opacity"),
                self._tr("object_list.property.tags", "Tags"),
            )
        )
        self._tree.setHeaderHidden(True)
        self._tree.setRootIsDecorated(True)
        self._tree.setIndentation(12)
        self._tree.setUniformRowHeights(True)
        self._tree.setAlternatingRowColors(True)
        self._tree.setIconSize(QSize(16, 16))
        self._tree.setAllColumnsShowFocus(True)
        self._tree.setSelectionMode(QTreeWidget.SelectionMode.SingleSelection)
        self._tree.setAccessibleName(
            self._tr("object_list.tree.accessible_name", "Objects in the scene")
        )
        self._tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        header = self._tree.header()
        header.setStretchLastSection(False)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for column in (_VISIBILITY_COLUMN, _COLOR_COLUMN, _LOCK_COLUMN):
            header.setSectionResizeMode(column, QHeaderView.ResizeMode.Fixed)
            self._tree.setColumnWidth(column, 30)
        header.setSectionResizeMode(_OPACITY_COLUMN, QHeaderView.ResizeMode.Fixed)
        self._tree.setColumnWidth(_OPACITY_COLUMN, 64)
        header.setSectionResizeMode(_TAGS_COLUMN, QHeaderView.ResizeMode.Interactive)
        self._tree.setColumnWidth(_TAGS_COLUMN, 96)
        header.setMinimumSectionSize(24)
        self._tree.setItemDelegate(
            ObjectPropertyDelegate(
                theme_service=self._theme_service,
                parent=self._tree,
            )
        )
        self._tree.currentItemChanged.connect(self._on_current_item_changed)
        self._tree.itemDoubleClicked.connect(self._on_item_double_clicked)
        self._tree.customContextMenuRequested.connect(self._on_context_menu_requested)
        self._context_menu = self._create_context_menu(self._tree)
        self._update_property_column_visibility()
        return self._tree

    def _create_context_menu(self, parent: QWidget) -> QMenu:
        if self._menu_presenter is not None:
            return self._menu_presenter.create_menu(OBJECT_CONTEXT_MENU_ID, parent=parent)

        menu = QMenu(parent)
        menu.setObjectName(f"menu.{OBJECT_CONTEXT_MENU_ID}")
        for item in OBJECT_CONTEXT_MENU.items:
            if item.kind is MenuItemKind.SEPARATOR:
                menu.addSeparator()
                continue
            action_id = item.action_id
            context_action = CONTEXT_ACTIONS_BY_ID.get(action_id or "")
            if action_id is None or context_action is None:
                continue
            action = QAction(
                self._tr(context_action.label_key, context_action.label_source),
                menu,
            )
            action.setObjectName(f"menu.item.{action_id}")
            action.setData(action_id)
            icon = self._icon(context_action.icon_id)
            if icon is not None:
                action.setIcon(icon)
            action.triggered.connect(
                lambda _checked=False, selected=context_action: self._invoke_context_action(
                    selected
                )
            )
            menu.addAction(action)
            self._fallback_context_actions[action_id] = action
        menu.aboutToShow.connect(self._refresh_context_fallback_actions)
        return menu

    def _refresh_context_fallback_actions(self) -> None:
        for action_id, action in self._fallback_context_actions.items():
            context_action = CONTEXT_ACTIONS_BY_ID[action_id]
            state = self._action_controller.context_action_state(context_action)
            action.setText(
                state.label
                or self._tr(
                    context_action.label_key,
                    context_action.label_source,
                )
            )
            action.setEnabled(state.enabled)
            action.setVisible(state.visible)

    def _on_context_menu_requested(self, position: QPoint) -> None:
        item = self._tree.itemAt(position)
        if item is None or item.parent() is None:
            return
        self._tree.setCurrentItem(item)
        menu = self._context_menu
        if menu is None:
            return
        if self._menu_presenter is not None:
            self._menu_presenter.refresh(menu)
        menu.popup(self._tree.viewport().mapToGlobal(position))

    def _build_empty_state(self) -> QLabel:
        self._empty = QLabel()
        self._empty.setObjectName("object_list.empty")
        self._empty.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        self._empty.setWordWrap(True)
        self._empty.hide()
        return self._empty

    # ----- Compat wrappers ------------------------------------------

    def _collect_rows(self) -> list[ObjectRow]:
        return self._row_provider.collect_rows()

    def _sorted_rows(self, rows: list[ObjectRow]) -> list[ObjectRow]:
        return self._row_provider.sorted_rows(rows, self._sort_mode)

    # ----- Context actions ------------------------------------------

    def context_action_state(self, action: Any) -> Any:
        return self._action_controller.context_action_state(action)

    def context_action_label(self, action: Any) -> str:
        return self._action_controller.context_action_label(action)

    def invoke_context_action(self, action: Any) -> None:
        self._action_controller.invoke_context_action(action)

    def _context_action_state(self, action: Any) -> Any:
        return self.context_action_state(action)

    def _context_action_label(self, action: Any) -> str:
        return self.context_action_label(action)

    def _invoke_context_action(self, action: Any) -> None:
        self.invoke_context_action(action)

    def _selected_property_flag(self, column: int, role: int) -> bool | None:
        item = self._tree.currentItem()
        if item is None or item.parent() is None:
            return None
        value = item.data(column, role)
        return value if isinstance(value, bool) else None

    # ----- Utilities ------------------------------------------------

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

    # ----- Events ---------------------------------------------------

    def resizeEvent(self, event: QResizeEvent) -> None:  # noqa: N802
        super().resizeEvent(event)
        self._update_property_column_visibility()

    def _update_property_column_visibility(self) -> None:
        expanded = self.width() >= _FULL_PROPERTY_COLUMNS_MIN_WIDTH
        for column in (_OPACITY_COLUMN, _TAGS_COLUMN):
            self._tree.setColumnHidden(column, not expanded)

    def _on_filter_changed(self, _text: str) -> None:
        self.refresh()

    def _on_theme_changed(self, _theme: Any) -> None:
        self.refresh()

    def _on_current_item_changed(
        self,
        current: QTreeWidgetItem | None,
        _previous: QTreeWidgetItem | None,
    ) -> None:
        if current is None or current.parent() is None:
            self.selection_changed.emit(None)
            if self._selection_service is not None:
                self._selection_service.clear_selection()
            return
        value = current.data(0, _OBJECT_ID_ROLE)
        object_id = value if isinstance(value, str) else None
        self.selection_changed.emit(object_id)
        if self._selection_service is not None:
            self._selection_service.set_selected_object_id(object_id)

    def _on_service_selection_changed(self, object_id: object) -> None:
        """Sync tree selection when selection changes externally via service."""
        if object_id is None:
            self._tree.setCurrentItem(None)  # type: ignore[call-overload]
            return
        # Find the tree item matching this object_id and select it.
        item = self._items_by_object_id.get(str(object_id))
        if item is not None:
            self._tree.setCurrentItem(item)
            self._tree.scrollToItem(item)

    def _on_item_double_clicked(self, item: QTreeWidgetItem, _column: int) -> None:
        if item.parent() is None:
            return
        value = item.data(0, _OBJECT_ID_ROLE)
        if isinstance(value, str):
            self.object_activated.emit(value)
