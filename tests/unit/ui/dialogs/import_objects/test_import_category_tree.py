"""Tests for the category and subcategory tree widget."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QTreeWidgetItem

from cranioz.application.importing.contracts import CategoryId, SubcategoryId
from cranioz.application.importing.registry import ImportRegistry
from cranioz.ui.dialogs.import_objects.import_category_tree import ImportCategoryTree


def _find_top_item(tree: ImportCategoryTree, category_id: str) -> QTreeWidgetItem:
    for index in range(tree.topLevelItemCount()):
        item = tree.topLevelItem(index)
        if item is not None and item.data(0, Qt.ItemDataRole.UserRole) == category_id:
            return item
    raise AssertionError(f"Top-level category {category_id!r} not found")


def test_uses_reduced_subcategory_indentation(
    qtbot,
    fake_registry: ImportRegistry,
) -> None:
    tree = ImportCategoryTree(fake_registry)
    qtbot.addWidget(tree)

    assert tree.indentation() == 10


def test_populates_categories_and_subcategories(qtbot, fake_registry: ImportRegistry) -> None:
    tree = ImportCategoryTree(fake_registry)
    qtbot.addWidget(tree)

    assert tree.topLevelItemCount() == 2

    volume = _find_top_item(tree, "volume")
    assert volume.text(0) == "Volume"
    assert volume.childCount() == 1
    assert volume.child(0).text(0) == "DICOM"

    scans = _find_top_item(tree, "scans")
    assert scans.text(0) == "Scans"
    assert scans.childCount() == 1
    assert scans.child(0).text(0) == "Arches"

    # Architectural order (§5.1): Volume precedes Scans.
    assert tree.topLevelItem(0) is volume
    assert tree.topLevelItem(1) is scans


def test_selection_emits_correct_signals(qtbot, fake_registry: ImportRegistry) -> None:
    tree = ImportCategoryTree(fake_registry)
    qtbot.addWidget(tree)

    emitted = []
    tree.selection_changed.connect(lambda c, s: emitted.append((c, s)))

    scans = _find_top_item(tree, "scans")
    sub1 = scans.child(0)
    tree.setCurrentItem(sub1)

    assert emitted == [(CategoryId("scans"), SubcategoryId("arches"))]


def test_selection_reset_emits_none(qtbot, fake_registry: ImportRegistry) -> None:
    tree = ImportCategoryTree(fake_registry)
    qtbot.addWidget(tree)

    emitted = []
    tree.selection_changed.connect(lambda c, s: emitted.append((c, s)))

    scans = _find_top_item(tree, "scans")
    tree.setCurrentItem(scans.child(0))
    tree.reset_selection()

    assert emitted[-1] == (None, None)


def test_retranslate_preserves_selection(qtbot, fake_registry: ImportRegistry) -> None:
    tree = ImportCategoryTree(fake_registry)
    qtbot.addWidget(tree)

    scans = _find_top_item(tree, "scans")
    sub1 = scans.child(0)
    tree.setCurrentItem(sub1)

    tree.retranslate_ui()

    selected = tree.selectedItems()
    assert len(selected) == 1
    assert selected[0].data(0, Qt.ItemDataRole.UserRole) == "scans"
    assert selected[0].data(0, Qt.ItemDataRole.UserRole + 1) == "arches"


def test_filter_items_matches_categories_and_subcategories(
    qtbot,
    fake_registry: ImportRegistry,
) -> None:
    tree = ImportCategoryTree(fake_registry)
    qtbot.addWidget(tree)

    scans = _find_top_item(tree, "scans")
    volume = _find_top_item(tree, "volume")

    tree.filter_items("dicom")
    assert scans.isHidden()
    assert not volume.isHidden()
    assert not volume.child(0).isHidden()

    tree.filter_items("scans")
    assert not scans.isHidden()
    assert not scans.child(0).isHidden()
    assert volume.isHidden()


def test_filter_items_resets_hidden_selection(
    qtbot,
    fake_registry: ImportRegistry,
) -> None:
    tree = ImportCategoryTree(fake_registry)
    qtbot.addWidget(tree)

    emitted = []
    tree.selection_changed.connect(lambda c, s: emitted.append((c, s)))

    scans = _find_top_item(tree, "scans")
    tree.setCurrentItem(scans.child(0))

    tree.filter_items("dicom")

    assert emitted[-1] == (None, None)
    assert tree.currentItem() is None


def test_expand_and_collapse_all(qtbot, fake_registry: ImportRegistry) -> None:
    tree = ImportCategoryTree(fake_registry)
    qtbot.addWidget(tree)

    tree.collapse_all()
    assert all(
        not tree.topLevelItem(index).isExpanded() for index in range(tree.topLevelItemCount())
    )

    tree.expand_all()
    assert all(tree.topLevelItem(index).isExpanded() for index in range(tree.topLevelItemCount()))


def test_toggle_expansion_tracks_aggregate_category_state(
    qtbot,
    fake_registry: ImportRegistry,
) -> None:
    tree = ImportCategoryTree(fake_registry)
    qtbot.addWidget(tree)
    emitted_states: list[bool] = []
    tree.expansion_changed.connect(emitted_states.append)

    assert not tree.all_categories_expanded

    tree.toggle_expansion()
    assert tree.all_categories_expanded
    assert emitted_states[-1] is True

    tree.topLevelItem(0).setExpanded(False)
    assert not tree.all_categories_expanded
    assert emitted_states[-1] is False

    tree.toggle_expansion()
    assert tree.all_categories_expanded
    assert emitted_states[-1] is True

    tree.toggle_expansion()
    assert not tree.all_categories_expanded
    assert emitted_states[-1] is False
