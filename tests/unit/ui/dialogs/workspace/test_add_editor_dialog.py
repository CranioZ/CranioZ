"""Unit tests for the Workspace Editor-selection dialog."""

from __future__ import annotations

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QDialog, QLabel, QLineEdit, QToolButton

from cranioz.editors.core.editor.editor_catalog import EditorDescriptor
from cranioz.ui.dialogs.workspace import AddEditorDialog, EditorSelectionRequest
from cranioz.ui.icons.provider import IconProvider
from cranioz.ui.widgets.advanced import SearchField
from cranioz.ui.workspace.areas.area import Area
from cranioz.ui.workspace.areas.placement import Placement


def _area() -> Area:
    return Area(
        area_id="area.central",
        title="Central",
        placement=Placement.CENTRAL,
    )


def _items() -> tuple[EditorDescriptor, ...]:
    return (
        EditorDescriptor(
            editor_id="editor.tomography",
            title="Tomography",
            category="Volume",
            description="Inspect image volumes.",
            tags=("dicom", "mpr"),
        ),
        EditorDescriptor(
            editor_id="editor.professional",
            title="Professional",
            category="Professional",
            description="Manage profile preferences.",
            tags=("profile",),
        ),
        EditorDescriptor(
            editor_id="editor.three_d",
            title="3D Viewer",
            category="Volume",
            description="Inspect three-dimensional models.",
            tags=("surface",),
        ),
    )


def _dialog(
    icon_provider: IconProvider,
    *,
    items: tuple[EditorDescriptor, ...] | None = None,
    notice: str | None = None,
) -> AddEditorDialog:
    return AddEditorDialog(
        _area(),
        items=_items() if items is None else items,
        icon_provider=icon_provider,
        notice=notice,
    )


def _search_field(dialog: AddEditorDialog) -> SearchField:
    widget = dialog.findChild(SearchField, "cranioz.dialog.add_editor.search")
    assert widget is not None
    return widget


def _search_toggle(dialog: AddEditorDialog) -> QToolButton:
    widget = dialog.findChild(QToolButton, "cranioz.dialog.add_editor.search_toggle")
    assert widget is not None
    return widget


def _group_label(dialog: AddEditorDialog, editor_id: str) -> QLabel:
    card = dialog.selection_card(editor_id)
    label = card.findChild(QLabel, "cranioz.dialog.selection.card.group")
    assert label is not None
    return label


def _title_label(dialog: AddEditorDialog, editor_id: str) -> QLabel:
    card = dialog.selection_card(editor_id)
    label = card.findChild(QLabel, "cranioz.dialog.selection.card.title")
    assert label is not None
    return label


def test_items_are_rendered_as_cards_in_catalog_order(
    qtbot,
    icon_provider: IconProvider,
) -> None:
    dialog = _dialog(icon_provider)
    qtbot.addWidget(dialog)

    assert dialog.windowTitle() == "Editor list"
    assert [dialog.selection_card(item.editor_id).item_id for item in _items()] == [
        "editor.tomography",
        "editor.professional",
        "editor.three_d",
    ]
    assert _group_label(dialog, "editor.tomography").text() == "Volume"
    assert _group_label(dialog, "editor.professional").text() == "Professional"


def test_cards_are_compact_emphasize_category_and_move_description_to_tooltip(
    qtbot,
    icon_provider: IconProvider,
) -> None:
    dialog = _dialog(icon_provider)
    qtbot.addWidget(dialog)

    card = dialog.selection_card("editor.tomography")
    description = card.findChild(QLabel, "cranioz.dialog.selection.card.description")

    assert card.minimumHeight() == 64
    assert card.maximumHeight() == 88
    assert _group_label(dialog, "editor.tomography").property("role") == "title"
    assert _title_label(dialog, "editor.tomography").property("role") == "subtitle"
    assert description is not None
    assert description.isHidden() is True
    assert card.toolTip() == "Inspect image volumes."


