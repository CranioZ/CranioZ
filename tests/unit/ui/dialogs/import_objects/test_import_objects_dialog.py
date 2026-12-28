"""Unit tests for ImportObjectsDialog."""

from __future__ import annotations

from dataclasses import FrozenInstanceError
from pathlib import Path
from types import SimpleNamespace

import pytest
from PySide6.QtCore import QCoreApplication, QEvent, QRect, QSize, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QSplitter,
    QTreeWidgetItem,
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
from cranioz.application.importing.registry import ImportRegistry
from cranioz.infrastructure.i18n.translation_service import IdentityTranslationService
from cranioz.ui.dialogs.import_objects.import_objects_dialog import ImportObjectsDialog
from cranioz.ui.dialogs.import_objects.import_origin_display import ImportOriginDisplay
from cranioz.ui.icons.svg import default_svg_icons_root

_PROJECT_ID = ProjectId("project-1")


def _top_item_by_id(tree, category_id: str) -> QTreeWidgetItem:
    for i in range(tree.topLevelItemCount()):
        item = tree.topLevelItem(i)
        if item is not None and item.data(0, Qt.ItemDataRole.UserRole) == category_id:
            return item
    raise AssertionError(f"Category {category_id!r} not found")


def _has_css_class(widget: QFrame, class_name: str) -> bool:
    raw = widget.property("class")
    if not isinstance(raw, str):
        return False
    return class_name in raw.split()


def _select(tree, category: str, subcategory: str) -> None:
    cat_item = _top_item_by_id(tree, category)
    for j in range(cat_item.childCount()):
        sub_item = cat_item.child(j)
        assert sub_item is not None
        if sub_item.data(0, Qt.ItemDataRole.UserRole + 1) == subcategory:
            tree.setCurrentItem(sub_item)
            return
    raise AssertionError(f"{category}.{subcategory} not found")


def _click_origin(dialog: ImportObjectsDialog, origin: ImportOrigin) -> None:
    """Clicks an origin card by ImportOrigin enum."""
    card = dialog._origin_display._cards.get(origin)
    if card is None:
        raise AssertionError(f"origin card for {origin} not found")
    card.click()


@pytest.fixture
def dialog(qtbot, fake_registry: ImportRegistry, icon_provider) -> ImportObjectsDialog:
    widget = ImportObjectsDialog(
        _PROJECT_ID,
        fake_registry,
        translation_service=IdentityTranslationService(),
        icon_provider=icon_provider,
    )
    qtbot.addWidget(widget)
    return widget


def test_primary_action_disabled_initially(dialog: ImportObjectsDialog) -> None:
    assert dialog.primary_button is not None
    assert not dialog.primary_button.isEnabled()


def test_dialog_uses_configured_size_and_add_icon(dialog: ImportObjectsDialog) -> None:
    add_icon = QIcon(str(default_svg_icons_root() / "buttons" / "add.svg"))

    assert dialog.size() == QSize(900, 600)
    assert dialog.windowIcon().pixmap(12, 12).toImage() == add_icon.pixmap(12, 12).toImage()


def test_dialog_is_centered_on_parent(qtbot, fake_registry: ImportRegistry, icon_provider) -> None:
    parent = QWidget()
    parent.resize(1100, 650)
    qtbot.addWidget(parent)

    widget = ImportObjectsDialog(
        _PROJECT_ID,
        fake_registry,
        translation_service=IdentityTranslationService(),
        icon_provider=icon_provider,
        parent=parent,
    )
    qtbot.addWidget(widget)

    parent.move(100, 80)
    with qtbot.waitExposed(parent):
        parent.show()
    with qtbot.waitExposed(widget):
        widget.show()

    parent_geo = parent.geometry()
    expected_x = parent_geo.x() + (parent_geo.width() - widget.width()) // 2
    expected_y = parent_geo.y() + (parent_geo.height() - widget.height()) // 2

    assert widget.pos().x() == expected_x
    assert widget.pos().y() == expected_y


def test_dialog_centers_on_available_screen(
    dialog: ImportObjectsDialog,
) -> None:
    available_geometry = QRect(120, 80, 1400, 900)
    screen = SimpleNamespace(availableGeometry=lambda: available_geometry)
    dialog.screen = lambda: screen  # type: ignore[method-assign]

    dialog._center_on_screen()

    assert dialog.pos() == available_geometry.center() - dialog.rect().center()


