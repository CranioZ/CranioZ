"""Material library browser for the Material Editor."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from PySide6.QtCore import QEvent, QModelIndex, QObject, QSize, Qt, Signal
from PySide6.QtGui import QIcon, QKeyEvent
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from cranioz.domain.material.definition import MaterialDefinition
from cranioz.infrastructure.i18n.translation_service import TranslationService
from cranioz.ui.icons.catalog import svg_icon_path
from cranioz.ui.icons.provider import IconProvider
from cranioz.ui.icons.state import IconState
from cranioz.ui.icons.svg import default_svg_icons_root

_MATERIAL_ID_ROLE = int(Qt.ItemDataRole.UserRole)
_ACTION_ICON_SIZE = QSize(16, 16)


@dataclass(frozen=True)
class MaterialBrowserEntry:
    """One material definition plus its current usage information."""

    definition: MaterialDefinition
    used_by: tuple[str, ...] = ()

    @property
    def is_builtin(self) -> bool:
        return self.definition.is_builtin


class MaterialLibraryBrowser(QWidget):
    """Browse, filter, and select built-in and Project material definitions."""

    selection_changed = Signal(object)
    create_requested = Signal()
    duplicate_requested = Signal(str)
    delete_requested = Signal(str)

    def __init__(
        self,
        *,
        translation_service: TranslationService | None = None,
        icon_provider: IconProvider | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("material_editor.browser")
        self._translation_service = translation_service
        self._icon_provider = icon_provider
        self._entries: tuple[MaterialBrowserEntry, ...] = ()
        self._entries_by_id: dict[str, MaterialBrowserEntry] = {}
        self._available = True
        self._updating = False
        self._search_active = False

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(6)

        self._build_filter_controls(root)
        self._build_tree(root)
        self._build_empty_label(root)
        self._build_actions(root)
        self._rebuild_tree()

    # ----- UI construction ------------------------------------------

    def _build_filter_controls(self, root: QVBoxLayout) -> None:
        controls = QHBoxLayout()
        controls.setContentsMargins(0, 0, 0, 0)
        controls.setSpacing(6)

        self._search_button = QPushButton(self)
        self._search_button.setObjectName("material_editor.browser.search_button")
        self._search_button.setProperty("class", "icon")
        self._search_button.setFlat(True)
        self._search_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._search_button.setIconSize(QSize(18, 18))
        self._search_button.clicked.connect(self._toggle_search)
        if self._icon_provider is not None:
            icon = self._icon_provider.icon(
                "material.filter",
                size=18,
                state=IconState.DEFAULT,
            )
            if not icon.isNull():
                self._search_button.setIcon(icon)
            else:
                self._search_button.setText("⌕")
        else:
            self._search_button.setText("⌕")
        controls.addWidget(self._search_button)

        self._classification_filter = QComboBox(self)
        self._classification_filter.setObjectName(
            "material_editor.browser.classification_filter"
        )
        self._classification_filter.setAccessibleName(
            self._tr("browser.filter.accessible_name", "Filter by classification")
        )
        self._classification_filter.currentIndexChanged.connect(self._rebuild_tree)
        controls.addWidget(self._classification_filter, 1)

        self._search = QLineEdit(self)
        self._search.setObjectName("material_editor.browser.search")
        self._search.setClearButtonEnabled(True)
        search_label = self._tr("browser.search", "Search materials")
        self._search.setPlaceholderText(search_label)
        self._search.setAccessibleName(search_label)
        self._search.textChanged.connect(self._rebuild_tree)
        self._search.installEventFilter(self)
        self._search.hide()
        controls.addWidget(self._search, 1)

        root.addLayout(controls)
        self._update_search_controls()

    def _build_tree(self, root: QVBoxLayout) -> None:
        self._tree = QTreeWidget(self)
        self._tree.setObjectName("material_editor.browser.tree")
        self._tree.setColumnCount(3)
        self._tree.setHeaderLabels(
            (
                self._tr("browser.column.name", "Material"),
                self._tr("browser.column.classification", "Classification"),
                self._tr("browser.column.usage", "Usage"),
            )
        )
        self._tree.setRootIsDecorated(True)
        self._tree.setAlternatingRowColors(True)
        self._tree.setUniformRowHeights(True)
        self._tree.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )
        header = self._tree.header()
        header.setStretchLastSection(False)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self._tree.currentItemChanged.connect(self._on_current_item_changed)
        root.addWidget(self._tree, 1)

    def _build_empty_label(self, root: QVBoxLayout) -> None:
        self._empty_label = QLabel(
            self._tr("browser.empty", "No materials are available."),
            self,
        )
        self._empty_label.setObjectName("material_editor.browser.empty")
        self._empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._empty_label.setWordWrap(True)
        self._empty_label.hide()
        root.addWidget(self._empty_label, 1)

    def _build_actions(self, root: QVBoxLayout) -> None:
        actions = QHBoxLayout()
        actions.setContentsMargins(0, 0, 0, 0)
        actions.setSpacing(6)

        self._new_button = QPushButton(self._tr("browser.action.new", "New"), self)
        self._new_button.setObjectName("material_editor.browser.new")
        self._new_button.clicked.connect(self._emit_create)
        actions.addWidget(self._new_button)
        actions.addStretch(1)

        self._duplicate_button = QPushButton(
            self._tr("browser.action.duplicate", "Duplicate"),
            self,
        )
        self._duplicate_button.setObjectName("material_editor.browser.duplicate")
        self._duplicate_button.setIcon(self._icon("material.duplicate"))
        self._duplicate_button.setIconSize(_ACTION_ICON_SIZE)
        self._duplicate_button.clicked.connect(self._emit_duplicate)
        actions.addWidget(self._duplicate_button)

        self._delete_button = QPushButton(
            self._tr("browser.action.delete", "Delete"),
            self,
        )
        self._delete_button.setObjectName("material_editor.browser.delete")
        self._delete_button.setProperty("class", "secondary")
        self._delete_button.setIcon(self._icon("material.delete"))
        self._delete_button.setIconSize(_ACTION_ICON_SIZE)
        self._delete_button.clicked.connect(self._emit_delete)
        actions.addWidget(self._delete_button)
        root.addLayout(actions)

    # ----- Public API -----------------------------------------------

    def set_available(self, available: bool) -> None:
        """Enable or disable library actions according to service availability."""
        self._available = bool(available)
        self._search_button.setEnabled(self._available)
        self._search.setEnabled(self._available)
        self._classification_filter.setEnabled(self._available)
        self._tree.setEnabled(self._available)
        self._update_actions()

    def set_entries(
        self,
        entries: Sequence[MaterialBrowserEntry],
        *,
        selected_id: str | None = None,
    ) -> None:
        """Replace the material entries and preserve the requested selection."""
        self._entries = tuple(entries)
        self._entries_by_id = {entry.definition.id: entry for entry in self._entries}
        self._populate_classification_filter()
        self._rebuild_tree(select_id=selected_id)

    def selected_material_id(self) -> str | None:
        """Return the selected material identifier, if a material is selected."""
        item = self._tree.currentItem()
        if item is None:
            return None
        value = item.data(0, _MATERIAL_ID_ROLE)
        return value if isinstance(value, str) and value else None

    def select_material(self, material_id: str | None) -> None:
        """Select a material without emitting ``selection_changed``."""
        self._updating = True
        try:
            if material_id is None:
                self._tree.setCurrentIndex(QModelIndex())
                self._tree.clearSelection()
            else:
                item = self._find_item(material_id)
                if item is None:
                    self._tree.setCurrentIndex(QModelIndex())
                    self._tree.clearSelection()
                else:
                    self._tree.setCurrentItem(item)
                    item.setSelected(True)
                    self._tree.scrollToItem(item)
        finally:
            self._updating = False
        self._update_actions()

    def set_search_text(self, text: str) -> None:
        """Set the browser search query."""
        self._search.setText(text)
        if text and not self._search_active and self._available:
            self._open_search()

    def set_classification_filter(self, classification: str | None) -> None:
        """Set the exact classification path filter, or ``None`` for all."""
        index = self._classification_filter.findData(classification)
        if index >= 0:
            self._classification_filter.setCurrentIndex(index)

    def visible_material_ids(self) -> tuple[str, ...]:
        """Return visible material identifiers in tree order."""
        ids: list[str] = []
        for top_index in range(self._tree.topLevelItemCount()):
            top = self._tree.topLevelItem(top_index)
            if top is None:
                continue
            for child_index in range(top.childCount()):
                child = top.child(child_index)
                if child is None:
                    continue
                value = child.data(0, _MATERIAL_ID_ROLE)
                if isinstance(value, str):
                    ids.append(value)
        return tuple(ids)

    # ----- Rendering ------------------------------------------------

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # noqa: N802
        if (
            watched is self._search
            and event.type() == QEvent.Type.KeyPress
            and isinstance(event, QKeyEvent)
            and event.key() == Qt.Key.Key_Escape
        ):
            self._close_search()
            event.accept()
            return True
        return super().eventFilter(watched, event)

    def _toggle_search(self, _checked: bool = False) -> None:
        if not self._available:
            return
        if self._search_active:
            self._close_search()
        else:
            self._open_search()

    def _open_search(self) -> None:
        self._search_active = True
        self._search.show()
        self._update_search_controls()
        self._search.setFocus(Qt.FocusReason.ShortcutFocusReason)

    def _close_search(self) -> None:
        self._search_active = False
        self._search.clear()
        self._search.hide()
        self._update_search_controls()
        self._search_button.setFocus(Qt.FocusReason.ShortcutFocusReason)

    def _update_search_controls(self) -> None:
        if self._search_active:
            label = self._tr(
                "browser.search_toggle.hide",
                "Hide material search",
            )
        else:
            label = self._tr(
                "browser.search_toggle.show",
                "Show material search",
            )
        self._search_button.setToolTip(label)
        self._search_button.setAccessibleName(label)

    def _populate_classification_filter(self) -> None:
        current = self._classification_filter.currentData()
        classifications = sorted(
            {
                str(entry.definition.classification)
                for entry in self._entries
                if str(entry.definition.classification).strip()
            }
        )
        self._classification_filter.blockSignals(True)
        try:
            self._classification_filter.clear()
            self._classification_filter.addItem(
                self._tr(
                    "browser.filter.all_classifications",
                    "All classifications",
                ),
                None,
            )
            for classification in classifications:
                self._classification_filter.addItem(classification, classification)
            index = self._classification_filter.findData(current)
            self._classification_filter.setCurrentIndex(index if index >= 0 else 0)
        finally:
            self._classification_filter.blockSignals(False)

    def _rebuild_tree(self, *_args: object, select_id: str | None = None) -> None:
        previous_id = self.selected_material_id()
        target_id = select_id if select_id is not None else previous_id
        query = self._search.text().strip().casefold()
        classification = self._classification_filter.currentData()

        visible: list[MaterialBrowserEntry] = []
        for entry in self._entries:
            definition = entry.definition
            if classification is not None and str(definition.classification) != classification:
                continue
            haystack = " ".join(
                (
                    definition.id,
                    definition.name,
                    definition.description,
                    str(definition.classification),
                )
            ).casefold()
            if query and query not in haystack:
                continue
            visible.append(entry)

        self._updating = True
        try:
            self._tree.clear()
            built_in = [entry for entry in visible if entry.is_builtin]
            project = [entry for entry in visible if not entry.is_builtin]
            if built_in:
                self._add_group(
                    self._tr("browser.group.built_in", "Built-in ({count})", count=len(built_in)),
                    built_in,
                )
            if project:
                self._add_group(
                    self._tr("browser.group.project", "Project ({count})", count=len(project)),
                    project,
                )

            if not visible:
                self._tree.hide()
                self._empty_label.setText(
                    self._tr(
                        "browser.no_matches",
                        "No materials match the current filters.",
                    )
                    if self._entries
                    else self._tr("browser.empty", "No materials are available.")
                )
                self._empty_label.show()
            else:
                self._empty_label.hide()
                self._tree.show()
                if target_id is not None:
                    item = self._find_item(target_id)
                    if item is not None:
                        self._tree.setCurrentItem(item)
                        item.setSelected(True)
        finally:
            self._updating = False
        self._update_actions()

    def _add_group(self, label: str, entries: Sequence[MaterialBrowserEntry]) -> None:
        group = QTreeWidgetItem([label, "", ""])
        group.setFlags(Qt.ItemFlag.ItemIsEnabled)
        font = group.font(0)
        font.setBold(True)
        group.setFont(0, font)
        self._tree.addTopLevelItem(group)

        for entry in entries:
            definition = entry.definition
            used_count = len(entry.used_by)
            usage = (
                self._tr("browser.usage.in_use", "In use ({count})", count=used_count)
                if used_count
                else self._tr("browser.usage.unused", "Unused")
            )
            item = QTreeWidgetItem([definition.name, str(definition.classification), usage])
            item.setData(0, _MATERIAL_ID_ROLE, definition.id)
            item.setFlags(
                Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable
            )
            origin = (
                self._tr("browser.origin.built_in", "Built-in")
                if entry.is_builtin
                else self._tr("browser.origin.project", "Project")
            )
            tooltip_lines = [
                f"{self._tr('browser.tooltip.id', 'Identifier')}: {definition.id}",
                f"{self._tr('browser.tooltip.origin', 'Origin')}: {origin}",
                f"{self._tr('browser.tooltip.classification', 'Classification')}: "
                f"{definition.classification}",
            ]
            if entry.used_by:
                objects = ", ".join(entry.used_by)
                tooltip_lines.append(
                    self._tr(
                        "browser.tooltip.used_by",
                        "Used by: {objects}",
                        objects=objects,
                    )
                )
            tooltip = "\n".join(tooltip_lines)
            item.setToolTip(0, tooltip)
            item.setToolTip(1, tooltip)
            item.setToolTip(2, tooltip)
            if entry.is_builtin:
                font = item.font(0)
                font.setItalic(True)
                item.setFont(0, font)
            group.addChild(item)

    def _find_item(self, material_id: str) -> QTreeWidgetItem | None:
        for top_index in range(self._tree.topLevelItemCount()):
            top = self._tree.topLevelItem(top_index)
            if top is None:
                continue
            for child_index in range(top.childCount()):
                child = top.child(child_index)
                if child is not None and child.data(0, _MATERIAL_ID_ROLE) == material_id:
                    return child
        return None

    # ----- Selection and actions ------------------------------------

    def _on_current_item_changed(
        self,
        current: QTreeWidgetItem | None,
        _previous: QTreeWidgetItem | None,
    ) -> None:
        if self._updating:
            return
        value = current.data(0, _MATERIAL_ID_ROLE) if current is not None else None
        material_id = value if isinstance(value, str) and value else None
        self._update_actions()
        self.selection_changed.emit(material_id)

    def _update_actions(self) -> None:
        selected = self._selected_entry()
        self._new_button.setEnabled(self._available)
        self._duplicate_button.setEnabled(self._available and selected is not None)
        can_delete = (
            self._available
            and selected is not None
            and not selected.is_builtin
            and not selected.used_by
        )
        self._delete_button.setEnabled(can_delete)
        self._delete_button.setToolTip(self._delete_tooltip(selected))

    def _delete_tooltip(self, selected: MaterialBrowserEntry | None) -> str:
        if selected is None:
            return ""
        if selected.is_builtin:
            return self._tr(
                "browser.delete.blocked_built_in",
                "Built-in materials are immutable and cannot be deleted.",
            )
        if selected.used_by:
            return self._tr(
                "browser.delete.blocked_in_use",
                "This material is assigned to active objects.",
            )
        return ""

    def _selected_entry(self) -> MaterialBrowserEntry | None:
        material_id = self.selected_material_id()
        return self._entries_by_id.get(material_id) if material_id is not None else None

    def _emit_create(self, _checked: bool = False) -> None:
        if self._available:
            self.create_requested.emit()

    def _emit_duplicate(self, _checked: bool = False) -> None:
        material_id = self.selected_material_id()
        if self._available and material_id is not None:
            self.duplicate_requested.emit(material_id)

    def _emit_delete(self, _checked: bool = False) -> None:
        material_id = self.selected_material_id()
        if self._available and material_id is not None:
            self.delete_requested.emit(material_id)

    def _icon(self, name: str) -> QIcon:
        if self._icon_provider is not None:
            icon = self._icon_provider.icon(
                name,
                size=_ACTION_ICON_SIZE.width(),
                state=IconState.DEFAULT,
            )
            if not icon.isNull():
                return icon
        return QIcon(str(svg_icon_path(name, default_svg_icons_root())))

    def _tr(self, key: str, source: str, **params: object) -> str:
        if self._translation_service is None:
            return source.format(**params) if params else source
        return self._translation_service.tr(f"material_editor.{key}", source, **params)
