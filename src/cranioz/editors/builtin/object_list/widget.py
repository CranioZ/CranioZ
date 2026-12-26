"""Object list widget backed by the read-only Scene query."""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from PySide6.QtCore import QItemSelectionModel, QPoint, QSize, Qt, Signal
from PySide6.QtGui import QAction, QActionGroup, QColor, QIcon, QResizeEvent
from PySide6.QtWidgets import (
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMenu,
    QScrollArea,
    QSplitter,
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
    OBJECT_TAG_CREATE_ACTION_ID,
    OBJECT_TAG_TOGGLE_ACTION_PREFIX,
    OBJECT_TAGS_SUBMENU_ID,
    ObjectContextAction,
)
from cranioz.editors.builtin.object_list.delegate import ObjectPropertyDelegate
from cranioz.editors.builtin.object_list.menus import ObjectListMenuActionProvider
from cranioz.editors.builtin.object_list.model import (
    _ACTION_GLYPHS,
    _COLOR_COLUMN,
    _COLOR_ROLE,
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
    object_mutated = Signal()
    selection_changed = Signal(object)
    material_editor_requested = Signal(str)
    object_properties_editor_requested = Signal(str)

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
        self._active_tag_filter: frozenset[str] = frozenset()
        self._tag_filter_button: QToolButton | None = None
        self._more_menu: QMenu | None = None
        self._context_menu: QMenu | None = None
        self._menu_presenter: QtMenuPresenter | None = None
        self._fallback_sort_actions: dict[ObjectListSortMode, QAction] = {}
        self._fallback_context_actions: dict[str, QAction] = {}
        self._fallback_submenus: dict[str, QAction] = {}
        self._fallback_dynamic_actions: dict[QMenu, list[QAction]] = {}
        self._last_selected_object_id: str | None = None
        self._suppress_selection_sync = False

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
            selected_object_ids=self.selected_object_ids,
            read_selected_flag=self._selected_property_flag,
            refresh=self.refresh,
            on_mutated=self.object_mutated.emit,
            scene_query=scene_query,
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
        selected_ids = self.selected_object_ids()
        rows = self._collect_rows()
        self._rebuild_tag_list(rows)

        visible_rows = [
            row
            for row in rows
            if not self._active_tag_filter or set(row.properties.tags) & self._active_tag_filter
        ]
        visible_rows = self._row_provider.sorted_rows(visible_rows, self._sort_mode)
        assert self._renderer is not None  # noqa: S101
        self._suppress_selection_sync = True
        try:
            self._renderer.render(visible_rows, selected_id, len(rows), selected_ids=selected_ids)
        finally:
            self._suppress_selection_sync = False
        self._items_by_object_id = self._renderer.items_by_object_id
        self._sync_selection()
        _logger.debug(
            "Object Manager refreshed: object_count=%d, tag_filter=%s",
            len(self._items_by_object_id),
            sorted(self._active_tag_filter),
        )
        self.updateGeometry()

    def selected_object_id(self) -> str | None:
        selected_ids = self.selected_object_ids()
        if not selected_ids:
            return None
        item = self._tree.currentItem()
        if item is not None:
            value = item.data(0, _OBJECT_ID_ROLE)
            if isinstance(value, str) and value in selected_ids:
                return value
        return selected_ids[0]

    def selected_object_ids(self) -> tuple[str, ...]:
        selected_ids: list[str] = []
        for item in self._tree.selectedItems():
            value = item.data(0, _OBJECT_ID_ROLE)
            if isinstance(value, str):
                selected_ids.append(value)
        return tuple(selected_ids)

    def tree_widget(self) -> QTreeWidget:
        return self._tree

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
        root.setContentsMargins(2, 2, 2, 2)
        root.setSpacing(0)

        splitter = QSplitter(Qt.Orientation.Vertical, self)
        splitter.setObjectName("object_list.splitter")
        splitter.setChildrenCollapsible(False)
        splitter.setHandleWidth(2)

        # Frame 1: botões de ação (header) — não redimensionável pelo usuário
        buttons_frame = self._build_buttons_frame()
        splitter.addWidget(buttons_frame)

        # Frame 2: lista de objetos (tree + empty state) — ocupa o restante
        list_frame = self._build_list_frame()
        splitter.addWidget(list_frame)

        # Frame 3: filtros (tag + busca) — redimensionável pelo usuário
        filters_frame = self._build_filters_frame()
        splitter.addWidget(filters_frame)

        root.addWidget(splitter)

        # Proporções iniciais: botões fixo, lista expande, filtros ajuste livre
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setStretchFactor(2, 0)

        # Altura fixa para o frame de botões (não redimensionável)
        buttons_frame.setFixedHeight(26)

        self._renderer = ObjectTreeRenderer(
            tree=self._tree,
            empty_label=self._empty,
            translation_service=self._translation_service,
            icon_provider=self._icon_provider,
            theme_service=self._theme_service,
        )

    def _build_buttons_frame(self) -> QWidget:
        frame = QWidget(self)
        frame.setObjectName("object_list.buttons_frame")
        layout = QHBoxLayout(frame)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)

        self._import_button = self._make_tool_button(
            "object_list_import",
            "object_list.action.import_objets",
            "Import objects",
            self._request_import,
        )
        self._import_button.setObjectName("object_list.import_objets")
        layout.addWidget(self._import_button)
        layout.addStretch(1)

        center_actions = QHBoxLayout()
        center_actions.setContentsMargins(0, 0, 0, 0)
        center_actions.setSpacing(2)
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
        layout.addLayout(center_actions)
        layout.addStretch(1)

        self._more_button = self._build_more_menu()
        layout.addWidget(self._more_button)
        return frame

    def _build_filters_frame(self) -> QWidget:
        frame = QWidget(self)
        frame.setObjectName("object_list.filters_frame")
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)

        tag_filter = self._build_tag_filter()
        layout.addWidget(tag_filter)

        return frame

    def _build_list_frame(self) -> QWidget:
        frame = QWidget(self)
        frame.setObjectName("object_list.list_frame")
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        tree = self._build_tree()
        layout.addWidget(tree, 1)

        empty_state = self._build_empty_state()
        layout.addWidget(empty_state, 0)

        return frame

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
        center_actions.setSpacing(2)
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

    def _derive_tag_palette(self) -> list[QColor]:
        """Derive pastel tag colors from existing tokens (no new tokens)."""
        if self._theme_service is not None:
            c = self._theme_service.tokens().colors
            base_colors = [
                QColor(c.feedback_success),  # green
                QColor(c.feedback_warning),  # yellow/amber
                QColor(c.feedback_information),  # blue
            ]
            bg = QColor(c.background_panel)
        else:
            # Fallback colors for test environments without theme service
            # Dark theme approximations
            base_colors = [
                QColor("#68A88A"),  # feedback_success
                QColor("#C89B52"),  # feedback_warning
                QColor("#7EB0D8"),  # feedback_information
            ]
            bg = QColor("#2A3038")  # background_panel (dark)
        pastels = []
        for bc in base_colors:
            # Blend with background_panel for pastel effect
            r = int(bc.red() * 0.3 + bg.red() * 0.7)
            g = int(bc.green() * 0.3 + bg.green() * 0.7)
            b = int(bc.blue() * 0.3 + bg.blue() * 0.7)
            pastels.append(QColor(r, g, b))
        return pastels

    def _build_tag_filter(self) -> QWidget:
        """Build the visible tag filter with colored rows and filter field."""
        container = QWidget(self)
        container.setObjectName("object_list.tag_filter")
        layout = QVBoxLayout(container)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)

        # Scrollable tag rows area
        self._tag_scroll = QScrollArea(container)
        self._tag_scroll.setWidgetResizable(True)
        self._tag_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._tag_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self._tag_scroll.setFixedHeight(120)
        self._tag_scroll.setObjectName("object_list.tag_filter.scroll")

        self._tag_container = QWidget()
        self._tag_container.setObjectName("object_list.tag_filter.container")
        self._tag_layout = QVBoxLayout(self._tag_container)
        self._tag_layout.setContentsMargins(0, 0, 0, 0)
        self._tag_layout.setSpacing(2)
        self._tag_scroll.setWidget(self._tag_container)
        layout.addWidget(self._tag_scroll)

        # Filter tags field (filters the tag list itself)
        self._tag_search = QLineEdit()
        self._tag_search.setObjectName("object_list.tag_filter.search")
        placeholder = self._tr("object_list.tag_filter.search_placeholder", "Filtrar etiquetas")
        self._tag_search.setPlaceholderText(placeholder)
        self._tag_search.setClearButtonEnabled(True)
        self._tag_search.setFixedHeight(28)
        accessible = self._tr("object_list.tag_filter.search_accessible", "Filter tags")
        self._tag_search.setAccessibleName(accessible)
        icon = self._icon("object_list_search")
        if icon is not None:
            self._tag_search.addAction(icon, QLineEdit.ActionPosition.LeadingPosition)
        self._tag_search.textChanged.connect(self._on_tag_search_changed)
        layout.addWidget(self._tag_search)

        # Initialize tag palette
        self._tag_palette = self._derive_tag_palette()

        return container

    def _rebuild_tag_list(self, rows: list[ObjectRow]) -> None:
        """Rebuild the visible tag buttons from available tags."""
        # Clear existing buttons
        for i in reversed(range(self._tag_layout.count())):
            item = self._tag_layout.takeAt(i)
            if item is not None:
                widget = item.widget()
                if widget is not None:
                    widget.deleteLater()

        available_tags = ObjectRowProvider.available_tags(rows)
        all_tags = ["Todos", *list(available_tags)]

        # Apply search filter
        has_search = hasattr(self, "_tag_search")
        search_text = self._tag_search.text().strip().lower() if has_search else ""
        if search_text:
            filtered_tags = [t for t in all_tags if search_text in t.lower()]
            if "Todos" in filtered_tags:
                filtered_tags.remove("Todos")
                filtered_tags = ["Todos", *filtered_tags]
        else:
            filtered_tags = all_tags

        self._tag_buttons: dict[str, QToolButton] = {}

        is_dark = self._theme_service is not None and self._theme_service.theme().value == "dark"
        text_color = self._theme_service.color("text_primary") if self._theme_service else "#FFFFFF"

        for idx, tag in enumerate(filtered_tags):
            btn = QToolButton(self._tag_container)
            btn.setCheckable(True)
            # "Todos" is checked when no specific tags are selected (empty filter = show all)
            if tag == "Todos":
                btn.setChecked(not self._active_tag_filter)
            else:
                btn.setChecked(tag in self._active_tag_filter)
            btn.setText(tag)
            btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setFixedHeight(28)
            btn.setObjectName(f"object_list.tag_filter.btn.{tag}")

            if tag == "Todos":
                color = self._tag_palette[0]
            else:
                color = self._tag_palette[(idx - 1) % len(self._tag_palette)]
            style = self._tag_button_style(color, text_color, is_dark, tag == "Todos")
            btn.setStyleSheet(style)
            btn.clicked.connect(lambda checked, t=tag: self._on_tag_button_clicked(t, checked))
            self._tag_layout.addWidget(btn)
            self._tag_buttons[tag] = btn

        self._tag_layout.addStretch(1)

    def _tag_button_style(
        self, color: QColor, text_color: str, is_dark: bool, is_todos: bool
    ) -> str:
        """Generate QSS style for a tag button."""
        bg = color.name()
        border = color.darker(120).name()
        sel_bg = color.lighter(110).name() if is_dark else color.darker(110).name()
        sel_border = color.name()
        hover_bg = color.lighter(105).name()

        if is_todos:
            return f"""
                QToolButton {{
                    background-color: {bg};
                    color: {text_color};
                    border: 1px solid {border};
                    border-radius: 4px;
                    padding: 2px 8px;
                    text-align: center;
                }}
                QToolButton:checked {{
                    background-color: {sel_bg};
                    border: 2px solid {sel_border};
                    font-weight: bold;
                }}
                QToolButton:hover {{
                    background-color: {hover_bg};
                }}
            """
        return f"""
            QToolButton {{
                background-color: {bg};
                color: {text_color};
                border: 1px solid {border};
                border-radius: 4px;
                padding: 2px 8px;
                text-align: center;
            }}
            QToolButton:checked {{
                background-color: {sel_bg};
                border: 2px solid {sel_border};
            }}
            QToolButton:hover {{
                background-color: {hover_bg};
            }}
        """

    def _on_tag_search_changed(self, text: str) -> None:
        """Rebuild tag list when search text changes (preserves active selection)."""
        # We need current rows - get them from the renderer or collect again
        rows = self._collect_rows()
        self._rebuild_tag_list(rows)

    def _on_tag_button_clicked(self, tag: str, checked: bool) -> None:
        """Handle tag button click.

        - "Todos": always means "show all" (clear filter). Clicking it again keeps showing all.
        - Specific tag: toggle inclusion in filter. When filter becomes empty, "Todos" is checked.
        """
        if tag == "Todos":
            todos_btn = self._tag_buttons.get("Todos")
            if checked:
                # Select "Todos" -> clear all other tags
                self._active_tag_filter = frozenset()
                for t, btn in self._tag_buttons.items():
                    if t != "Todos":
                        btn.blockSignals(True)
                        btn.setChecked(False)
                        btn.blockSignals(False)
            else:
                # User clicked "Todos" to uncheck -> treat as "show all" (same as checking)
                # Re-check "Todos" without triggering another click event
                if todos_btn is not None:
                    todos_btn.blockSignals(True)
                    todos_btn.setChecked(True)
                    todos_btn.blockSignals(False)
                # Keep empty filter (show all)
                self._active_tag_filter = frozenset()
        else:
            current = set(self._active_tag_filter)
            if checked:
                current.add(tag)
                # Uncheck "Todos" if it was checked
                if "Todos" in self._tag_buttons:
                    self._tag_buttons["Todos"].blockSignals(True)
                    self._tag_buttons["Todos"].setChecked(False)
                    self._tag_buttons["Todos"].blockSignals(False)
            else:
                current.discard(tag)
                # If no tags selected, re-check "Todos"
                if not current and "Todos" in self._tag_buttons:
                    self._tag_buttons["Todos"].blockSignals(True)
                    self._tag_buttons["Todos"].setChecked(True)
                    self._tag_buttons["Todos"].blockSignals(False)
            self._active_tag_filter = frozenset(current)

        self.refresh()

    # Kept for compatibility with any external calls (no-op now)
    def _update_tag_filter_button_text(self) -> None:
        pass

    # Kept for compatibility (no-op)
    def _sync_tag_checkboxes(self) -> None:
        pass

    # Kept for compatibility (no-op)
    def _on_tag_menu_hidden(self) -> None:
        pass

    # Kept for compatibility (no-op)
    def _deselect_all_tags(self) -> None:
        self._active_tag_filter = frozenset()
        if "Todos" in getattr(self, "_tag_buttons", {}):
            self._tag_buttons["Todos"].setChecked(True)
            for t, btn in self._tag_buttons.items():
                if t != "Todos":
                    btn.setChecked(False)
        self.refresh()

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
        self._tree.setSelectionMode(QTreeWidget.SelectionMode.ExtendedSelection)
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
        self._tree.itemSelectionChanged.connect(self._on_tree_selection_changed)
        self._tree.itemClicked.connect(self._on_item_clicked)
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
            if item.kind is MenuItemKind.SUBMENU:
                self._add_fallback_submenu(menu, item)
                continue
            action_id = item.action_id
            context_action = CONTEXT_ACTIONS_BY_ID.get(action_id or "")
            if action_id is None or context_action is None:
                continue
            action = self._create_fallback_context_action(menu, context_action)
            menu.addAction(action)
        menu.aboutToShow.connect(self._refresh_context_fallback_actions)
        return menu

    def _create_fallback_context_action(
        self,
        menu: QMenu,
        context_action: ObjectContextAction,
    ) -> QAction:
        action_id = context_action.action_id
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
            lambda _checked=False, selected=context_action: self._invoke_context_action(selected)
        )
        self._fallback_context_actions[action_id] = action
        return action

    def _add_fallback_submenu(self, menu: QMenu, item: Any) -> None:
        submenu = QMenu(menu)
        submenu.setObjectName(f"menu.inline.{item.id}")
        submenu.setTitle(self._tr(item.label_key, item.label_source))
        icon = self._icon(item.icon_id) if item.icon_id else None
        if icon is not None:
            submenu.setIcon(icon)
        for child in item.children:
            if child.kind is MenuItemKind.SEPARATOR:
                submenu.addSeparator()
                continue
            action_id = child.action_id
            context_action = CONTEXT_ACTIONS_BY_ID.get(action_id or "")
            if action_id is None or context_action is None:
                continue
            submenu.addAction(self._create_fallback_context_action(submenu, context_action))
        if item.id == OBJECT_TAGS_SUBMENU_ID:
            submenu.aboutToShow.connect(lambda target=submenu: self._refresh_fallback_tags(target))
        submenu_action = menu.addMenu(submenu)
        submenu_action.setObjectName(f"menu.item.{item.id}")
        self._fallback_submenus[item.id] = submenu_action

    def _refresh_fallback_tags(self, submenu: QMenu) -> None:
        for action in self._fallback_dynamic_actions.pop(submenu, []):
            submenu.removeAction(action)
            action.setParent(None)
            action.deleteLater()
        tags = self._action_controller.selected_object_tags()
        if not tags:
            return
        dynamic_actions: list[QAction] = [submenu.addSeparator()]
        for index, tag in enumerate(tags, start=1):
            action = QAction(tag, submenu)
            action.setObjectName(f"menu.item.object_list.object.tags.item.{index}")
            action.setData(f"{OBJECT_TAG_TOGGLE_ACTION_PREFIX}{tag}")
            action.setCheckable(True)
            action.setChecked(tag in self._action_controller.selected_object_tags())
            action.triggered.connect(
                lambda _checked=False, value=tag: self._action_controller.invoke_tag_action(value)
            )
            submenu.addAction(action)
            dynamic_actions.append(action)
        self._fallback_dynamic_actions[submenu] = dynamic_actions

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
        tags_submenu_action = self._fallback_submenus.get(OBJECT_TAGS_SUBMENU_ID)
        if tags_submenu_action is not None:
            create_action = CONTEXT_ACTIONS_BY_ID[OBJECT_TAG_CREATE_ACTION_ID]
            state = self._action_controller.context_action_state(create_action)
            tags_submenu_action.setEnabled(state.enabled)
            tags_submenu_action.setVisible(state.visible)

    def _on_context_menu_requested(self, position: QPoint) -> None:
        item = self._tree.itemAt(position) if position.x() >= 0 and position.y() >= 0 else None
        if item is not None:
            if item.parent() is None:
                # Category header: select all children (Opção 2)
                self._select_category_children(item)
            elif item.isSelected():
                selection_model = self._tree.selectionModel()
                selection_model.setCurrentIndex(
                    self._tree.indexFromItem(item),
                    QItemSelectionModel.SelectionFlag.NoUpdate,
                )
                self._sync_selection()
            else:
                # Select the clicked item exclusively so context actions
                # (copy, duplicate, delete, ...) apply to it.
                self._suppress_selection_sync = True
                try:
                    self._tree.clearSelection()
                    self._tree.setCurrentItem(item)
                    item.setSelected(True)
                finally:
                    self._suppress_selection_sync = False
                self._sync_selection()
        self._popup_context_menu(self._tree.viewport(), position)

    def _select_category_children(self, category_item: QTreeWidgetItem) -> None:
        """Select all child objects of a category header (Opção 2)."""
        self._suppress_selection_sync = True
        try:
            self._tree.clearSelection()
            for i in range(category_item.childCount()):
                child = category_item.child(i)
                if child is not None:
                    child.setSelected(True)
        finally:
            self._suppress_selection_sync = False
        self._sync_selection()

    def _on_empty_context_menu_requested(self, position: QPoint) -> None:
        self._popup_context_menu(self._empty, position)

    def _popup_context_menu(self, anchor: QWidget, position: QPoint) -> None:
        menu = self._context_menu
        if menu is None:
            return
        if self._menu_presenter is not None:
            self._menu_presenter.refresh(menu)
        local_position = position
        if local_position.x() < 0 or local_position.y() < 0:
            local_position = anchor.rect().center()
        menu.popup(anchor.mapToGlobal(local_position))

    def _build_empty_state(self) -> QLabel:
        self._empty = QLabel()
        self._empty.setObjectName("object_list.empty")
        self._empty.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        self._empty.setWordWrap(True)
        self._empty.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self._empty.customContextMenuRequested.connect(self._on_empty_context_menu_requested)
        self._empty.hide()
        return self._empty

    # ----- Compat wrappers ------------------------------------------

    def _collect_rows(self) -> list[ObjectRow]:
        return self._row_provider.collect_rows()

    def _sorted_rows(self, rows: list[ObjectRow]) -> list[ObjectRow]:
        return self._row_provider.sorted_rows(rows, self._sort_mode)

    # ----- Context actions ------------------------------------------

    def selected_object_tags(self) -> tuple[str, ...]:
        return self._action_controller.selected_object_tags()

    def tag_action_state(self, tag: str) -> Any:
        return self._action_controller.tag_action_state(tag)

    def invoke_tag_action(self, tag: str) -> None:
        self._action_controller.invoke_tag_action(tag)

    def context_action_state(self, action: Any) -> Any:
        return self._action_controller.context_action_state(action)

    def context_action_label(self, action: Any) -> str:
        return self._action_controller.context_action_label(action)

    def invoke_context_action(self, action: Any) -> None:
        if isinstance(action, ObjectContextAction):
            if action.action_id == "object_list.object.import":
                self.import_requested.emit()
                return
            if action.action_id == "object_list.object.material":
                self._emit_selected_editor_request(self.material_editor_requested)
                return
            if action.action_id == "object_list.object.properties":
                self._emit_selected_editor_request(self.object_properties_editor_requested)
                return
        self._action_controller.invoke_context_action(action)

    def _emit_selected_editor_request(self, signal: Any) -> None:
        object_ids = self.selected_object_ids()
        if len(object_ids) != 1:
            return
        signal.emit(object_ids[0])

    def _context_action_state(self, action: Any) -> Any:
        return self.context_action_state(action)

    def _context_action_label(self, action: Any) -> str:
        return self.context_action_label(action)

    def _invoke_context_action(self, action: Any) -> None:
        if action.action_id == "object_list.object.import":
            self.import_requested.emit()
            return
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

    def _on_theme_changed(self, _theme: Any) -> None:
        self.refresh()

    def _on_current_item_changed(
        self,
        current: QTreeWidgetItem | None,
        _previous: QTreeWidgetItem | None,
    ) -> None:
        if self._suppress_selection_sync:
            return
        if current is None and self._tree.selectedItems():
            self._tree.clearSelection()

    def _on_tree_selection_changed(self) -> None:
        self._sync_selection()

    def _sync_selection(self) -> None:
        if self._suppress_selection_sync:
            return
        object_id = self.selected_object_id()
        if object_id == self._last_selected_object_id:
            return
        self._last_selected_object_id = object_id
        self.selection_changed.emit(object_id)
        if self._selection_service is None:
            return
        if object_id is None:
            self._selection_service.clear_selection()
        else:
            self._selection_service.set_selected_object_id(object_id)

    def _on_service_selection_changed(self, object_id: object) -> None:
        """Sync tree selection when selection changes externally via service."""
        if object_id is None:
            if self.selected_object_id() is None and not self._tree.selectedItems():
                return
            self._suppress_selection_sync = True
            try:
                self._tree.setCurrentItem(None)  # type: ignore[call-overload]
                self._tree.clearSelection()
            finally:
                self._suppress_selection_sync = False
            self._sync_selection()
            return
        target_id = str(object_id)
        if target_id == self.selected_object_id():
            return
        # Find the tree item matching this object_id and select it.
        item = self._items_by_object_id.get(target_id)
        if item is not None:
            self._suppress_selection_sync = True
            try:
                self._tree.clearSelection()
                self._tree.setCurrentItem(item)
                self._tree.scrollToItem(item)
            finally:
                self._suppress_selection_sync = False
            self._sync_selection()

    def _on_item_clicked(self, item: QTreeWidgetItem, column: int) -> None:
        if item.parent() is None:
            # Category header: select all children (Opção 2)
            if column == 0:
                self._select_category_children(item)
            return
        value = item.data(0, _OBJECT_ID_ROLE)
        if not isinstance(value, str):
            return
        if column == _VISIBILITY_COLUMN:
            self._action_controller.toggle_visibility(value)
        elif column == _LOCK_COLUMN:
            self._action_controller.toggle_lock(value)
        elif column == _COLOR_COLUMN:
            current = item.data(_COLOR_COLUMN, _COLOR_ROLE)
            self._action_controller.pick_color(
                value,
                current if isinstance(current, str) else None,
            )

    def _on_item_double_clicked(self, item: QTreeWidgetItem, _column: int) -> None:
        if item.parent() is None:
            return
        value = item.data(0, _OBJECT_ID_ROLE)
        if isinstance(value, str):
            self.object_activated.emit(value)