def test_search_is_positioned_above_the_cards(
    qtbot,
    icon_provider: IconProvider,
) -> None:
    dialog = _dialog(icon_provider)
    qtbot.addWidget(dialog)
    dialog.show()
    qtbot.wait(10)

    toggle_y = _search_toggle(dialog).mapTo(dialog, QPoint(0, 0)).y()
    card_y = dialog.selection_card("editor.tomography").mapTo(dialog, QPoint(0, 0)).y()

    assert toggle_y < card_y


def test_missing_selection_does_not_show_required_label(
    qtbot,
    icon_provider: IconProvider,
) -> None:
    dialog = _dialog(icon_provider)
    qtbot.addWidget(dialog)
    dialog.show()

    validation = dialog.findChild(QLabel, "cranioz.dialog.validation")

    assert validation is not None
    assert validation.isHidden() is True
    assert dialog.primary_button is not None
    assert dialog.primary_button.isEnabled() is False
    assert dialog.primary_button.toolTip() == "Select an editor."


def test_title_and_context_are_parameterized(
    qtbot,
    icon_provider: IconProvider,
) -> None:
    dialog = AddEditorDialog(
        _area(),
        items=_items(),
        icon_provider=icon_provider,
        title="Add a viewer to {area}",
        context_text="Target Area: {area}",
    )
    qtbot.addWidget(dialog)

    context = dialog.findChild(QLabel, "cranioz.dialog.add_editor.context")
    assert context is not None
    assert dialog.windowTitle() == "Add a viewer to Central"
    assert context.text() == "Target Area: Central"
    assert context.isHidden() is False


def test_context_is_hidden_in_the_minimal_default_layout(
    qtbot,
    icon_provider: IconProvider,
) -> None:
    dialog = _dialog(icon_provider)
    qtbot.addWidget(dialog)

    context = dialog.findChild(QLabel, "cranioz.dialog.add_editor.context")
    assert context is not None
    assert context.isHidden() is True


def test_search_starts_collapsed_and_toggles(
    qtbot,
    icon_provider: IconProvider,
) -> None:
    dialog = _dialog(icon_provider)
    qtbot.addWidget(dialog)
    dialog.show()
    search = _search_field(dialog)
    toggle = _search_toggle(dialog)

    assert search.isHidden() is True
    assert toggle.toolTip() == "Show search"

    QTest.mouseClick(toggle, Qt.MouseButton.LeftButton)
    assert search.isHidden() is False
    assert toggle.toolTip() == "Hide search"

    QTest.mouseClick(toggle, Qt.MouseButton.LeftButton)
    assert search.isHidden() is True
    assert toggle.toolTip() == "Show search"


def test_accept_returns_area_and_editor_identifiers(
    qtbot,
    icon_provider: IconProvider,
) -> None:
    dialog = _dialog(icon_provider)
    qtbot.addWidget(dialog)
    dialog.show()
    card = dialog.selection_card("editor.professional")
    QTest.mouseClick(card, Qt.MouseButton.LeftButton)

    primary = dialog.primary_button
    assert primary is not None
    assert primary.isEnabled() is True
    QTest.mouseClick(primary, Qt.MouseButton.LeftButton)

    assert dialog.result() == QDialog.DialogCode.Accepted
    assert dialog.request() == EditorSelectionRequest(
        area_id="area.central",
        editor_id="editor.professional",
    )


def test_cancel_returns_no_request(qtbot, icon_provider: IconProvider) -> None:
    dialog = _dialog(icon_provider)
    qtbot.addWidget(dialog)
    dialog.show()
    QTest.mouseClick(
        dialog.selection_card("editor.tomography"),
        Qt.MouseButton.LeftButton,
    )

    cancel = dialog.cancel_button
    assert cancel is not None
    QTest.mouseClick(cancel, Qt.MouseButton.LeftButton)

    assert dialog.result() == QDialog.DialogCode.Rejected
    assert dialog.request() is None


