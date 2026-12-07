"""Unit tests for ImportObjectsDialog."""

from __future__ import annotations

from pathlib import Path

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog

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
def dialog(qtbot, fake_registry: ImportRegistry) -> ImportObjectsDialog:
    widget = ImportObjectsDialog(
        _PROJECT_ID,
        fake_registry,
        translation_service=IdentityTranslationService(),
    )
    qtbot.addWidget(widget)
    return widget


def test_primary_action_disabled_initially(dialog: ImportObjectsDialog) -> None:
    assert dialog.primary_button is not None
    assert not dialog.primary_button.isEnabled()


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


def test_build_request_without_source_returns_none(
    dialog: ImportObjectsDialog,
) -> None:
    _select(dialog._tree, "scans", "arches")
    assert dialog._build_request() is None


def test_build_request_produces_immutable_request(
    dialog: ImportObjectsDialog,
) -> None:
    _select(dialog._tree, "scans", "arches")
    source = ImportSource(
        origin=ImportOrigin.FROM_FILE,
        structure=SourceStructure.FILE,
        paths=(Path("arch.stl"),),
    )
    dialog._on_source_changed(source)

    assert dialog.primary_button is not None
    assert dialog.primary_button.isEnabled()

    request = dialog._build_request()
    assert isinstance(request, ImportRequest)
    assert request.context == ImportContext(
        project_id=_PROJECT_ID,
        category=CategoryId("scans"),
        subcategory=SubcategoryId("arches"),
    )
    assert request.source == source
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
    dialog._on_source_changed(
        ImportSource(
            origin=ImportOrigin.FROM_FILE,
            structure=SourceStructure.FILE,
            paths=(Path("arch.stl"),),
        )
    )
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
    dialog._on_source_changed(
        ImportSource(
            origin=ImportOrigin.FROM_FILE,
            structure=SourceStructure.FILE,
            paths=(Path("arch.stl"),),
        )
    )
    assert dialog.primary_button is not None
    assert dialog.primary_button.isEnabled()

    dialog.retranslate_ui()

    assert dialog._category_id == CategoryId("scans")
    assert dialog._subcategory_id == SubcategoryId("arches")
    assert dialog._source is not None
    assert dialog.primary_button.isEnabled()
