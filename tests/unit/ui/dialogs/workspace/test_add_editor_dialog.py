"""Unit tests for the Workspace Editor-selection dialog."""

from __future__ import annotations

import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QAbstractItemView, QDialog, QLabel, QLineEdit, QListWidget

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
            category="Visualization",
            description="Inspect image volumes.",
            tags=("dicom", "mpr"),
        ),
        EditorDescriptor(
            editor_id="editor.professional",
            title="Professional",
            category="Information",
            description="Manage profile preferences.",
            tags=("profile",),
        ),
        EditorDescriptor(
            editor_id="editor.three_d",
            title="3D Viewer",
            category="Visualization",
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


def _list_widget(dialog: AddEditorDialog) -> QListWidget:
    widget = dialog.findChild(QListWidget, "cranioz.dialog.add_editor.list")
    assert widget is not None
    return widget


def _search_field(dialog: AddEditorDialog) -> SearchField:
    widget = dialog.findChild(SearchField, "cranioz.dialog.add_editor.search")
    assert widget is not None
    return widget


def _row_for_editor(dialog: AddEditorDialog, editor_id: str):
    items = _list_widget(dialog)
    for index in range(items.count()):
        item = items.item(index)
        if item.data(Qt.ItemDataRole.UserRole) == editor_id:
            return item
    raise AssertionError(f"row not found for {editor_id!r}")


def test_items_are_grouped_by_category_in_first_appearance_order(
    qtbot,
    icon_provider: IconProvider,
) -> None:
    dialog = _dialog(icon_provider)
    qtbot.addWidget(dialog)
    list_widget = _list_widget(dialog)

    assert list_widget.selectionMode() == QAbstractItemView.SelectionMode.SingleSelection
    rows = [list_widget.item(index) for index in range(list_widget.count())]
    assert [row.text() for row in rows[:1]] == ["Visualization"]
    assert [row.data(Qt.ItemDataRole.UserRole) for row in rows] == [
        None,
        "editor.tomography",
        "editor.three_d",
        None,
        "editor.professional",
    ]
    assert all(row.data(Qt.ItemDataRole.UserRole) is not None for row in rows[1:3])
    assert not (rows[0].flags() & Qt.ItemFlag.ItemIsSelectable)
    assert not (rows[3].flags() & Qt.ItemFlag.ItemIsSelectable)
    assert rows[1].text() == "Tomography\nInspect image volumes."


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


def test_accept_returns_area_and_editor_identifiers(
    qtbot,
    icon_provider: IconProvider,
) -> None:
    dialog = _dialog(icon_provider)
    qtbot.addWidget(dialog)
    dialog.show()
    _row_for_editor(dialog, "editor.professional").setSelected(True)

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
    _row_for_editor(dialog, "editor.tomography").setSelected(True)

    cancel = dialog.cancel_button
    assert cancel is not None
    QTest.mouseClick(cancel, Qt.MouseButton.LeftButton)

    assert dialog.result() == QDialog.DialogCode.Rejected
    assert dialog.request() is None


def test_search_filters_items_and_hides_empty_category_headers(
    qtbot,
    icon_provider: IconProvider,
) -> None:
    dialog = _dialog(icon_provider)
    qtbot.addWidget(dialog)
    dialog.show()
    search = _search_field(dialog)

    search.set_text("dicom")

    assert _row_for_editor(dialog, "editor.tomography").isHidden() is False
    assert _row_for_editor(dialog, "editor.three_d").isHidden() is True
    assert _row_for_editor(dialog, "editor.professional").isHidden() is True
    visualization_header = _list_widget(dialog).item(0)
    information_header = _list_widget(dialog).item(3)
    assert visualization_header.isHidden() is False
    assert information_header.isHidden() is True

    search.set_text("information")
    assert visualization_header.isHidden() is True
    assert information_header.isHidden() is False
    assert _row_for_editor(dialog, "editor.professional").isHidden() is False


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
    tomography = _row_for_editor(dialog, "editor.tomography")
    tomography.setSelected(True)

    _search_field(dialog).set_text("professional")

    assert tomography.isSelected() is False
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
    assert _list_widget(dialog).isHidden() is True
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
            category="Visualization",
            enabled=False,
            reason="Required data is missing.",
        ),
    )
    dialog = _dialog(icon_provider, items=items)
    qtbot.addWidget(dialog)

    item = _row_for_editor(dialog, "editor.unavailable")
    assert item.isHidden() is False
    assert not (item.flags() & Qt.ItemFlag.ItemIsSelectable)
    assert item.toolTip() == "Required data is missing."
    assert dialog.primary_button is not None
    assert dialog.primary_button.isEnabled() is False


def test_enter_on_selected_editor_accepts(
    qtbot,
    icon_provider: IconProvider,
) -> None:
    dialog = _dialog(icon_provider)
    qtbot.addWidget(dialog)
    dialog.show()
    item = _row_for_editor(dialog, "editor.tomography")
    item.setSelected(True)
    _list_widget(dialog).setFocus()

    QTest.keyClick(_list_widget(dialog), Qt.Key.Key_Return)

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
    _row_for_editor(dialog, "editor.tomography").setSelected(True)

    def _translated(key: str, source_text: str, **params: object) -> str:
        messages = {
            "workspace.add_editor.title": "Adicionar editor a {area}",
            "workspace.add_editor.context": "Escolha um editor para a Área {area}.",
            "workspace.add_editor.primary": "Adicionar",
            "workspace.add_editor.search": "Pesquisar editores",
            "workspace.add_editor.list": "Editores disponíveis",
            "workspace.add_editor.required": "Selecione um editor.",
            "workspace.add_editor.notice": "A Área foi atualizada.",
            "workspace.add_editor.category.visualization": "Visualização",
            "workspace.add_editor.category.information": "Informações",
        }
        return messages.get(key, source_text).format(**params)

    monkeypatch.setattr(
        "cranioz.ui.dialogs.workspace.add_editor_dialog.tr",
        _translated,
    )

    dialog.retranslate_ui()

    assert dialog.windowTitle() == "Adicionar editor a Central"
    context = dialog.findChild(QLabel, "cranioz.dialog.add_editor.context")
    assert context is not None
    assert context.text() == "Escolha um editor para a Área Central."
    assert _search_field(dialog).placeholder_text() == "Pesquisar editores"
    assert dialog.primary_button is not None
    assert dialog.primary_button.text() == "Adicionar"
    assert dialog.primary_button.isEnabled() is True
    assert _list_widget(dialog).item(0).text() == "Visualização"
    assert _list_widget(dialog).item(3).text() == "Informações"
    notice_label = dialog.findChild(QLabel, "cranioz.dialog.add_editor.notice")
    assert notice_label is not None
    assert notice_label.text() == "A Área foi atualizada."
    assert _row_for_editor(dialog, "editor.tomography").isSelected() is True


def test_duplicate_editor_ids_are_rejected(
    qtbot,
    icon_provider: IconProvider,
) -> None:
    del qtbot
    duplicate = EditorDescriptor(
        editor_id="editor.same",
        title="First",
        category="Visualization",
    )
    with pytest.raises(ValueError, match="unique"):
        _dialog(
            icon_provider,
            items=(
                duplicate,
                EditorDescriptor(
                    editor_id="editor.same",
                    title="Second",
                    category="Visualization",
                ),
            ),
        )
