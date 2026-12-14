"""Unit tests for ImportObjectsDialog."""

from __future__ import annotations

from pathlib import Path

import pytest
from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QDialog, QFrame, QHBoxLayout, QSplitter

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
from cranioz.ui.dialogs.system.import_objects_dialog import ImportObjectsDialog
from cranioz.ui.dialogs.system.import_origin_selector import ImportOriginSelector
from cranioz.ui.icons.svg import default_svg_icons_root
from cranioz.ui.widgets.files import FileNavigator, FileSelectionMode

_PROJECT_ID = ProjectId("project-1")


def _select(tree, category: str, subcategory: str) -> None:
    for i in range(tree.topLevelItemCount()):
        cat_item = tree.topLevelItem(i)
        assert cat_item is not None
        if cat_item.data(0, Qt.ItemDataRole.UserRole) != category:
            continue
        for j in range(cat_item.childCount()):
            sub_item = cat_item.child(j)
            assert sub_item is not None
            if sub_item.data(0, Qt.ItemDataRole.UserRole + 1) == subcategory:
                tree.setCurrentItem(sub_item)
                return
    raise AssertionError(f"{category}.{subcategory} not found")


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
    assert not dialog._file_navigator.isEnabled()


def test_dialog_uses_configured_size_and_add_icon(dialog: ImportObjectsDialog) -> None:
    add_icon = QIcon(str(default_svg_icons_root() / "buttons" / "add.svg"))

    assert dialog.size() == QSize(800, 500)
    assert dialog.windowIcon().pixmap(12, 12).toImage() == add_icon.pixmap(12, 12).toImage()


def test_content_uses_three_resizable_regions(dialog: ImportObjectsDialog) -> None:
    content = dialog.content_widget()
    assert content is not None
    assert isinstance(content, QSplitter)
    assert content is dialog._content_splitter
    assert content.orientation() == Qt.Orientation.Horizontal
    assert content.handleWidth() == 4
    assert not content.childrenCollapsible()

    left_splitter = content.widget(0)
    assert isinstance(left_splitter, QSplitter)
    assert left_splitter is dialog._left_splitter
    assert left_splitter.orientation() == Qt.Orientation.Vertical
    assert left_splitter.handleWidth() == 4
    assert not left_splitter.childrenCollapsible()

    assert left_splitter.widget(0) is dialog._category_panel
    assert left_splitter.widget(1) is dialog._origin_panel
    assert content.widget(1) is dialog._source_region
    assert dialog._source_region.layout().itemAt(0).widget() is dialog._file_navigator
    assert isinstance(dialog._file_navigator, FileNavigator)

    regions = (
        dialog._category_panel,
        dialog._origin_panel,
        dialog._source_region,
    )
    assert all(isinstance(region, QFrame) for region in regions)
    assert all(region.property("class") == "import_dialog_region" for region in regions)
    assert dialog._category_panel.layout().itemAt(0).widget() is dialog._category_toolbar
    assert dialog._category_panel.layout().itemAt(1).widget() is dialog._tree
    assert isinstance(
        dialog._origin_panel.layout().itemAt(0).widget(),
        ImportOriginSelector,
    )


def test_category_toolbar_uses_import_object_icons(
    dialog: ImportObjectsDialog,
) -> None:
    assert not dialog._category_filter_toggle.icon().isNull()
    assert not dialog._expand_all_button.icon().isNull()
    assert not dialog._collapse_all_button.icon().isNull()
    assert not dialog._more_button.icon().isNull()

    assert dialog._category_filter_toggle.objectName() == ("cranioz.import_dialog.filter_toggle")
    assert dialog._expand_all_button.objectName() == "cranioz.import_dialog.expand_all"
    assert dialog._collapse_all_button.objectName() == "cranioz.import_dialog.collapse_all"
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
    assert actions_layout.itemAt(0).widget() is dialog._expand_all_button
    assert actions_layout.itemAt(1).widget() is dialog._collapse_all_button
    assert actions_layout.itemAt(2).widget() is dialog._more_button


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

    scans = dialog._tree.topLevelItem(0)
    volume = dialog._tree.topLevelItem(1)
    assert dialog._category_filter.isHidden()
    assert dialog._category_filter.text() == ""
    assert dialog._category_filter_toggle.toolTip() == "Show filter"
    assert not scans.isHidden()
    assert not volume.isHidden()