def test_dialog_uses_compact_external_margins(dialog: ImportObjectsDialog) -> None:
    margins = dialog._root_layout.contentsMargins()

    assert dialog.property("density") == "compact"
    assert (margins.left(), margins.top(), margins.right(), margins.bottom()) == (4, 4, 4, 4)
    assert dialog._root_layout.spacing() == 4


def test_content_uses_two_resizable_regions(qtbot, dialog: ImportObjectsDialog) -> None:
    with qtbot.waitExposed(dialog):
        dialog.show()

    content = dialog.content_widget()
    assert content is not None
    assert isinstance(content, QSplitter)
    assert content is dialog._content_splitter
    assert content.orientation() == Qt.Orientation.Horizontal
    assert content.handleWidth() == 2
    assert content.property("class") == "import_dialog_splitter"
    assert not content.childrenCollapsible()

    # Left region: vertical splitter containing categories panel + origin display.
    left_region = content.widget(0)
    assert isinstance(left_region, QSplitter)
    assert left_region.orientation() == Qt.Orientation.Vertical
    assert left_region.handleWidth() == 2
    assert left_region.property("class") == "import_dialog_splitter"

    category_panel = dialog._categories_panel
    assert isinstance(category_panel, QFrame)
    assert _has_css_class(category_panel, "import_dialog_region")
    assert _has_css_class(category_panel, "rounded-panel")
    assert left_region.indexOf(category_panel) != -1

    # Right panel: selection area.
    selection_area = content.widget(1)
    assert isinstance(selection_area, QFrame)
    assert selection_area is dialog._selection_area
    assert _has_css_class(selection_area, "import_dialog_region")

    regions = (dialog._categories_panel, dialog._selection_area)
    assert all(isinstance(r, QFrame) for r in regions)
    assert all(_has_css_class(r, "import_dialog_region") for r in regions)

    # Left panel layout: title label, toolbar, tree.
    left_layout = category_panel.layout()
    assert isinstance(left_layout, QVBoxLayout)
    title_label = left_layout.itemAt(0).widget()
    assert isinstance(title_label, QLabel)
    assert title_label.objectName() == "cranioz.import_dialog.categories_title"
    assert left_layout.itemAt(1).widget() is dialog._category_toolbar
    assert left_layout.itemAt(2).widget() is dialog._tree

    # Origin display is present inside the left splitter hierarchy.
    assert isinstance(dialog._origin_display, ImportOriginDisplay)
    assert left_region.isAncestorOf(dialog._origin_display)
    assert dialog._origin_display.height() > 0


def test_category_toolbar_uses_import_object_icons(
    dialog: ImportObjectsDialog,
) -> None:
    compact_size = QSize(14, 14)
    button_size = QSize(18, 18)

    assert not dialog._category_filter_toggle.icon().isNull()
    assert not dialog._expansion_toggle_button.icon().isNull()
    assert not dialog._more_button.icon().isNull()
    assert dialog._category_filter_toggle.iconSize() == compact_size
    assert dialog._expansion_toggle_button.iconSize() == compact_size
    assert dialog._more_button.iconSize() == compact_size
    assert dialog._category_filter_toggle.size() == button_size
    assert dialog._expansion_toggle_button.size() == button_size
    assert dialog._more_button.size() == button_size

    assert dialog._category_filter_toggle.objectName() == "cranioz.import_dialog.filter_toggle"
    assert dialog._expansion_toggle_button.objectName() == (
        "cranioz.import_dialog.toggle_expansion"
    )
    assert dialog._more_button.objectName() == "cranioz.import_dialog.more"


def test_category_toolbar_aligns_search_left_and_actions_right(
    dialog: ImportObjectsDialog,
) -> None:
    layout = dialog._category_toolbar.layout()
    assert isinstance(layout, QHBoxLayout)

    search_segment = layout.itemAt(0).widget()
    actions_segment = layout.itemAt(1).widget()
    assert search_segment is dialog._category_toolbar_search_segment
    assert actions_segment is dialog._category_toolbar_actions_segment

    assert layout.stretch(0) == 1
    assert layout.stretch(1) == 0

    search_layout = search_segment.layout()
    assert isinstance(search_layout, QHBoxLayout)
    assert search_layout.itemAt(0).widget() is dialog._category_filter_toggle
    assert search_layout.itemAt(1).widget() is dialog._category_filter
    assert search_layout.itemAt(0).alignment() == Qt.AlignmentFlag.AlignLeft

    actions_layout = actions_segment.layout()
    assert isinstance(actions_layout, QHBoxLayout)
    assert actions_layout.itemAt(0).widget() is dialog._expansion_toggle_button
    assert actions_layout.itemAt(1).widget() is dialog._more_button
    assert actions_layout.count() == 2


