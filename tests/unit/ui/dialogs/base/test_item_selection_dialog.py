"""Unit tests for the reusable card-based item-selection dialog."""

from __future__ import annotations

import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QDialog, QLabel, QToolButton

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
            group="Group one",
            tags=("one", "imaging"),
        ),
        ItemDescriptor(
            item_id="item.beta",
            title="Beta",
            description="Second item",
            group="Group one",
            tags=("two",),
        ),
        ItemDescriptor(
            item_id="item.gamma",
            title="Gamma",
            description="Third item",
            group="Group two",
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


def _search_field(dialog: ItemSelectionDialog) -> SearchField:
    widget = dialog.findChild(SearchField, "cranioz.dialog.item_selection.search")
    assert widget is not None
    return widget


def _search_toggle(dialog: ItemSelectionDialog) -> QToolButton:
    widget = dialog.findChild(QToolButton, "cranioz.dialog.item_selection.search_toggle")
    assert widget is not None
    return widget


def test_renders_items_as_ordered_cards(qtbot, icon_provider: IconProvider) -> None:
    dialog = _dialog(icon_provider)
    qtbot.addWidget(dialog)

    cards = [dialog.selection_card(item.item_id) for item in _items()]

    assert dialog.is_multiple_selection() is False
    assert [card.item_id for card in cards] == [
        "item.alpha",
        "item.beta",
        "item.gamma",
    ]
    assert cards[0].property("class") == "selection_card"
    alpha_title = cards[0].findChild(QLabel, "cranioz.dialog.selection.card.title")
    assert alpha_title is not None
    assert alpha_title.text() == "Alpha"


def test_single_selection_returns_stable_request(qtbot, icon_provider: IconProvider) -> None:
    dialog = _dialog(icon_provider)
    qtbot.addWidget(dialog)
    dialog.show()
    card = dialog.selection_card("item.beta")
    QTest.mouseClick(card, Qt.MouseButton.LeftButton)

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
    QTest.mouseClick(dialog.selection_card("item.gamma"), Qt.MouseButton.LeftButton)
    QTest.mouseClick(dialog.selection_card("item.alpha"), Qt.MouseButton.LeftButton)

    primary = dialog.primary_button
    assert primary is not None
    QTest.mouseClick(primary, Qt.MouseButton.LeftButton)

    assert dialog.is_multiple_selection() is True
    assert dialog.request() == ItemSelectionRequest(("item.alpha", "item.gamma"))


def test_single_selection_replaces_previous_card(qtbot, icon_provider: IconProvider) -> None:
    dialog = _dialog(icon_provider)
    qtbot.addWidget(dialog)
    dialog.show()

    QTest.mouseClick(dialog.selection_card("item.alpha"), Qt.MouseButton.LeftButton)
    QTest.mouseClick(dialog.selection_card("item.beta"), Qt.MouseButton.LeftButton)

    assert dialog.selection_card("item.alpha").is_selected() is False
    assert dialog.selection_card("item.beta").is_selected() is True


def test_cancel_has_no_request_or_selection_side_effect(qtbot, icon_provider: IconProvider) -> None:
    dialog = _dialog(icon_provider)
    qtbot.addWidget(dialog)
    dialog.show()
    QTest.mouseClick(dialog.selection_card("item.alpha"), Qt.MouseButton.LeftButton)

    cancel = dialog.cancel_button
    assert cancel is not None
    QTest.mouseClick(cancel, Qt.MouseButton.LeftButton)

    assert dialog.result() == QDialog.DialogCode.Rejected
    assert dialog.request() is None


def test_search_is_hidden_until_toggled_and_can_be_hidden_again(
    qtbot, icon_provider: IconProvider
) -> None:
    dialog = _dialog(icon_provider)
    qtbot.addWidget(dialog)
    dialog.show()
    search = _search_field(dialog)
    toggle = _search_toggle(dialog)

    assert search.isHidden() is True

    QTest.mouseClick(toggle, Qt.MouseButton.LeftButton)
    assert search.isHidden() is False
    assert toggle.toolTip() == "Hide search"

    search.set_text("alpha")
    QTest.mouseClick(toggle, Qt.MouseButton.LeftButton)

    assert search.isHidden() is True
    assert search.text() == ""
    assert dialog.selection_card("item.alpha").isHidden() is False
    assert toggle.toolTip() == "Show search"


def test_search_matches_title_description_group_and_tags(
    qtbot, icon_provider: IconProvider
) -> None:
    dialog = _dialog(icon_provider)
    qtbot.addWidget(dialog)
    dialog.show()
    search = _search_field(dialog)

    search.set_text("imaging")
    assert dialog.selection_card("item.alpha").isHidden() is False
    assert dialog.selection_card("item.beta").isHidden() is True
    assert dialog.selection_card("item.gamma").isHidden() is True

    search.set_text("second")
    assert dialog.selection_card("item.alpha").isHidden() is True
    assert dialog.selection_card("item.beta").isHidden() is False

    search.set_text("group two")
    assert dialog.selection_card("item.gamma").isHidden() is False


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
    QTest.mouseClick(dialog.selection_card("item.alpha"), Qt.MouseButton.LeftButton)

    _search_field(dialog).set_text("Beta")

    assert dialog.selection_card("item.alpha").is_selected() is False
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
    dialog.show()
    card = dialog.selection_card("item.disabled")

    assert card.isHidden() is False
    assert card.toolTip() == "Required data is missing."
    assert card.focusPolicy() is Qt.FocusPolicy.NoFocus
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
    assert dialog.primary_button is not None
    assert dialog.primary_button.isEnabled() is False


def test_enter_on_selected_card_accepts(qtbot, icon_provider: IconProvider) -> None:
    dialog = _dialog(icon_provider)
    qtbot.addWidget(dialog)
    dialog.show()
    card = dialog.selection_card("item.alpha")
    card.setFocus()

    QTest.keyClick(card, Qt.Key.Key_Return)

    assert dialog.result() == QDialog.DialogCode.Accepted
    assert dialog.request() == ItemSelectionRequest(("item.alpha",))


def test_retranslate_updates_text_without_losing_selection(
    qtbot, icon_provider: IconProvider, monkeypatch: pytest.MonkeyPatch
) -> None:
    dialog = _dialog(icon_provider)
    qtbot.addWidget(dialog)
    dialog.show()
    QTest.mouseClick(dialog.selection_card("item.alpha"), Qt.MouseButton.LeftButton)

    def _translated(key: str, source_text: str, **_params: object) -> str:
        messages = {
            "dialogs.item_selection.title": "Selecionar item",
            "dialogs.item_selection.primary": "Adicionar",
            "dialogs.item_selection.search": "Pesquisar itens",
            "dialogs.item_selection.list": "Itens",
            "dialogs.item_selection.required": "Selecione um item.",
            "dialogs.item_selection.search.show": "Mostrar pesquisa",
        }
        return messages.get(key, source_text)

    monkeypatch.setattr(
        "cranioz.ui.dialogs.base.selection_dialog_base.tr",
        _translated,
    )

    dialog.retranslate_ui()

    search = _search_field(dialog)
    assert dialog.windowTitle() == "Selecionar item"
    assert dialog.primary_button is not None
    assert dialog.primary_button.text() == "Adicionar"
    assert search.placeholder_text() == "Pesquisar itens"
    assert dialog.selection_card("item.alpha").is_selected() is True
    assert dialog.primary_button.isEnabled() is True


def test_duplicate_item_ids_are_rejected(qtbot, icon_provider: IconProvider) -> None:
    duplicate = ItemDescriptor(item_id="same", title="First")
    with pytest.raises(ValueError, match="unique"):
        _dialog(
            icon_provider,
            items=(duplicate, ItemDescriptor(item_id="same", title="Second")),
        )
