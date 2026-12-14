"""Object list widget backed by the read-only Scene query."""

from __future__ import annotations

import logging
import uuid
from collections import defaultdict
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from typing import TYPE_CHECKING, Any
from zlib import crc32

from PySide6.QtCore import QPoint, QRectF, QSize, Qt, Signal
from PySide6.QtGui import (
    QAction,
    QActionGroup,
    QColor,
    QFont,
    QFontMetrics,
    QIcon,
    QPainter,
    QPalette,
    QResizeEvent,
)
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMenu,
    QMessageBox,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QToolButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from cranioz.application.scene.commands.scene_commands import (
    DeleteObjectCommand,
    DuplicateObjectCommand,
    RenameObjectCommand,
    SetObjectLockCommand,
    SetObjectVisibilityCommand,
)
from cranioz.application.scene.scene_query import SceneQuery
from cranioz.domain.geometry.mesh import Mesh
from cranioz.domain.imaging.volume import Volume
from cranioz.domain.scene.domain_object_store import DomainObjectStore, StoredObject
from cranioz.editors.builtin.object_list.context_menu import (
    CONTEXT_ACTIONS_BY_ID,
    OBJECT_CONTEXT_MENU,
    OBJECT_CONTEXT_MENU_ID,
    ObjectContextAction,
)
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

if TYPE_CHECKING:
    from cranioz.application.commands.dispatcher import CommandDispatcher

_logger = logging.getLogger(__name__)

_OBJECT_ID_ROLE = int(Qt.ItemDataRole.UserRole)
_VISIBILITY_ROLE = _OBJECT_ID_ROLE + 1
_COLOR_ROLE = _OBJECT_ID_ROLE + 2
_LOCKED_ROLE = _OBJECT_ID_ROLE + 3
_OPACITY_ROLE = _OBJECT_ID_ROLE + 4
_TAGS_ROLE = _OBJECT_ID_ROLE + 5
_VISIBILITY_COLUMN = 1
_COLOR_COLUMN = 2
_LOCK_COLUMN = 3
_OPACITY_COLUMN = 4
_TAGS_COLUMN = 5
_PROPERTY_COLUMN_COUNT = 6
_FULL_PROPERTY_COLUMNS_MIN_WIDTH = 560
_PROPERTY_CONTAINERS = (
    "properties",
    "display_properties",
    "presentation",
    "display",
    "metadata",
)
_DEFAULT_COLOR_TOKENS = (
    "interactive_default",
    "interactive_hover",
    "feedback_information",
    "feedback_warning",
    "text_secondary",
)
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
class _ObjectDisplayProperties:
    visible: bool
    color: str
    manipulation_locked: bool
    opacity: float
    tags: tuple[str, ...]


@dataclass(frozen=True)
class _ObjectRow:
    object_id: str
    display_name: str
    kind_key: str
    kind_label: str
    scene_index: int
    created_at: datetime | None
    properties: _ObjectDisplayProperties