def test_category_expansion_uses_one_toggle_button(
    dialog: ImportObjectsDialog,
) -> None:
    button = dialog._expansion_toggle_button
    expand_icon = dialog._icon("import_object_expand_all")
    collapse_icon = dialog._icon("import_object_collapse_all")
    icon_size = QSize(14, 14)

    assert not dialog._tree.all_categories_expanded
    assert button.toolTip() == "Expand all"
    assert button.accessibleName() == "Expand all"
    assert button.icon().pixmap(icon_size).toImage() == expand_icon.pixmap(icon_size).toImage()

    button.click()

    assert dialog._tree.all_categories_expanded
    assert button.toolTip() == "Collapse all"
    assert button.accessibleName() == "Collapse all"
    assert button.icon().pixmap(icon_size).toImage() == collapse_icon.pixmap(icon_size).toImage()

    _top_item_by_id(dialog._tree, "volume").setExpanded(False)
    assert not dialog._tree.all_categories_expanded
    assert button.toolTip() == "Expand all"
    assert button.icon().pixmap(icon_size).toImage() == expand_icon.pixmap(icon_size).toImage()

    button.click()

    assert dialog._tree.all_categories_expanded
    assert button.toolTip() == "Collapse all"

    button.click()

    assert not dialog._tree.all_categories_expanded
    assert button.toolTip() == "Expand all"


def test_category_filter_toggle_shows_and_hides_filter(
    dialog: ImportObjectsDialog,
) -> None:
    assert dialog._category_filter.isHidden()
    assert dialog._category_filter_toggle.toolTip() == "Show filter"

    dialog._category_filter_toggle.click()
    assert not dialog._category_filter.isHidden()
    assert dialog._category_filter_toggle.toolTip() == "Hide filter"

    dialog._category_filter.setText("dicom")
    dialog._category_filter_toggle.click()

    scans = _top_item_by_id(dialog._tree, "scans")
    volume = _top_item_by_id(dialog._tree, "volume")
    assert dialog._category_filter.isHidden()
    assert dialog._category_filter.text() == ""
    assert dialog._category_filter_toggle.toolTip() == "Show filter"
    assert not scans.isHidden()
    assert not volume.isHidden()


def test_category_filter_updates_visible_categories(
    dialog: ImportObjectsDialog,
) -> None:
    dialog._category_filter.setText("dicom")

    scans = _top_item_by_id(dialog._tree, "scans")
    volume = _top_item_by_id(dialog._tree, "volume")
    assert scans.isHidden()
    assert not volume.isHidden()
    assert dialog._clear_filter_action.isEnabled()

    dialog._clear_filter_action.trigger()

    assert dialog._category_filter.text() == ""
    assert not scans.isHidden()
    assert not volume.isHidden()


def test_validation_reason_without_selection(dialog: ImportObjectsDialog) -> None:
    reason = dialog._validation_reason()
    assert reason is not None
    assert reason == "Select a category and a subcategory."


def test_validation_reason_without_origin(dialog: ImportObjectsDialog) -> None:
    _select(dialog._tree, "scans", "arches")
    assert dialog._category_id == CategoryId("scans")
    assert dialog._subcategory_id == SubcategoryId("arches")
    # Origin not yet selected -> validation should ask for origin.
    reason = dialog._validation_reason()
    assert reason is not None
    assert reason == "Select the data origin."


def test_selecting_category_shows_origins_in_left_panel(
    dialog: ImportObjectsDialog,
) -> None:
    assert dialog._origin_display._cards_container.isHidden()

    _select(dialog._tree, "scans", "arches")
    assert dialog._category_id == CategoryId("scans")
    assert dialog._subcategory_id == SubcategoryId("arches")
    # Origin cards container should be visible.
    assert not dialog._origin_display._cards_container.isHidden()


