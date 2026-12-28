"""Tree widget for selecting import categories and subcategories.

This component consumes only the available categories and subcategories
provided by `ImportRegistry`. It does not evaluate business rules
(such as `enabled` or `requires`) on its own.
"""

from __future__ import annotations

from PySide6.QtCore import QModelIndex, Qt, Signal
from PySide6.QtWidgets import QHeaderView, QTreeWidget, QTreeWidgetItem, QWidget

from cranioz.application.importing.contracts import CategoryId, SubcategoryId
from cranioz.application.importing.registry import ImportRegistry
from cranioz.infrastructure.i18n.translation_service import TranslationService

_CAT_ID_ROLE = Qt.ItemDataRole.UserRole
_SUB_ID_ROLE = Qt.ItemDataRole.UserRole + 1

# Category display order follows the architectural specification
# (architecture/import_objets/import_objects.md §5.1), not alphabetical.
_CATEGORY_ORDER = [
    "volume",
    "radiographs",
    "scans",
    "photographs",
    "graphics",
    "meshes",
    "teeth",
    "dental_implants",
    "facial_implants",
    "articulators",
]


class ImportCategoryTree(QTreeWidget):
    """Displays importable categories and subcategories."""

    # Emits (category_id, subcategory_id) or (None, None) if nothing is selected
    selection_changed = Signal(object, object)
    # Emits whether every top-level category is expanded
    expansion_changed = Signal(bool)

    def __init__(
        self,
        registry: ImportRegistry,
        translation_service: TranslationService | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._registry = registry
        self._tr_service = translation_service
        self._filter_text = ""

        self.setHeaderHidden(True)
        self.header().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.setIndentation(10)
        self.setSelectionMode(QTreeWidget.SelectionMode.SingleSelection)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        self.itemSelectionChanged.connect(self._on_selection_changed)
        self.itemExpanded.connect(self._on_item_expansion_changed)
        self.itemCollapsed.connect(self._on_item_expansion_changed)
        self._populate()

    @property
    def all_categories_expanded(self) -> bool:
        """Whether every top-level category is expanded."""
        found_category = False
        for index in range(self.topLevelItemCount()):
            item = self.topLevelItem(index)
            if item is None:
                continue
            found_category = True
            if not item.isExpanded():
                return False
        return found_category

    def expand_all(self) -> None:
        """Expands every top-level category."""
        for index in range(self.topLevelItemCount()):
            item = self.topLevelItem(index)
            if item is not None:
                item.setExpanded(True)

    def collapse_all(self) -> None:
        """Collapses every top-level category."""
        for index in range(self.topLevelItemCount()):
            item = self.topLevelItem(index)
            if item is not None:
                item.setExpanded(False)

    def toggle_expansion(self) -> None:
        """Expands all collapsed categories or collapses all expanded categories."""
        if self.all_categories_expanded:
            self.collapse_all()
        else:
            self.expand_all()

    def filter_items(self, text: str) -> None:
        """Filters categories and subcategories by their displayed labels."""
        self._filter_text = text
        query = text.strip().casefold()

        for index in range(self.topLevelItemCount()):
            cat_item = self.topLevelItem(index)
            if cat_item is None:
                continue

            category_matches = bool(query) and query in cat_item.text(0).casefold()
            visible_child = False
            for child_index in range(cat_item.childCount()):
                sub_item = cat_item.child(child_index)
                if sub_item is None:
                    continue
                sub_matches = not query or category_matches or query in sub_item.text(0).casefold()
                sub_item.setHidden(not sub_matches)
                visible_child = visible_child or sub_matches

            category_visible = not query or category_matches or visible_child
            cat_item.setHidden(not category_visible)
            if query and category_visible:
                cat_item.setExpanded(True)

        current = self.currentItem()
        if current is not None and current.isHidden():
            self.reset_selection()

    def _populate(self) -> None:
        """Populates the tree with categories and subcategories.

        Categories are ordered per the architectural specification
        (§5.1), not alphabetically. All categories start collapsed.
        """
        self.clear()
        categories = sorted(
            self._registry.categories(),
            key=lambda c: (
                _CATEGORY_ORDER.index(c.id) if c.id in _CATEGORY_ORDER else len(_CATEGORY_ORDER)
            ),
        )
        for category in categories:
            cat_item = QTreeWidgetItem(self)
            cat_item.setText(0, self._tr(f"import_dialog.categories.{category.id}", category.label))
            cat_item.setData(0, _CAT_ID_ROLE, category.id)
            cat_item.setFlags(cat_item.flags() & ~Qt.ItemFlag.ItemIsSelectable)

            for sub in self._registry.available_subcategories(category.id):
                sub_item = QTreeWidgetItem(cat_item)
                sub_item.setText(
                    0,
                    self._tr(
                        f"import_dialog.subcategories.{category.id}.{sub.id}",
                        sub.label,
                    ),
                )
                sub_item.setData(0, _CAT_ID_ROLE, category.id)
                sub_item.setData(0, _SUB_ID_ROLE, sub.id)

            cat_item.setExpanded(False)

    def _on_item_expansion_changed(self, _item: QTreeWidgetItem) -> None:
        self.expansion_changed.emit(self.all_categories_expanded)

    def _on_selection_changed(self) -> None:
        items = self.selectedItems()
        if not items:
            self.selection_changed.emit(None, None)
            return

        item = items[0]
        cat_id = item.data(0, _CAT_ID_ROLE)
        sub_id = item.data(0, _SUB_ID_ROLE)

        if sub_id is not None:
            self.selection_changed.emit(CategoryId(cat_id), SubcategoryId(sub_id))
        else:
            self.selection_changed.emit(None, None)

    def _tr(self, key: str, source: str) -> str:
        if self._tr_service is None:
            return source
        return self._tr_service.tr(key, source)

    def retranslate_ui(self) -> None:
        """Updates texts while preserving the current selection."""
        selected = self.selectedItems()
        sel_cat = selected[0].data(0, _CAT_ID_ROLE) if selected else None
        sel_sub = selected[0].data(0, _SUB_ID_ROLE) if selected else None

        self._populate()

        # Restores the previous selection if it still exists
        if sel_cat and sel_sub:
            self._restore_selection(sel_cat, sel_sub)
        self.filter_items(self._filter_text)

    def _restore_selection(self, cat_id: str, sub_id: str) -> None:
        for i in range(self.topLevelItemCount()):
            cat_item = self.topLevelItem(i)
            if cat_item is None or cat_item.data(0, _CAT_ID_ROLE) != cat_id:
                continue
            for j in range(cat_item.childCount()):
                sub_item = cat_item.child(j)
                if sub_item is not None and sub_item.data(0, _SUB_ID_ROLE) == sub_id:
                    self.setCurrentItem(sub_item)
                    return

    def reset_selection(self) -> None:
        """Clears the current selection."""
        self.setCurrentIndex(QModelIndex())
        self.clearSelection()
        self.selection_changed.emit(None, None)