def test_category_filter_updates_visible_categories(
    dialog: ImportObjectsDialog,
) -> None:
    dialog._category_filter.setText("dicom")

    scans = dialog._tree.topLevelItem(0)
    volume = dialog._tree.topLevelItem(1)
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
    assert "categoria" in reason.lower() or "category" in reason.lower()


def test_selecting_category_keeps_primary_disabled_without_source(
    dialog: ImportObjectsDialog,
) -> None:
    _select(dialog._tree, "scans", "arches")
    assert dialog._category_id == CategoryId("scans")
    assert dialog._subcategory_id == SubcategoryId("arches")
    assert dialog.primary_button is not None
    assert not dialog.primary_button.isEnabled()
    assert "fonte" in dialog._validation_reason().lower() or (
        "source" in dialog._validation_reason().lower()
    )


def test_selecting_category_configures_file_navigator(
    dialog: ImportObjectsDialog,
) -> None:
    _select(dialog._tree, "scans", "arches")

    assert dialog._file_navigator.isEnabled()
    assert dialog._file_navigator.selection_mode is FileSelectionMode.FILE
    assert dialog._file_navigator.accepted_formats() == ("stl", "ply")


def test_selecting_directory_source_configures_directory_mode(
    dialog: ImportObjectsDialog,
) -> None:
    _select(dialog._tree, "volume", "dicom")

    assert dialog._file_navigator.isEnabled()
    assert dialog._file_navigator.selection_mode is FileSelectionMode.DIRECTORY
    assert dialog._file_navigator.accepted_formats() == ()


def test_clearing_navigator_selection_disables_primary_action(
    dialog: ImportObjectsDialog,
) -> None:
    _select(dialog._tree, "scans", "arches")
    dialog._file_navigator.selection_changed.emit((Path("arch.stl"),))
    assert dialog.primary_button is not None
    assert dialog.primary_button.isEnabled()

    dialog._file_navigator.selection_changed.emit(())

    assert dialog._source is None
    assert not dialog.primary_button.isEnabled()


def test_build_request_without_source_returns_none(
    dialog: ImportObjectsDialog,
) -> None:
    _select(dialog._tree, "scans", "arches")
    assert dialog._build_request() is None


def test_build_request_produces_immutable_request(
    dialog: ImportObjectsDialog,
) -> None:
    _select(dialog._tree, "scans", "arches")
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

    with pytest.raises(AttributeError):
        request.context = None  # type: ignore[misc]


def test_accept_returns_request(qtbot, fake_registry: ImportRegistry) -> None:
    dialog = ImportObjectsDialog(
        _PROJECT_ID,
        fake_registry,
        translation_service=IdentityTranslationService(),
    )
    qtbot.addWidget(dialog)
    _select(dialog._tree, "scans", "arches")
    dialog._file_navigator.selection_changed.emit((Path("arch.stl"),))
    dialog.primary_button.click()
    assert dialog.result() == QDialog.DialogCode.Accepted
    request = dialog.request()
    assert isinstance(request, ImportRequest)
    assert request.context.category == CategoryId("scans")


def test_cancel_returns_no_request(qtbot, fake_registry: ImportRegistry) -> None:
    dialog = ImportObjectsDialog(
        _PROJECT_ID,
        fake_registry,
        translation_service=IdentityTranslationService(),
    )
    qtbot.addWidget(dialog)
    dialog.cancel_button.click()
    assert dialog.result() == QDialog.DialogCode.Rejected
    assert dialog.request() is None


def test_retranslate_preserves_selection(
    dialog: ImportObjectsDialog,
) -> None:
    _select(dialog._tree, "scans", "arches")
    dialog._file_navigator.selection_changed.emit((Path("arch.stl"),))
    assert dialog.primary_button is not None
    assert dialog.primary_button.isEnabled()

    dialog.retranslate_ui()

    assert dialog._category_id == CategoryId("scans")
    assert dialog._subcategory_id == SubcategoryId("arches")
    assert dialog._source is not None
    assert dialog.primary_button.isEnabled()
