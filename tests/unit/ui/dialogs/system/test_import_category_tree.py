"""Tests for the category and subcategory tree widget."""

from __future__ import annotations

from PySide6.QtCore import Qt

from cranioz.application.importing.contracts import CategoryId, SubcategoryId
from cranioz.application.importing.registry import ImportRegistry
from cranioz.ui.dialogs.system.import_category_tree import ImportCategoryTree


def test_populates_categories_and_subcategories(qtbot, fake_registry: ImportRegistry) -> None:
    tree = ImportCategoryTree(fake_registry)
    qtbot.addWidget(tree)

    assert tree.topLevelItemCount() == 2

    cat1 = tree.topLevelItem(0)
    assert cat1.text(0) == "Scans"
    assert cat1.childCount() == 1
    assert cat1.child(0).text(0) == "Arches"

    cat2 = tree.topLevelItem(1)
    assert cat2.text(0) == "Volume"
    assert cat2.childCount() == 1
    assert cat2.child(0).text(0) == "DICOM"


def test_selection_emits_correct_signals(qtbot, fake_registry: ImportRegistry) -> None:
    tree = ImportCategoryTree(fake_registry)
    qtbot.addWidget(tree)

    emitted = []
    tree.selection_changed.connect(lambda c, s: emitted.append((c, s)))

    # Simulates selecting the child node "Arches"
    cat1 = tree.topLevelItem(0)
    sub1 = cat1.child(0)
    tree.setCurrentItem(sub1)

    assert emitted == [(CategoryId("scans"), SubcategoryId("arches"))]


def test_selection_reset_emits_none(qtbot, fake_registry: ImportRegistry) -> None:
    tree = ImportCategoryTree(fake_registry)
    qtbot.addWidget(tree)

    emitted = []
    tree.selection_changed.connect(lambda c, s: emitted.append((c, s)))

    cat1 = tree.topLevelItem(0)
    tree.setCurrentItem(cat1.child(0))
    tree.reset_selection()

    assert emitted[-1] == (None, None)


def test_retranslate_preserves_selection(qtbot, fake_registry: ImportRegistry) -> None:
    # Simulates translation using a simple dictionary (via monkeypatch)
    tree = ImportCategoryTree(fake_registry)
    qtbot.addWidget(tree)

    sub1 = tree.topLevelItem(0).child(0)
    tree.setCurrentItem(sub1)

    # TODO: Test monkeypatch on _tr_service to verify text update,
    # while keeping the selection on "scans.arches".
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

    tree.filter_items("dicom")

    scans = tree.topLevelItem(0)
    volume = tree.topLevelItem(1)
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
    tree.setCurrentItem(tree.topLevelItem(0).child(0))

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
