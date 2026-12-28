"""Unified Import Window dialog.

Collects the user's import intent and produces an immutable ``ImportRequest``
on acceptance. It performs no category-specific processing, never reads
files, and never dispatches the import. Execution belongs to the Import
Application Service (Slice 4B.3.3).

Progressive Selection State Contract
(``architecture/import_objets/import_objects.md`` §4.2):

| State | Category | Subcategory | Origin | Selection Area |
|-------|----------|-------------|--------|----------------|
| INITIAL / CATEGORY_SELECTED | — | — | Hidden | Empty |
| SUBCATEGORY_SELECTED | Selected | Selected | Operational origins displayed | Empty |
| ORIGIN_SELECTED | Selected | Selected | Selected | Source panel displayed |
| SOURCE_SELECTED | Selected | Selected | Selected | Valid source displayed |

Transitions are enforced here: category change clears origin/source;
subcategory change refreshes origins and clears previous selection;
origin change swaps the selection area content; source change enables
the primary action only when all four inputs are present.
"""

# Widgets são criados pelos métodos _build_*, chamados a partir do __init__.
# pyright: reportUninitializedInstanceVariable=false

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import cast, override

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QAction, QIcon, QShowEvent
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QSizePolicy,
    QSplitter,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from cranioz.application.importing.contracts import (
    CategoryId,
    ImportContext,
    ImportOptions,
    ImportOrigin,
    ImportRequest,
    ImportSource,
    ProjectId,
    SourceStructure,
    SubcategoryId,
)
from cranioz.application.importing.definitions.model import ImportSubcategoryDefinition
from cranioz.application.importing.registry import ImportRegistry
from cranioz.infrastructure.i18n.translation_service import TranslationService
from cranioz.ui.dialogs.base.base_dialog import BaseDialog
from cranioz.ui.dialogs.import_objects.import_category_tree import ImportCategoryTree
from cranioz.ui.dialogs.import_objects.import_origin_display import ImportOriginDisplay
from cranioz.ui.icons.catalog import svg_icon_path
from cranioz.ui.icons.provider import IconProvider
from cranioz.ui.icons.state import IconState
from cranioz.ui.icons.svg import default_svg_icons_root
from cranioz.ui.widgets.files import FileNavigator, FileSelectionMode

_TOOL_BUTTON_SIZE = QSize(18, 18)
_TOOL_ICON_SIZE = QSize(14, 14)
_SPLITTER_HANDLE_WIDTH = 2