class _ObjectPropertyDelegate(QStyledItemDelegate):
    """Paint compact read-only object property values in the tree."""

    def __init__(
        self,
        *,
        theme_service: ThemeService | None,
        parent: QWidget,
    ) -> None:
        super().__init__(parent)
        self._theme_service = theme_service
        self._parent = parent

    def paint(
        self,
        painter: QPainter,
        option: QStyleOptionViewItem,
        index: Any,
    ) -> None:
        column = index.column()
        if column not in (
            _VISIBILITY_COLUMN,
            _COLOR_COLUMN,
            _LOCK_COLUMN,
            _OPACITY_COLUMN,
            _TAGS_COLUMN,
        ):
            super().paint(painter, option, index)
            return

        self._paint_cell_background(painter, option, index)
        if column in (_VISIBILITY_COLUMN, _LOCK_COLUMN):
            self._paint_icon(painter, option, index)
        elif column == _COLOR_COLUMN:
            self._paint_color(painter, option, index)
        elif column == _OPACITY_COLUMN:
            self._paint_opacity(painter, option, index)
        else:
            self._paint_tags(painter, option, index)

    def _paint_cell_background(
        self,
        painter: QPainter,
        option: QStyleOptionViewItem,
        index: Any,
    ) -> None:
        cell_option = QStyleOptionViewItem(option)
        self.initStyleOption(cell_option, index)
        cell_option.text = ""
        cell_option.icon = QIcon()
        widget = cell_option.widget
        style = widget.style() if widget is not None else QApplication.style()
        style.drawControl(
            QStyle.ControlElement.CE_ItemViewItem,
            cell_option,
            painter,
            widget,
        )

    @staticmethod
    def _paint_icon(
        painter: QPainter,
        option: QStyleOptionViewItem,
        index: Any,
    ) -> None:
        icon = index.data(Qt.ItemDataRole.DecorationRole)
        if not isinstance(icon, QIcon):
            return
        size = min(16, option.rect.width() - 4, option.rect.height() - 4)
        if size <= 0:
            return
        center = option.rect.center()
        target = QRectF(
            center.x() - size / 2,
            center.y() - size / 2,
            size,
            size,
        )
        icon.paint(painter, target.toRect(), Qt.AlignmentFlag.AlignCenter)

    def _paint_color(
        self,
        painter: QPainter,
        option: QStyleOptionViewItem,
        index: Any,
    ) -> None:
        color = QColor(index.data(_COLOR_ROLE))
        if not color.isValid():
            return

        size = min(16, option.rect.width() - 4, option.rect.height() - 4)
        if size <= 0:
            return
        center = option.rect.center()
        swatch = QRectF(
            center.x() - size / 2,
            center.y() - size / 2,
            size,
            size,
        )
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setPen(self._theme_color("border_default", QPalette.ColorRole.Mid))
        painter.setBrush(color)
        painter.drawRoundedRect(swatch, 2, 2)
        painter.restore()

    def _paint_opacity(
        self,
        painter: QPainter,
        option: QStyleOptionViewItem,
        index: Any,
    ) -> None:
        value = index.data(_OPACITY_ROLE)
        try:
            opacity = min(1.0, max(0.0, float(value)))
        except (TypeError, ValueError):
            return

        groove = QRectF(
            option.rect.left() + 5,
            option.rect.center().y() - 1,
            max(1, option.rect.width() - 10),
            2,
        )
        active_width = groove.width() * opacity
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(self._theme_color("border_default", QPalette.ColorRole.Mid))
        painter.drawRoundedRect(groove, 1, 1)
        painter.setBrush(self._theme_color("interactive_default", QPalette.ColorRole.Highlight))
        painter.drawRoundedRect(
            QRectF(groove.left(), groove.top(), active_width, groove.height()),
            1,
            1,
        )
        handle_size = 8
        painter.setBrush(self._theme_color("text_primary", QPalette.ColorRole.Text))
        painter.drawEllipse(
            QRectF(
                groove.left() + active_width - handle_size / 2,
                groove.center().y() - handle_size / 2,
                handle_size,
                handle_size,
            )
        )
        painter.restore()

    def _paint_tags(
        self,
        painter: QPainter,
        option: QStyleOptionViewItem,
        index: Any,
    ) -> None:
        raw_tags = index.data(_TAGS_ROLE)
        tags = tuple(raw_tags) if isinstance(raw_tags, (list, tuple)) else ()
        if not tags:
            self._paint_text(painter, option, index)
            return

        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        font_metrics = QFontMetrics(option.font)
        chip_height = min(18, option.rect.height() - 6)
        x = option.rect.left() + 4
        right = option.rect.right() - 4
        for tag in tags:
            remaining = right - x
            if remaining < 16:
                break
            text = font_metrics.elidedText(str(tag), Qt.TextElideMode.ElideRight, remaining - 10)
            chip_width = min(remaining, font_metrics.horizontalAdvance(text) + 10)
            chip = QRectF(
                x,
                option.rect.center().y() - chip_height / 2,
                chip_width,
                chip_height,
            )
            painter.setPen(self._theme_color("border_default", QPalette.ColorRole.Mid))
            painter.setBrush(
                self._theme_color("background_input", QPalette.ColorRole.AlternateBase)
            )
            painter.drawRoundedRect(chip, 3, 3)
            painter.setPen(self._text_color(option))
            painter.drawText(chip, Qt.AlignmentFlag.AlignCenter, text)
            x += chip_width + 4
        painter.restore()

    def _paint_text(
        self,
        painter: QPainter,
        option: QStyleOptionViewItem,
        index: Any,
    ) -> None:
        painter.save()
        painter.setPen(self._text_color(option))
        painter.drawText(
            option.rect.adjusted(4, 0, -4, 0),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            str(index.data(Qt.ItemDataRole.DisplayRole) or ""),
        )
        painter.restore()

    def _text_color(self, option: QStyleOptionViewItem) -> QColor:
        if option.state & QStyle.StateFlag.State_Selected:
            return option.palette.color(QPalette.ColorRole.HighlightedText)
        return self._theme_color("text_secondary", QPalette.ColorRole.Text)

    def _theme_color(self, token: str, fallback: QPalette.ColorRole) -> QColor:
        if self._theme_service is not None:
            return QColor(self._theme_service.color(token))
        return self._parent.palette().color(fallback)