def test_selecting_origin_shows_source_panel(dialog: ImportObjectsDialog) -> None:
    _select(dialog._tree, "scans", "arches")
    assert dialog._file_navigator.isHidden()
    _click_origin(dialog, ImportOrigin.FROM_FILE)

    assert dialog._origin == ImportOrigin.FROM_FILE
    # Source panel should be visible in the right selection area.
    assert not dialog._file_navigator.isHidden()
    assert dialog.primary_button is not None
    assert not dialog.primary_button.isEnabled()  # source not yet selected


def test_selecting_source_enables_primary_action(
    dialog: ImportObjectsDialog,
) -> None:
    _select(dialog._tree, "scans", "arches")
    _click_origin(dialog, ImportOrigin.FROM_FILE)
    dialog._file_navigator.selection_changed.emit((Path("arch.stl"),))

    assert dialog.primary_button is not None
    assert dialog.primary_button.isEnabled()


def test_clearing_source_selection_disables_primary_action(
    dialog: ImportObjectsDialog,
) -> None:
    _select(dialog._tree, "scans", "arches")
    _click_origin(dialog, ImportOrigin.FROM_FILE)
    dialog._file_navigator.selection_changed.emit((Path("arch.stl"),))
    assert dialog.primary_button.isEnabled()

    dialog._file_navigator.selection_changed.emit(())
    assert dialog._source is None
    assert not dialog.primary_button.isEnabled()


def test_build_request_without_source_returns_none(
    dialog: ImportObjectsDialog,
) -> None:
    _select(dialog._tree, "scans", "arches")
    _click_origin(dialog, ImportOrigin.FROM_FILE)
    assert dialog._build_request() is None


def test_build_request_produces_immutable_request(
    dialog: ImportObjectsDialog,
) -> None:
    _select(dialog._tree, "scans", "arches")
    _click_origin(dialog, ImportOrigin.FROM_FILE)
    source_path = Path("arch.stl")
    dialog._file_navigator.selection_changed.emit((source_path,))

    assert dialog.primary_button is not None
    assert dialog.primary_button.isEnabled()

    request = dialog._build_request()
    assert isinstance(request, ImportRequest)
    assert request.context == ImportContext(
        project_id=_PROJECT_ID,
        category=CategoryId("scans"),
        subcategory=SubcategoryId("arches"),
    )
    assert request.source == ImportSource(
        origin=ImportOrigin.FROM_FILE,
        structure=SourceStructure.FILE,
        paths=(source_path,),
    )
    assert request.options == ImportOptions()

    with pytest.raises(FrozenInstanceError):
        request.context = None  # type: ignore[misc]


def test_accept_returns_request(dialog: ImportObjectsDialog) -> None:
    _select(dialog._tree, "scans", "arches")
    _click_origin(dialog, ImportOrigin.FROM_FILE)
    dialog._file_navigator.selection_changed.emit((Path("arch.stl"),))
    dialog.primary_button.click()
    assert dialog.result() == QDialog.DialogCode.Accepted
    request = dialog.request()
    assert isinstance(request, ImportRequest)
    assert request.context.category == CategoryId("scans")


def test_cancel_returns_no_request(dialog: ImportObjectsDialog) -> None:
    dialog.cancel_button.click()
    assert dialog.result() == QDialog.DialogCode.Rejected
    assert dialog.request() is None


def test_retranslate_preserves_selection(
    dialog: ImportObjectsDialog,
) -> None:
    _select(dialog._tree, "scans", "arches")
    _click_origin(dialog, ImportOrigin.FROM_FILE)
    dialog._file_navigator.selection_changed.emit((Path("arch.stl"),))
    assert dialog.primary_button is not None
    assert dialog.primary_button.isEnabled()

    dialog.retranslate_ui()

    assert dialog._category_id == CategoryId("scans")
    assert dialog._subcategory_id == SubcategoryId("arches")
    assert dialog._source is not None
    assert dialog.primary_button.isEnabled()


def test_selection_title_survives_state_changes(dialog: ImportObjectsDialog) -> None:
    # Processa o deleteLater() pendente para expor um título destruído.
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    _select(dialog._tree, "scans", "arches")
    _click_origin(dialog, ImportOrigin.FROM_FILE)
    dialog.retranslate_ui()

    layout = dialog._selection_area.layout()
    assert layout is not None
    item = layout.itemAt(0)
    assert item is not None
    assert item.widget() is dialog._selection_title