class ImportObjectsDialog(BaseDialog[ImportRequest]):
    """Unified Import Window.

    Presents the import categories/subcategories (left, hierarchical) and the
    source selection panel (right). The dialog returns an ``ImportRequest``
    on acceptance, or ``None`` when rejected.
    """

    _category_toolbar: QWidget
    _categories_panel: QFrame
    _categories_title: QLabel
    _origin_panel: QFrame
    _selection_area: QFrame
    _selection_area_layout: QVBoxLayout
    _selection_title: QLabel
    _content_splitter: QSplitter
    _category_toolbar_search_segment: QWidget
    _category_filter_toggle: QToolButton
    _category_filter: QLineEdit
    _category_toolbar_actions_segment: QWidget
    _expansion_toggle_button: QToolButton
    _more_button: QToolButton
    _more_menu: QMenu
    _clear_filter_action: QAction
    _clear_selection_action: QAction

    def __init__(
        self,
        project_id: ProjectId,
        registry: ImportRegistry,
        *,
        translation_service: TranslationService | None = None,
        icon_provider: IconProvider | None = None,
        parent: QWidget | None = None,
    ) -> None:
        self._project_id: ProjectId = project_id
        self._registry: ImportRegistry = registry
        self._tr_service: TranslationService | None = translation_service
        self._icon_provider: IconProvider | None = icon_provider

        super().__init__(
            self._tr("import_dialog.title", "Import"),
            parent=parent,
            window_icon=QIcon(str(default_svg_icons_root() / "buttons" / "add.svg")),
        )
        _ = self.setProperty("density", "compact")
        self._root_layout.setContentsMargins(4, 4, 4, 4)
        self._root_layout.setSpacing(4)
        self.resize(900, 600)

        self._category_id: CategoryId | None = None
        self._subcategory_id: SubcategoryId | None = None
        self._definition: ImportSubcategoryDefinition | None = None
        self._origin: ImportOrigin | None = None
        self._source: ImportSource | None = None

        self._tree: ImportCategoryTree = ImportCategoryTree(
            registry,
            translation_service=translation_service,
        )
        self._tree.setObjectName("cranioz.import_dialog.category_tree")
        self._tree.setUniformRowHeights(True)

        self._origin_display: ImportOriginDisplay = ImportOriginDisplay(
            translation_service=translation_service,
        )

        self._file_navigator: FileNavigator = FileNavigator(
            icon_provider=self._icon_provider,
            translation_service=self._tr_service,
        )
        self._file_navigator.setEnabled(False)

        self.set_content(self._build_content())
        _ = self.add_cancel_action()
        _ = self.set_primary_action(
            self._tr("import_dialog.actions.import", "Import"),
            enabled=False,
        )

        _ = self._tree.selection_changed.connect(self._on_selection_changed)
        _ = self._tree.expansion_changed.connect(self._on_tree_expansion_changed)
        _ = self._origin_display.origin_selected.connect(self._on_origin_selected)
        _ = self._file_navigator.selection_changed.connect(self._on_file_selection_changed)

    @override
    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        if not self._center_on_parent():
            self._center_on_screen()

    def _center_on_parent(self) -> bool:
        parent = self.parentWidget()
        if parent is None:
            return False
        parent_geo = parent.geometry()
        dialog_size = self.size()
        x = parent_geo.x() + (parent_geo.width() - dialog_size.width()) // 2
        y = parent_geo.y() + (parent_geo.height() - dialog_size.height()) // 2
        self.move(x, y)
        return True

    def _center_on_screen(self) -> None:
        available_geometry = self.screen().availableGeometry()
        self.move(available_geometry.center() - self.rect().center())

    # ----- Layout ---------------------------------------------------

    def _build_content(self) -> QWidget:
        self._category_toolbar = self._build_category_toolbar()

        # Main horizontal splitter: compact left column and expanding right column.
        # The user can drag the handle to resize at any time.
        main_splitter = QSplitter(Qt.Orientation.Horizontal, self)
        main_splitter.setObjectName("cranioz.import_dialog.main_splitter")
        _ = main_splitter.setProperty("class", "import_dialog_splitter")
        main_splitter.setHandleWidth(_SPLITTER_HANDLE_WIDTH)
        main_splitter.setChildrenCollapsible(False)

        # Left column: categories take remaining height; origin stays near its content size.
        left_splitter = QSplitter(Qt.Orientation.Vertical, main_splitter)
        left_splitter.setObjectName("cranioz.import_dialog.left_splitter")
        _ = left_splitter.setProperty("class", "import_dialog_splitter")
        left_splitter.setHandleWidth(_SPLITTER_HANDLE_WIDTH)
        left_splitter.setChildrenCollapsible(False)

        # Categories panel: title + toolbar + tree.
        self._categories_panel = self._build_region(
            "cranioz.import_dialog.categories_panel",
            left_splitter,
        )
        categories_layout = QVBoxLayout(self._categories_panel)
        categories_layout.setContentsMargins(0, 0, 0, 0)
        categories_layout.setSpacing(1)

        self._categories_title = QLabel(self._tr("import_dialog.regions.categories", "Categories"))
        self._categories_title.setObjectName("cranioz.import_dialog.categories_title")
        categories_layout.addWidget(self._categories_title)

        categories_layout.addWidget(self._category_toolbar)
        categories_layout.addWidget(self._tree, 1)

        # Origin panel: origin display cards (has its own internal title).
        self._origin_panel = self._build_region(
            "cranioz.import_dialog.origin_panel",
            left_splitter,
        )
        origin_layout = QVBoxLayout(self._origin_panel)
        origin_layout.setContentsMargins(0, 0, 0, 0)
        origin_layout.setSpacing(1)
        origin_layout.addWidget(self._origin_display, 1)

        left_splitter.setStretchFactor(0, 1)
        left_splitter.setStretchFactor(1, 0)
        left_splitter.setSizes([420, 100])

        # === RIGHT COLUMN (75% default): Selection Area (spans both rows) ===
        self._selection_area = self._build_region(
            "cranioz.import_dialog.selection_area",
            main_splitter,
        )
        self._selection_area_layout = QVBoxLayout(self._selection_area)
        self._selection_area_layout.setContentsMargins(0, 0, 0, 0)
        self._selection_area_layout.setSpacing(1)

        self._selection_title = QLabel(
            self._tr("import_dialog.regions.selection", "Object selection")
        )
        self._selection_title.setObjectName("cranioz.import_dialog.selection_title")
        self._selection_area_layout.addWidget(self._selection_title)

        # Initially empty until an origin is selected.
        self._set_selection_area_empty()

        main_splitter.addWidget(left_splitter)
        main_splitter.addWidget(self._selection_area)

        # Default proportion: compact category column and expanding selection area.
        main_splitter.setSizes([210, 990])

        self._content_splitter = main_splitter
        return main_splitter

    @staticmethod
    def _build_region(object_name: str, parent: QWidget) -> QFrame:
        region = QFrame(parent)
        region.setObjectName(object_name)
        _ = region.setProperty("class", "import_dialog_region rounded-panel")
        region.setFrameShape(QFrame.Shape.NoFrame)
        region.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding,
        )
        return region

    def _build_category_toolbar(self) -> QWidget:
        toolbar = QWidget(self)
        toolbar.setObjectName("cranioz.import_dialog.category_toolbar")
        layout = QHBoxLayout(toolbar)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(1)

        self._category_toolbar_search_segment = QWidget(toolbar)
        self._category_toolbar_search_segment.setObjectName(
            "cranioz.import_dialog.toolbar_search_segment"
        )
        self._category_toolbar_search_segment.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Preferred,
        )
        search_layout = QHBoxLayout(self._category_toolbar_search_segment)
        search_layout.setContentsMargins(0, 0, 0, 0)
        search_layout.setSpacing(1)

        self._category_filter_toggle = self._make_tool_button(
            "import_object_search",
            "cranioz.import_dialog.filter_toggle",
            self._tr("import_dialog.tree.show_filter", "Show filter"),
            self._toggle_category_filter,
            self._category_toolbar_search_segment,
        )
        search_layout.addWidget(self._category_filter_toggle)
        _ = search_layout.setAlignment(
            self._category_filter_toggle,
            Qt.AlignmentFlag.AlignLeft,
        )

        self._category_filter = QLineEdit(self._category_toolbar_search_segment)
        self._category_filter.setObjectName("cranioz.import_dialog.category_filter")
        self._category_filter.setClearButtonEnabled(True)
        self._category_filter.setAccessibleName(
            self._tr("import_dialog.tree.filter_accessible_name", "Filter import categories")
        )
        self._category_filter.setPlaceholderText(
            self._tr("import_dialog.tree.filter_placeholder", "Filter categories")
        )
        _ = self._category_filter.textChanged.connect(self._on_category_filter_changed)
        self._category_filter.setVisible(False)
        search_layout.addWidget(self._category_filter, 1)
        layout.addWidget(self._category_toolbar_search_segment, 1)

        self._category_toolbar_actions_segment = QWidget(toolbar)
        self._category_toolbar_actions_segment.setObjectName(
            "cranioz.import_dialog.toolbar_actions_segment"
        )
        self._category_toolbar_actions_segment.setSizePolicy(
            QSizePolicy.Policy.Maximum,
            QSizePolicy.Policy.Preferred,
        )
        actions_layout = QHBoxLayout(self._category_toolbar_actions_segment)
        actions_layout.setContentsMargins(0, 0, 0, 0)
        actions_layout.setSpacing(1)

        self._expansion_toggle_button = self._make_tool_button(
            "import_object_expand_all",
            "cranioz.import_dialog.toggle_expansion",
            self._tr("import_dialog.tree.expand_all", "Expand all"),
            self._tree.toggle_expansion,
            self._category_toolbar_actions_segment,
        )
        actions_layout.addWidget(self._expansion_toggle_button)
        self._update_expansion_toggle_button(
            self._tree.all_categories_expanded,
        )

        self._more_button = self._build_more_button(self._category_toolbar_actions_segment)
        actions_layout.addWidget(self._more_button)
        layout.addWidget(self._category_toolbar_actions_segment)

        return toolbar

    def _build_more_button(self, parent: QWidget) -> QToolButton:
        button = QToolButton(parent)
        button.setObjectName("cranioz.import_dialog.more")
        _ = button.setProperty("class", "compact-icon")
        button.setFixedSize(_TOOL_BUTTON_SIZE)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setIconSize(_TOOL_ICON_SIZE)
        button.setIcon(self._icon("import_object_more"))
        more_tooltip = self._tr("import_dialog.tree.more", "More category actions")
        button.setToolTip(more_tooltip)
        button.setAccessibleName(more_tooltip)

        self._more_menu = QMenu(button)
        self._clear_filter_action = self._more_menu.addAction(
            self._tr("import_dialog.tree.clear_filter", "Clear filter")
        )
        self._clear_filter_action.setEnabled(False)
        _ = self._clear_filter_action.triggered.connect(self._clear_category_filter)
        self._clear_selection_action = self._more_menu.addAction(
            self._tr("import_dialog.tree.clear_selection", "Clear selection")
        )
        self._clear_selection_action.setEnabled(False)
        _ = self._clear_selection_action.triggered.connect(self._tree.reset_selection)
        button.setMenu(self._more_menu)
        button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        # The popup indicator would overlap the ellipsis icon in this compact button.
        return button

    def _make_tool_button(
        self,
        icon_name: str,
        object_name: str,
        tooltip: str,
        slot: Callable[[], None],
        parent: QWidget,
    ) -> QToolButton:
        button = QToolButton(parent)
        button.setObjectName(object_name)
        _ = button.setProperty("class", "compact-icon")
        button.setFixedSize(_TOOL_BUTTON_SIZE)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setIconSize(_TOOL_ICON_SIZE)
        button.setIcon(self._icon(icon_name))
        button.setToolTip(tooltip)
        button.setAccessibleName(tooltip)
        _ = button.clicked.connect(slot)
        return button

    def _icon(self, name: str) -> QIcon:
        if self._icon_provider is not None:
            icon = self._icon_provider.icon(
                name,
                size=_TOOL_ICON_SIZE.width(),
                state=IconState.DEFAULT,
            )
            if not icon.isNull():
                return icon
        return QIcon(str(svg_icon_path(name, default_svg_icons_root())))

    def _on_category_filter_changed(self, text: str) -> None:
        self._tree.filter_items(text)
        self._clear_filter_action.setEnabled(bool(text))

    def _on_tree_expansion_changed(self, expanded: bool) -> None:
        self._update_expansion_toggle_button(expanded)

    def _update_expansion_toggle_button(self, expanded: bool) -> None:
        if expanded:
            icon_name = "import_object_collapse_all"
            tooltip = self._tr("import_dialog.tree.collapse_all", "Collapse all")
        else:
            icon_name = "import_object_expand_all"
            tooltip = self._tr("import_dialog.tree.expand_all", "Expand all")
        self._expansion_toggle_button.setIcon(self._icon(icon_name))
        self._expansion_toggle_button.setToolTip(tooltip)
        self._expansion_toggle_button.setAccessibleName(tooltip)

    def _toggle_category_filter(self) -> None:
        self._set_category_filter_visible(self._category_filter.isHidden())

    def _set_category_filter_visible(self, visible: bool) -> None:
        if not visible:
            self._category_filter.clear()
        self._category_filter.setVisible(visible)
        self._update_category_filter_toggle_text()
        if visible:
            self._category_filter.setFocus(Qt.FocusReason.ShortcutFocusReason)
            self._category_filter.selectAll()

    def _update_category_filter_toggle_text(self) -> None:
        if self._category_filter.isHidden():
            text = self._tr("import_dialog.tree.show_filter", "Show filter")
        else:
            text = self._tr("import_dialog.tree.hide_filter", "Hide filter")
        self._category_filter_toggle.setToolTip(text)
        self._category_filter_toggle.setAccessibleName(text)

    def _clear_category_filter(self) -> None:
        self._category_filter.clear()

    # ----- Selection Area Management (Progressive Selection) -------

    def _set_selection_area_empty(self) -> None:
        """Show empty state: no category/subcategory selected."""
        self._clear_selection_area()
        self._file_navigator.hide()

        empty_label = QLabel(
            self._tr(
                "import_dialog.source.no_selection",
                "Select a category and subcategory to choose the data source.",
            )
        )
        empty_label.setWordWrap(True)
        empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_label.setObjectName("cranioz.import_dialog.empty_state")
        self._selection_area_layout.addWidget(empty_label)
        self._selection_area_layout.addStretch(1)

    def _set_selection_area_source(self, definition: ImportSubcategoryDefinition) -> None:
        """Show file navigator: origin selected, ready for source selection."""
        self._clear_selection_area()

        self._configure_file_navigator(definition)
        self._file_navigator.show()
        self._selection_area_layout.addWidget(self._file_navigator, 1)

    def _clear_selection_area(self) -> None:
        # Index 0 holds the permanent title.
        while self._selection_area_layout.count() > 1:
            item = self._selection_area_layout.takeAt(1)
            if item is None:
                continue
            widget = item.widget()
            # The file navigator is persistent: detach it, but keep it alive.
            if widget is not None and widget is not self._file_navigator:
                widget.setParent(None)
                widget.deleteLater()

    def _configure_file_navigator(
        self,
        definition: ImportSubcategoryDefinition | None = None,
    ) -> None:
        if definition is None or definition.source_structure == SourceStructure.COMPOUND:
            self._file_navigator.set_accepted_formats(())
            self._file_navigator.setEnabled(False)
            return

        if definition.source_structure == SourceStructure.FILE:
            self._file_navigator.set_selection_mode(FileSelectionMode.FILE)
            self._file_navigator.set_accepted_formats(definition.accepted_formats)
        elif definition.source_structure == SourceStructure.FILES:
            self._file_navigator.set_selection_mode(FileSelectionMode.FILES)
            self._file_navigator.set_accepted_formats(definition.accepted_formats)
        else:
            self._file_navigator.set_selection_mode(FileSelectionMode.DIRECTORY)
            self._file_navigator.set_accepted_formats(())
        self._file_navigator.setEnabled(True)

    def _on_file_selection_changed(self, selection: object) -> None:
        if (
            self._definition is None
            or self._definition.source_structure == SourceStructure.COMPOUND
            or not isinstance(selection, tuple)
            or not selection
        ):
            self._on_source_changed(None)
            return

        items = cast("tuple[object, ...]", selection)
        paths = tuple(path for path in items if isinstance(path, Path))
        if len(paths) != len(items):
            self._on_source_changed(None)
            return

        self._on_source_changed(
            ImportSource(
                origin=ImportOrigin.FROM_FILE,
                structure=self._definition.source_structure,
                paths=paths,
            )
        )

    # ----- Events ---------------------------------------------------

    def _on_selection_changed(
        self,
        category_id: CategoryId | None,
        subcategory_id: SubcategoryId | None,
    ) -> None:
        self._category_id = category_id
        self._subcategory_id = subcategory_id
        self._origin = None
        self._source = None
        self._definition = None
        self._clear_selection_action.setEnabled(self._tree.currentItem() is not None)

        # §4.2: selecting a category clears subcategory, origin, and source.
        # Selecting a subcategory refreshes operational origins.
        if category_id is None or subcategory_id is None:
            self._origin_display.reset()
            self._set_selection_area_empty()
        else:
            definition = self._registry.definition(category_id, subcategory_id)
            self._definition = definition
            allowed_origins = frozenset(definition.origins or ())
            self._origin_display.show_origins(allowed_origins)  # show origin cards
            self._set_selection_area_empty()  # right panel stays empty until origin chosen
        self._refresh_primary_action()

    def _on_origin_selected(self, origin: ImportOrigin | None) -> None:
        self._origin = origin
        self._source = None

        if origin is None or self._definition is None:
            # Back to SUBCATEGORY_SELECTED state (origin cleared).
            self._set_selection_area_empty()
        elif origin == ImportOrigin.FROM_FILE:
            # ORIGIN_SELECTED / SOURCE_SELECTED: show source panel.
            self._set_selection_area_source(self._definition)
        else:
            # Other origins not yet implemented: keep right panel empty.
            self._set_selection_area_empty()
        self._refresh_primary_action()

    def _on_source_changed(self, source: ImportSource | None) -> None:
        self._source = source
        self._refresh_primary_action()

    def _refresh_primary_action(self) -> None:
        reason = self._validation_reason()
        self.set_primary_action_enabled(reason is None, reason or "")

    def _validation_reason(self) -> str | None:
        if self._category_id is None or self._subcategory_id is None:
            return self._tr(
                "import_dialog.validation.no_category",
                "Select a category and a subcategory.",
            )
        if self._origin is None:
            return self._tr(
                "import_dialog.validation.select_origin",
                "Select the data origin.",
            )
        if self._source is None:
            return self._tr(
                "import_dialog.validation.no_source",
                "Select the source of the data.",
            )
        return None

    # ----- Request --------------------------------------------------

    @override
    def _build_request(self) -> ImportRequest | None:
        if (
            self._category_id is None
            or self._subcategory_id is None
            or self._origin is None
            or self._source is None
        ):
            return None
        return ImportRequest(
            context=ImportContext(
                project_id=self._project_id,
                category=self._category_id,
                subcategory=self._subcategory_id,
            ),
            source=self._source,
            options=ImportOptions(),
        )

    # ----- Translation ---------------------------------------------
    def _tr(self, key: str, source: str, **params: object) -> str:
        if self._tr_service is None:
            try:
                return source.format(**params) if params else source
            except (KeyError, IndexError, ValueError):
                return source
        return self._tr_service.tr(key, source, **params)

    @override
    def retranslate_ui(self) -> None:
        previous_source = self._source
        previous_origin = self._origin
        super().retranslate_ui()
        self.setWindowTitle(self._tr("import_dialog.title", "Import"))
        self._tree.retranslate_ui()
        self._origin_display.retranslate_ui()
        self._category_filter.setPlaceholderText(
            self._tr("import_dialog.tree.filter_placeholder", "Filter categories")
        )
        self._category_filter.setAccessibleName(
            self._tr(
                "import_dialog.tree.filter_accessible_name",
                "Filter import categories",
            )
        )
        self._update_category_filter_toggle_text()
        self._update_expansion_toggle_button(
            self._tree.all_categories_expanded,
        )
        more_tooltip = self._tr(
            "import_dialog.tree.more",
            "More category actions",
        )
        self._more_button.setToolTip(more_tooltip)
        self._more_button.setAccessibleName(more_tooltip)
        self._clear_filter_action.setText(
            self._tr("import_dialog.tree.clear_filter", "Clear filter")
        )
        self._clear_selection_action.setText(
            self._tr("import_dialog.tree.clear_selection", "Clear selection")
        )
        self._categories_title.setText(self._tr("import_dialog.regions.categories", "Categories"))
        self._selection_title.setText(
            self._tr("import_dialog.regions.selection", "Object selection")
        )
        if previous_source is not None and self._source is None:
            self._source = previous_source
        if previous_origin is not None and self._origin is None:
            self._origin = previous_origin
        if self._primary_button is not None:
            _ = self.set_primary_action(
                self._tr("import_dialog.actions.import", "Import"),
                enabled=self._primary_button.isEnabled(),
            )
        self._refresh_primary_action()