def test_search_filters_cards(
    qtbot,
    icon_provider: IconProvider,
) -> None:
    dialog = _dialog(icon_provider)
    qtbot.addWidget(dialog)
    dialog.show()
    search = _search_field(dialog)

    search.set_text("dicom")

    assert dialog.selection_card("editor.tomography").isHidden() is False
    assert dialog.selection_card("editor.three_d").isHidden() is True
    assert dialog.selection_card("editor.professional").isHidden() is True

    search.set_text("professional")
    assert dialog.selection_card("editor.tomography").isHidden() is True
    assert dialog.selection_card("editor.professional").isHidden() is False


def test_category_is_searchable_without_being_duplicated_as_a_tag(
    qtbot,
    icon_provider: IconProvider,
) -> None:
    dialog = _dialog(icon_provider)
    qtbot.addWidget(dialog)
    dialog.show()

    assert dialog._items[0].tags == ("dicom", "mpr")
    _search_field(dialog).set_text("volume")
    assert dialog.selection_card("editor.tomography").isHidden() is False


def test_no_match_shows_explanation_and_disables_primary(
    qtbot,
    icon_provider: IconProvider,
) -> None:
    dialog = _dialog(icon_provider)
    qtbot.addWidget(dialog)
    dialog.show()

    _search_field(dialog).set_text("does-not-exist")

    empty = dialog.findChild(QLabel, "cranioz.dialog.add_editor.empty")
    assert empty is not None
    assert empty.isHidden() is False
    assert "match" in empty.text().casefold()
    assert dialog.primary_button is not None
    assert dialog.primary_button.isEnabled() is False


def test_filter_clears_a_selection_that_no_longer_matches(
    qtbot,
    icon_provider: IconProvider,
) -> None:
    dialog = _dialog(icon_provider)
    qtbot.addWidget(dialog)
    dialog.show()
    QTest.mouseClick(
        dialog.selection_card("editor.tomography"),
        Qt.MouseButton.LeftButton,
    )

    _search_field(dialog).set_text("professional")

    assert dialog.selection_card("editor.tomography").is_selected() is False
    assert dialog.primary_button is not None
    assert dialog.primary_button.isEnabled() is False


def test_empty_catalog_shows_explicit_empty_state(
    qtbot,
    icon_provider: IconProvider,
) -> None:
    dialog = _dialog(icon_provider, items=())
    qtbot.addWidget(dialog)
    dialog.show()

    empty = dialog.findChild(QLabel, "cranioz.dialog.add_editor.empty")
    assert empty is not None
    assert empty.isHidden() is False
    assert empty.text() == "No editors are available for this Area."
    assert dialog.primary_button is not None
    assert dialog.primary_button.isEnabled() is False


def test_disabled_editor_is_visible_but_not_selectable(
    qtbot,
    icon_provider: IconProvider,
) -> None:
    items = (
        EditorDescriptor(
            editor_id="editor.unavailable",
            title="Unavailable",
            category="Volume",
            enabled=False,
            reason="Required data is missing.",
        ),
    )
    dialog = _dialog(icon_provider, items=items)
    qtbot.addWidget(dialog)
    dialog.show()
    card = dialog.selection_card("editor.unavailable")

    assert card.isHidden() is False
    assert card.toolTip() == "Required data is missing."
    assert dialog.primary_button is not None
    assert dialog.primary_button.isEnabled() is False


def test_enter_on_selected_editor_accepts(
    qtbot,
    icon_provider: IconProvider,
) -> None:
    dialog = _dialog(icon_provider)
    qtbot.addWidget(dialog)
    dialog.show()
    card = dialog.selection_card("editor.tomography")
    card.setFocus()

    QTest.keyClick(card, Qt.Key.Key_Return)

    assert dialog.result() == QDialog.DialogCode.Accepted
    assert dialog.request() == EditorSelectionRequest(
        area_id="area.central",
        editor_id="editor.tomography",
    )


