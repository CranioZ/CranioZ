"""Unit tests for the reusable item-selection dialog."""

from __future__ import annotations

import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QAbstractItemView, QDialog, QLabel, QListWidget

from cranioz.ui.dialogs.base import (
    ItemDescriptor,
    ItemSelectionDialog,
    ItemSelectionRequest,
)
from cranioz.ui.icons.provider import IconProvider
from cranioz.ui.widgets.advanced import SearchField


def _items() -> tuple[ItemDescriptor, ...]:
    return (
        ItemDescriptor(
            item_id="item.alpha",
            title="Alpha",
            description="First item",
            tags=("one", "imaging"),
        ),
        ItemDescriptor(
            item_id="item.beta",
            title="Beta",
            description="Second item",
            tags=("two",),
        ),
        ItemDescriptor(
            item_id="item.gamma",
            title="Gamma",
            description="Third item",
            tags=("three",),
        ),
    )


def _dialog(
    icon_provider: IconProvider,
    *,
    items: tuple[ItemDescriptor, ...] | None = None,
    allow_multiple: bool = False,
) -> ItemSelectionDialog:
    return ItemSelectionDialog(
        "Select item",
        items=_items() if items is None else items,
        primary_action="Add",
        icon_provider=icon_provider,
        allow_multiple=allow_multiple,
    )


def _list_widget(dialog: ItemSelectionDialog) -> QListWidget:
    widget = dialog.findChild(QListWidget, "cranioz.dialog.item_selection.list")
    assert widget is not None
    return widget


def _search_field(dialog: ItemSelectionDialog) -> SearchField:
    widget = dialog.findChild(SearchField, "cranioz.dialog.item_selection.search")
    assert widget is not None
    return widget


def test_renders_items_in_supplied_order(qtbot, icon_provider: IconProvider) -> None:
    dialog = _dialog(icon_provider)
    qtbot.addWidget(dialog)
    items = _list_widget(dialog)

    assert items.selectionMode() == QAbstractItemView.SelectionMode.SingleSelection
    assert dialog.is_multiple_selection() is False
    assert [items.item(index).data(Qt.ItemDataRole.UserRole) for index in range(items.count())] == [
        "item.alpha",
        "item.beta",
        "item.gamma",
    ]
    assert items.item(0).text() == "Alpha\nFirst item"


def test_single_selection_returns_stable_request(qtbot, icon_provider: IconProvider) -> None:
    dialog = _dialog(icon_provider)
    qtbot.addWidget(dialog)
    dialog.show()
    items = _list_widget(dialog)
    items.item(1).setSelected(True)

    primary = dialog.primary_button
    assert primary is not None
    assert primary.isEnabled() is True
    QTest.mouseClick(primary, Qt.MouseButton.LeftButton)

    assert dialog.result() == QDialog.DialogCode.Accepted
    assert dialog.request() == ItemSelectionRequest(("item.beta",))


def test_multiple_selection_preserves_supplied_order(qtbot, icon_provider: IconProvider) -> None:
    dialog = _dialog(icon_provider, allow_multiple=True)
    qtbot.addWidget(dialog)
    dialog.show()
    items = _list_widget(dialog)
    items.item(2).setSelected(True)
    items.item(0).setSelected(True)

    primary = dialog.primary_button
    assert primary is not None
    QTest.mouseClick(primary, Qt.MouseButton.LeftButton)

    assert dialog.is_multiple_selection() is True
    assert items.selectionMode() == QAbstractItemView.SelectionMode.ExtendedSelection
    assert dialog.request() == ItemSelectionRequest(("item.alpha", "item.gamma"))


def test_cancel_has_no_request_or_selection_side_effect(qtbot, icon_provider: IconProvider) -> None:
    dialog = _dialog(icon_provider)
    qtbot.addWidget(dialog)
    dialog.show()
    _list_widget(dialog).item(0).setSelected(True)

    cancel = dialog.cancel_button
    assert cancel is not None
    QTest.mouseClick(cancel, Qt.MouseButton.LeftButton)

    assert dialog.result() == QDialog.DialogCode.Rejected
    assert dialog.request() is None