class _ObjectListMenuActionProvider:
    """Expose object-list state and actions to the shared menu presentation."""

    def __init__(self, owner: ObjectListWidget) -> None:
        self._owner = owner

    def state(self, action_id: str) -> MenuActionState:
        mode = _SORT_ACTIONS.get(action_id)
        if mode is not None:
            return MenuActionState(checked=self._owner.sort_mode() is mode)
        context_action = CONTEXT_ACTIONS_BY_ID.get(action_id)
        if context_action is not None:
            return self._owner._context_action_state(context_action)
        raise MenuActionNotFoundError(action_id)

    def invoke(self, action_id: str) -> None:
        mode = _SORT_ACTIONS.get(action_id)
        if mode is not None:
            self._owner.set_sort_mode(mode)
            return
        context_action = CONTEXT_ACTIONS_BY_ID.get(action_id)
        if context_action is not None:
            self._owner._invoke_context_action(context_action)
            return
        raise MenuActionNotFoundError(action_id)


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
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._scene_query = scene_query
        self._domain_object_store = domain_object_store
        self._translation_service = translation_service
        self._icon_provider = icon_provider
        self._theme_service = theme_service
        self._command_dispatcher = command_dispatcher
        self._items_by_object_id: dict[str, QTreeWidgetItem] = {}
        self._sort_mode = ObjectListSortMode.ALPHABETICAL
        self._more_menu: QMenu | None = None
        self._context_menu: QMenu | None = None
        self._menu_presenter: QtMenuPresenter | None = None
        self._fallback_sort_actions: dict[ObjectListSortMode, QAction] = {}
        self._fallback_context_actions: dict[str, QAction] = {}

        self.setObjectName("object_list_widget")
        self._build_ui()
        if self._theme_service is not None:
            self._theme_service.theme_changed.connect(self._on_theme_changed)
        self.refresh()

    # ----- Public API ------------------------------------------------

    def refresh(self) -> None:
        """Rebuild the list from the current Scene membership."""
        selected_id = self.selected_object_id()
        self._render(selected_id)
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
            registry.register_menu(_MORE_MENU)
            registry.register_menu(_SORT_MENU)
            registry.register_menu(OBJECT_CONTEXT_MENU)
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
            _ObjectPropertyDelegate(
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
            state = self._context_action_state(context_action)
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
            group_item = QTreeWidgetItem([self._group_label(kind_key), "", "", "", "", ""])
            group_item.setFlags(
                group_item.flags() & ~Qt.ItemFlag.ItemIsSelectable & ~Qt.ItemFlag.ItemIsDragEnabled
            )
            group_font = group_item.font(0)
            group_font.setWeight(QFont.Weight.DemiBold)
            group_item.setFont(0, group_font)
            self._tree.addTopLevelItem(group_item)

            for row in self._sorted_rows(grouped[kind_key]):
                object_item = QTreeWidgetItem([row.display_name, "", "", "", "", ""])
                object_item.setData(0, _OBJECT_ID_ROLE, row.object_id)
                self._apply_properties(object_item, row)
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
                        visibility=self._visibility_label(row.properties.visible),
                        color=row.properties.color.upper(),
                        manipulation=self._lock_label(row.properties.manipulation_locked),
                        opacity=f"{round(row.properties.opacity * 100)}%",
                        tags=self._tags_text(row.properties.tags),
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

    def _apply_properties(
        self,
        item: QTreeWidgetItem,
        row: _ObjectRow,
    ) -> None:
        properties = row.properties
        item.setData(_VISIBILITY_COLUMN, _VISIBILITY_ROLE, properties.visible)
        item.setData(_COLOR_COLUMN, _COLOR_ROLE, properties.color)
        item.setData(
            _LOCK_COLUMN,
            _LOCKED_ROLE,
            properties.manipulation_locked,
        )
        item.setData(_OPACITY_COLUMN, _OPACITY_ROLE, properties.opacity)
        item.setData(_TAGS_COLUMN, _TAGS_ROLE, list(properties.tags))

        visibility_label = self._visibility_label(properties.visible)
        self._set_property_icon(
            item,
            _VISIBILITY_COLUMN,
            "object_list_visibility_on" if properties.visible else "object_list_visibility_off",
            visibility_label,
        )
        item.setText(_COLOR_COLUMN, properties.color.upper())
        item.setToolTip(_COLOR_COLUMN, properties.color.upper())

        lock_label = self._lock_label(properties.manipulation_locked)
        self._set_property_icon(
            item,
            _LOCK_COLUMN,
            "object_list_lock" if properties.manipulation_locked else "object_list_unlock",
            lock_label,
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
            item.setTextAlignment(
                column,
                Qt.AlignmentFlag.AlignCenter,
            )

    def _set_property_icon(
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

    def _visibility_label(self, visible: bool) -> str:
        if visible:
            return self._tr("object_list.property.visible", "Visible")
        return self._tr("object_list.property.hidden", "Hidden")

    def _lock_label(self, locked: bool) -> str:
        if locked:
            return self._tr("object_list.property.locked", "Locked")
        return self._tr("object_list.property.unlocked", "Unlocked")

    def _context_action_state(self, action: ObjectContextAction) -> MenuActionState:
        return MenuActionState(
            enabled=self.selected_object_id() is not None,
            shortcut=action.shortcut or None,
            label=self._context_action_label(action),
        )

    def _context_action_label(self, action: ObjectContextAction) -> str:
        visibility = self._selected_property_flag(_VISIBILITY_COLUMN, _VISIBILITY_ROLE)
        if action.action_id == "object_list.object.toggle_visibility" and visibility is not None:
            if visibility:
                return self._tr("object_list.menu.hide", "Hide")
            return self._tr("object_list.menu.show", "Show")
        locked = self._selected_property_flag(_LOCK_COLUMN, _LOCKED_ROLE)
        if action.action_id == "object_list.object.toggle_lock" and locked is not None:
            if locked:
                return self._tr("object_list.menu.unlock", "Unlock")
            return self._tr("object_list.menu.lock", "Lock")
        return self._tr(action.label_key, action.label_source)

    def _selected_property_flag(self, column: int, role: int) -> bool | None:
        item = self._tree.currentItem()
        if item is None or item.parent() is None:
            return None
        value = item.data(column, role)
        return value if isinstance(value, bool) else None

    def _invoke_context_action(self, action: ObjectContextAction) -> None:
        object_id = self.selected_object_id()
        if object_id is None:
            return
        action_id = action.action_id
        # Actions that are not yet implemented show the placeholder message
        # regardless of dispatcher availability.
        unimplemented = {
            "object_list.object.copy",
            "object_list.object.paste",
            "object_list.object.export",
            "object_list.object.show_in_explorer",
            "object_list.object.create_group",
            "object_list.object.boolean",
        }
        if action_id in unimplemented:
            _logger.info(
                "Object Manager action requested: action_id=%s object_id=%s",
                action_id,
                object_id,
            )
            QMessageBox.information(
                self,
                self._context_action_label(action),
                self._tr(
                    "object_list.menu.action_unavailable",
                    "This action is not available yet.",
                ),
            )
            return
        # Implemented actions require a dispatcher and a store.
        dispatcher = self.command_dispatcher()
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
            self._dispatch_object_action(dispatcher, store, action, object_id)
        except Exception as exc:
            QMessageBox.critical(
                self,
                self._context_action_label(action),
                self._tr(
                    "object_list.menu.action_failed",
                    "Action failed: {error}",
                ).format(error=str(exc)),
            )
            return
        self.refresh()

    def _dispatch_object_action(
        self,
        dispatcher: CommandDispatcher,
        store: DomainObjectStore,
        action: ObjectContextAction,
        object_id: str,
    ) -> None:
        record = store.get_record(object_id)
        action_id = action.action_id
        if action_id == "object_list.object.rename":
            new_name, ok = QInputDialog.getText(
                self,
                self._tr("object_list.menu.rename", "Rename"),
                self._tr("object_list.menu.rename_new_name", "New name:"),
                text=record.display_name,
            )
            if not ok or not new_name.strip():
                return
            dispatcher.dispatch(
                RenameObjectCommand(
                    object_id=object_id,
                    old_display_name=record.display_name,
                    new_display_name=new_name.strip(),
                )
            )
        elif action_id == "object_list.object.toggle_visibility":
            dispatcher.dispatch(
                SetObjectVisibilityCommand(
                    object_id=object_id,
                    old_visible=record.visible,
                    new_visible=not record.visible,
                )
            )
        elif action_id == "object_list.object.toggle_lock":
            dispatcher.dispatch(
                SetObjectLockCommand(
                    object_id=object_id,
                    old_locked=record.manipulation_locked,
                    new_locked=not record.manipulation_locked,
                )
            )
        elif action_id == "object_list.object.delete":
            dispatcher.dispatch(DeleteObjectCommand(object_id=object_id))
        elif action_id == "object_list.object.duplicate":
            default_name = (
                f"{record.display_name} (copy)"
                if record.display_name != object_id
                else f"{object_id} (copy)"
            )
            new_name, ok = QInputDialog.getText(
                self,
                self._tr("object_list.menu.duplicate", "Duplicate"),
                self._tr("object_list.menu.duplicate_new_name", "New name:"),
                text=default_name,
            )
            if not ok or not new_name.strip():
                return
            dispatcher.dispatch(
                DuplicateObjectCommand(
                    source_object_id=object_id,
                    new_object_id=str(uuid.uuid4()),
                    new_display_name=new_name.strip(),
                )
            )
        else:
            QMessageBox.information(
                self,
                self._context_action_label(action),
                self._tr(
                    "object_list.menu.action_unavailable",
                    "This action is not available yet.",
                ),
            )

    def _tags_text(self, tags: tuple[str, ...]) -> str:
        return ", ".join(tags) if tags else self._tr("object_list.property.none", "—")

    def _collect_rows(self) -> list[_ObjectRow]:
        if self._scene_query is None or self._domain_object_store is None:
            return []

        rows: list[_ObjectRow] = []
        for scene_index, object_id in enumerate(self._scene_query.list_objects()):
            if not self._domain_object_store.contains(object_id):
                continue
            record = self._domain_object_store.get_record(object_id)
            payload = record.payload
            kind_key = self._kind_key(record)
            display_name = (
                record.display_name
                if record.display_name and record.display_name != object_id
                else self._display_name(object_id, payload)
            )
            rows.append(
                _ObjectRow(
                    object_id=object_id,
                    display_name=display_name,
                    kind_key=kind_key,
                    kind_label=self._kind_label(kind_key, record),
                    scene_index=scene_index,
                    created_at=self._created_at(payload),
                    properties=(
                        self._record_display_properties(object_id, record)
                        or self._display_properties(object_id, payload)
                    ),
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

    _LEGACY_DISPLAY_DEFAULTS = _ObjectDisplayProperties(
        visible=True,
        color="",
        manipulation_locked=False,
        opacity=1.0,
        tags=(),
    )

    def _record_display_properties(
        self,
        object_id: str,
        record: StoredObject,
    ) -> _ObjectDisplayProperties | None:
        """Return canonical display properties, or None for legacy records.

        A record is "legacy" when every display field is still at its
        default. Legacy records fall back to payload introspection so
        objects imported before 4B.4.1 keep their previous presentation.
        """
        if (
            record.visible is True
            and record.color is None
            and record.manipulation_locked is False
            and record.opacity == 1.0
            and record.tags == ()
        ):
            return None
        color = record.color
        if color is None:
            color = self._default_property_color(object_id)
        return _ObjectDisplayProperties(
            visible=record.visible,
            color=color,
            manipulation_locked=record.manipulation_locked,
            opacity=record.opacity,
            tags=record.tags,
        )

    def _display_properties(
        self,
        object_id: str,
        payload: Any,
    ) -> _ObjectDisplayProperties:
        visible_value = self._property_value(
            payload,
            ("visible", "is_visible", "visibility"),
        )
        visible = self._coerce_bool(visible_value, default=True)

        locked_value = self._property_value(
            payload,
            (
                "manipulation_locked",
                "locked",
                "is_locked",
                "manipulation_lock",
            ),
        )
        if locked_value is None:
            editable_value = self._property_value(payload, ("editable", "is_editable"))
            manipulation_locked = not self._coerce_bool(editable_value, default=True)
        else:
            manipulation_locked = self._coerce_bool(locked_value, default=False)

        color_value = self._property_value(
            payload,
            (
                "display_color",
                "object_color",
                "color",
                "colour",
                "tint",
            ),
        )
        color = self._coerce_color(color_value)
        if color is None:
            color = self._default_property_color(object_id)

        opacity_value = self._property_value(
            payload,
            ("opacity", "alpha", "display_opacity"),
        )
        opacity = self._coerce_opacity(opacity_value, default=1.0)

        tags_value = self._property_value(
            payload,
            ("tags", "object_tags", "labels"),
        )
        return _ObjectDisplayProperties(
            visible=visible,
            color=color,
            manipulation_locked=manipulation_locked,
            opacity=opacity,
            tags=self._coerce_tags(tags_value),
        )

    @classmethod
    def _property_value(
        cls,
        payload: Any,
        names: tuple[str, ...],
    ) -> Any:
        queue: list[tuple[Any, int]] = [(payload, 0)]
        seen: set[int] = set()
        while queue:
            owner, depth = queue.pop(0)
            if owner is None or id(owner) in seen:
                continue
            seen.add(id(owner))
            for name in names:
                value = cls._safe_member(owner, name)
                if value is not None:
                    return value
            if depth >= 2 or isinstance(owner, (str, bytes)):
                continue
            for container_name in _PROPERTY_CONTAINERS:
                nested = cls._safe_member(owner, container_name)
                if nested is not None and nested is not owner:
                    queue.append((nested, depth + 1))
        return None

    @staticmethod
    def _safe_member(value: Any, name: str) -> Any:
        if isinstance(value, Mapping):
            try:
                return value.get(name)
            except Exception:
                return None
        return ObjectListWidget._safe_attribute(value, name)

    @staticmethod
    def _coerce_bool(value: Any, *, default: bool) -> bool:
        if value is None:
            return default
        raw_value = getattr(value, "value", value)
        if isinstance(raw_value, bool):
            return raw_value
        if isinstance(raw_value, (int, float)):
            return bool(raw_value)
        if isinstance(raw_value, str):
            normalized = raw_value.strip().casefold()
            if normalized in {"1", "true", "yes", "on", "visible", "shown", "locked"}:
                return True
            if normalized in {"0", "false", "no", "off", "hidden", "unlocked"}:
                return False
        return default

    @staticmethod
    def _coerce_opacity(value: Any, *, default: float) -> float:
        if value is None or isinstance(value, bool):
            return default
        try:
            opacity = float(value)
        except (TypeError, ValueError):
            return default
        if 1.0 < opacity <= 100.0:
            opacity /= 100.0
        return min(1.0, max(0.0, opacity))

    @staticmethod
    def _coerce_color(value: Any) -> str | None:
        if isinstance(value, QColor):
            return value.name(QColor.NameFormat.HexArgb)
        if isinstance(value, str):
            color = QColor(value.strip())
            if color.isValid():
                return color.name(QColor.NameFormat.HexArgb)
        if isinstance(value, (tuple, list)) and len(value) >= 3:
            components: list[int] = []
            for component in value[:3]:
                try:
                    number = float(component)
                except (TypeError, ValueError):
                    return None
                components.append(round(number * 255) if 0.0 <= number <= 1.0 else round(number))
            if all(0 <= component <= 255 for component in components):
                return QColor(*components).name(QColor.NameFormat.HexArgb)
        return None

    @staticmethod
    def _coerce_tags(value: Any) -> tuple[str, ...]:
        if value is None:
            return ()
        if isinstance(value, str):
            raw_items: tuple[Any, ...] = tuple(value.split(","))
        elif isinstance(value, Mapping):
            raw_items = tuple(
                tag
                for tag, enabled in value.items()
                if ObjectListWidget._coerce_bool(enabled, default=True)
            )
        elif isinstance(value, (list, tuple, set, frozenset)):
            raw_items = tuple(value)
        else:
            return ()

        tags: list[str] = []
        for raw_item in raw_items:
            tag = raw_item
            if isinstance(raw_item, Mapping):
                tag = raw_item.get("label") or raw_item.get("name") or raw_item.get("title") or ""
            text = str(tag).strip() if tag is not None else ""
            if text and text not in tags:
                tags.append(text)
        return tuple(tags)

    def _default_property_color(self, object_id: str) -> str:
        color_index = crc32(object_id.encode("utf-8")) % len(_DEFAULT_COLOR_TOKENS)
        if self._theme_service is not None:
            token = _DEFAULT_COLOR_TOKENS[color_index]
            return QColor(self._theme_service.color(token)).name(QColor.NameFormat.HexArgb)
        palette_roles = (
            QPalette.ColorRole.Highlight,
            QPalette.ColorRole.Link,
            QPalette.ColorRole.BrightText,
            QPalette.ColorRole.Midlight,
            QPalette.ColorRole.Text,
        )
        return self.palette().color(palette_roles[color_index]).name(QColor.NameFormat.HexArgb)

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
    def _kind_key(record: StoredObject) -> str:
        classification = record.classification
        if classification is not None:
            return classification.subcategory or classification.category
        if isinstance(record.payload, Volume):
            return "volume"
        if isinstance(record.payload, Mesh):
            return "mesh"
        return "object"

    def _kind_label(self, kind_key: str, record: StoredObject) -> str:
        classification = record.classification
        label: str
        if classification is not None:
            category = classification.category
            subcategory = classification.subcategory
            if category == "scans" and subcategory == "arches":
                label = self._tr("object_list.type.scans_arches", "Arches")
            elif category == "volume" and subcategory == "dicom":
                label = self._tr("object_list.type.volume_dicom", "DICOM Volume")
            else:
                label = f"{category}.{subcategory}"
        elif kind_key == "volume":
            label = self._tr("object_list.type.volume", "Volume")
        elif kind_key == "mesh":
            label = self._tr("object_list.type.mesh", "Mesh")
        elif record.payload is not None and type(record.payload) is not str:
            label = type(record.payload).__name__
        else:
            label = self._tr("object_list.type.object", "Object")
        return label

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

    def _icon(self, name: str, *, size: int | None = None) -> QIcon | None:
        if self._icon_provider is None:
            return None
        icon = self._icon_provider.icon(
            name,
            size=size,
            state=IconState.DEFAULT,
        )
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

    def resizeEvent(self, event: QResizeEvent) -> None:  # noqa: N802
        super().resizeEvent(event)
        self._update_property_column_visibility()

    def _update_property_column_visibility(self) -> None:
        expanded = self.width() >= _FULL_PROPERTY_COLUMNS_MIN_WIDTH
        for column in (_OPACITY_COLUMN, _TAGS_COLUMN):
            self._tree.setColumnHidden(column, not expanded)

    def _on_filter_changed(self, _text: str) -> None:
        self._render(self.selected_object_id())

    def _on_theme_changed(self, _theme: Any) -> None:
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