def test_enter_in_search_does_not_accept(
    qtbot,
    icon_provider: IconProvider,
) -> None:
    dialog = _dialog(icon_provider)
    qtbot.addWidget(dialog)
    dialog.show()
    QTest.mouseClick(_search_toggle(dialog), Qt.MouseButton.LeftButton)
    edit = _search_field(dialog).findChild(QLineEdit)
    assert edit is not None
    edit.setFocus()

    QTest.keyClick(edit, Qt.Key.Key_Return)

    assert dialog.result() == QDialog.DialogCode.Rejected
    assert dialog.request() is None


def test_stale_selection_notice_is_visible(qtbot, icon_provider: IconProvider) -> None:
    notice = "The Area changed while this dialog was open. The available editors were refreshed."
    dialog = _dialog(icon_provider, notice=notice)
    qtbot.addWidget(dialog)
    dialog.show()

    label = dialog.findChild(QLabel, "cranioz.dialog.add_editor.notice")
    assert label is not None
    assert label.isHidden() is False
    assert label.text() == notice


def test_retranslate_updates_text_without_losing_selection(
    qtbot,
    icon_provider: IconProvider,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    notice = "The Area changed while this dialog was open. The available editors were refreshed."
    dialog = _dialog(icon_provider, notice=notice)
    qtbot.addWidget(dialog)
    dialog.show()
    QTest.mouseClick(
        dialog.selection_card("editor.tomography"),
        Qt.MouseButton.LeftButton,
    )

    def _translated(key: str, source_text: str, **params: object) -> str:
        messages = {
            "workspace.add_editor.title": "Lista de editores",
            "workspace.add_editor.context": "Escolha um editor para a Área {area}.",
            "workspace.add_editor.primary": "Adicionar",
            "workspace.add_editor.search": "Pesquisar editores",
            "workspace.add_editor.list": "Editores disponíveis",
            "workspace.add_editor.required": "Selecione um editor.",
            "workspace.add_editor.notice": "A Área foi atualizada.",
            "workspace.add_editor.show_search": "Mostrar pesquisa",
            "workspace.add_editor.editor.tomography": "Tomografia",
            "workspace.add_editor.editor.professional": "Profissional",
            "workspace.add_editor.category.volume": "Volume",
            "workspace.add_editor.category.professional": "Profissional",
        }
        return messages.get(key, source_text).format(**params)

    monkeypatch.setattr(
        "cranioz.ui.dialogs.base.selection_dialog_base.tr",
        _translated,
    )
    monkeypatch.setattr(
        "cranioz.ui.dialogs.workspace.add_editor_dialog.tr",
        _translated,
    )

    dialog.retranslate_ui()

    assert dialog.windowTitle() == "Lista de editores"
    assert _search_field(dialog).placeholder_text() == "Pesquisar editores"
    assert dialog.primary_button is not None
    assert dialog.primary_button.text() == "Adicionar"
    assert dialog.primary_button.isEnabled() is True
    assert _group_label(dialog, "editor.tomography").text() == "Volume"
    assert _group_label(dialog, "editor.professional").text() == "Profissional"
    assert _title_label(dialog, "editor.tomography").text() == "Tomografia"
    assert _title_label(dialog, "editor.professional").text() == "Profissional"
    notice_label = dialog.findChild(QLabel, "cranioz.dialog.add_editor.notice")
    assert notice_label is not None
    assert notice_label.text() == "A Área foi atualizada."
    assert dialog.selection_card("editor.tomography").is_selected() is True


def test_duplicate_editor_ids_are_rejected(
    qtbot,
    icon_provider: IconProvider,
) -> None:
    del qtbot
    duplicate = EditorDescriptor(
        editor_id="editor.same",
        title="First",
        category="Volume",
    )
    with pytest.raises(ValueError, match="unique"):
        _dialog(
            icon_provider,
            items=(
                duplicate,
                EditorDescriptor(
                    editor_id="editor.same",
                    title="Second",
                    category="Volume",
                ),
            ),
        )