def test_search_matches_title_description_and_tags(qtbot, icon_provider: IconProvider) -> None:
    dialog = _dialog(icon_provider)
    qtbot.addWidget(dialog)
    dialog.show()
    items = _list_widget(dialog)
    search = _search_field(dialog)

    search.set_text("imaging")

    assert items.item(0).isHidden() is False
    assert items.item(1).isHidden() is True
    assert items.item(2).isHidden() is True

    search.set_text("second")
    assert items.item(0).isHidden() is True
    assert items.item(1).isHidden() is False

    search.set_text("gamma three")
    assert items.item(2).isHidden() is False


def test_no_matches_shows_empty_state_and_disables_primary(
    qtbot, icon_provider: IconProvider
) -> None:
    dialog = _dialog(icon_provider)
    qtbot.addWidget(dialog)
    dialog.show()

    _search_field(dialog).set_text("does-not-exist")

    empty = dialog.findChild(QLabel, "cranioz.dialog.item_selection.empty")
    assert empty is not None
    assert empty.isHidden() is False
    assert "match" in empty.text().casefold()
    assert dialog.primary_button is not None
    assert dialog.primary_button.isEnabled() is False


def test_filter_clears_a_selection_that_no_longer_matches(
    qtbot, icon_provider: IconProvider
) -> None:
    dialog = _dialog(icon_provider)
    qtbot.addWidget(dialog)
    dialog.show()
    items = _list_widget(dialog)
    items.item(0).setSelected(True)

    _search_field(dialog).set_text("Beta")

    assert items.item(0).isSelected() is False
    assert dialog.primary_button is not None
    assert dialog.primary_button.isEnabled() is False


def test_disabled_items_are_visible_but_not_selectable(qtbot, icon_provider: IconProvider) -> None:
    items = (
        ItemDescriptor(
            item_id="item.disabled",
            title="Unavailable",
            enabled=False,
            reason="Required data is missing.",
        ),
    )
    dialog = _dialog(icon_provider, items=items)
    qtbot.addWidget(dialog)
    list_widget = _list_widget(dialog)
    item = list_widget.item(0)

    assert item.isHidden() is False
    assert not (item.flags() & Qt.ItemFlag.ItemIsSelectable)
    assert item.toolTip() == "Required data is missing."
    assert dialog.primary_button is not None
    assert dialog.primary_button.isEnabled() is False


def test_empty_collection_shows_empty_state(qtbot, icon_provider: IconProvider) -> None:
    dialog = _dialog(icon_provider, items=())
    qtbot.addWidget(dialog)
    dialog.show()

    empty = dialog.findChild(QLabel, "cranioz.dialog.item_selection.empty")
    assert empty is not None
    assert empty.isHidden() is False
    assert empty.text() == "No items are available."
    assert _list_widget(dialog).isHidden() is True
    assert dialog.primary_button is not None
    assert dialog.primary_button.isEnabled() is False


def test_retranslate_updates_text_without_losing_selection(
    qtbot, icon_provider: IconProvider, monkeypatch: pytest.MonkeyPatch
) -> None:
    dialog = _dialog(icon_provider)
    qtbot.addWidget(dialog)
    dialog.show()
    _list_widget(dialog).item(0).setSelected(True)

    def _translated(key: str, source_text: str, **_params: object) -> str:
        messages = {
            "dialogs.item_selection.title": "Selecionar item",
            "dialogs.item_selection.primary": "Adicionar",
            "dialogs.item_selection.search": "Pesquisar itens",
            "dialogs.item_selection.list": "Itens",
            "dialogs.item_selection.required.single": "Selecione um item.",
        }
        return messages.get(key, source_text)

    monkeypatch.setattr(
        "cranioz.ui.dialogs.base.item_selection_dialog.tr",
        _translated,
    )

    dialog.retranslate_ui()

    search = _search_field(dialog)
    assert dialog.windowTitle() == "Selecionar item"
    assert dialog.primary_button is not None
    assert dialog.primary_button.text() == "Adicionar"
    assert search.placeholder_text() == "Pesquisar itens"
    assert _list_widget(dialog).selectedItems()
    assert dialog.primary_button.isEnabled() is True


def test_duplicate_item_ids_are_rejected(qtbot, icon_provider: IconProvider) -> None:
    duplicate = ItemDescriptor(item_id="same", title="First")
    with pytest.raises(ValueError, match="unique"):
        _dialog(
            icon_provider,
            items=(duplicate, ItemDescriptor(item_id="same", title="Second")),
        )
