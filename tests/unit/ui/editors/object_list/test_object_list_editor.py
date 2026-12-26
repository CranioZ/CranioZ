"""Tests for the Scene object list editor."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import numpy as np
import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QLabel,
    QLineEdit,
    QMessageBox,
    QToolButton,
    QTreeWidget,
    QWidget,
    QWidgetAction,
)
from tests.conftest import make_icon_provider, make_theme_service

from cranioz.application.scene.scene_query import InMemorySceneQuery
from cranioz.domain.geometry.coordinate_frame import CoordinateFrame
from cranioz.domain.geometry.mesh import Mesh
from cranioz.domain.scene.domain_object_store import DomainObjectStore
from cranioz.editors.builtin.object_list import (
    ObjectListEditor,
    ObjectListSortMode,
    ObjectListWidget,
)
from cranioz.editors.core.editor.editor_context import EditorContext
from cranioz.ui.theme.tokens import ThemeMode


@dataclass(frozen=True)
class _NamedObject:
    name: str


@dataclass(frozen=True)
class _CreatedObject:
    name: str
    created_at: datetime


@dataclass(frozen=True)
class _PropertyObject:
    name: str
    properties: dict[str, object]


def _make_mesh() -> Mesh:
    return Mesh(
        vertices=np.array(
            [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
            dtype=np.float32,
        ),
        faces=np.array([[0, 1, 2]], dtype=np.uint32),
        coordinate_frame=CoordinateFrame.identity(),
    )


def _context(
    scene_query: InMemorySceneQuery,
    store: DomainObjectStore,
) -> EditorContext:
    return EditorContext(
        editor_id="editor.object_list",
        scene_query=scene_query,
        domain_object_store=store,
    )


@pytest.mark.qt
def test_object_list_editor_lists_scene_objects(qtbot) -> None:
    scene_query = InMemorySceneQuery()
    store = DomainObjectStore()
    editor = ObjectListEditor()
    editor.initialize(_context(scene_query, store))

    content = editor.content_widget()
    qtbot.addWidget(content)
    empty = content.findChild(QLabel, "object_list.empty")
    tree = content.findChild(QTreeWidget, "object_list.tree")

    assert empty is not None
    assert tree is not None
    assert empty.isVisibleTo(content)
    assert tree.topLevelItemCount() == 0

    store.add("object.mandible", _NamedObject("Mandible"))
    scene_query._add("object.mandible", None)
    store.add("object.maxilla", _NamedObject("Maxilla"))
    scene_query._add("object.maxilla", None)

    content.refresh()

    assert not empty.isVisibleTo(content)
    assert tree.topLevelItemCount() == 1
    group = tree.topLevelItem(0)
    assert group.text(0) == "Other objects"
    assert [group.child(index).text(0) for index in range(group.childCount())] == [
        "Mandible",
        "Maxilla",
    ]
    assert group.isExpanded()
    assert content.findChild(QLabel, "object_list.count") is None


@pytest.mark.qt
def test_editor_lifecycle_is_logged_to_the_object_manager_namespace(
    qtbot,
    caplog: pytest.LogCaptureFixture,
) -> None:
    editor = ObjectListEditor()

    with caplog.at_level(
        logging.INFO,
        logger="cranioz.editors.builtin.object_list.editor",
    ):
        editor.initialize(_context(InMemorySceneQuery(), DomainObjectStore()))
        content = editor.content_widget()
        qtbot.addWidget(content)
        editor.activate()
        editor.dispose()

    messages = "\n".join(record.getMessage() for record in caplog.records)
    assert "Object Manager editor initialized" in messages
    assert "Object Manager editor activated" in messages
    assert "Object Manager editor disposed" in messages


@pytest.mark.qt
def test_object_list_shows_only_objects_in_project_and_scene(qtbot) -> None:
    scene_query = InMemorySceneQuery()
    store = DomainObjectStore()
    store.add("object.in-both", _NamedObject("In Both"))
    scene_query._add("object.in-both", None)
    store.add("object.project-only", _NamedObject("Project Only"))
    scene_query._add("object.scene-only", None)

    widget = ObjectListWidget(
        scene_query=scene_query,
        domain_object_store=store,
    )
    qtbot.addWidget(widget)
    tree = widget.findChild(QTreeWidget, "object_list.tree")
    assert tree is not None

    assert tree.topLevelItemCount() == 1
    group = tree.topLevelItem(0)
    assert group.text(0) == "Other objects"
    assert [group.child(index).text(0) for index in range(group.childCount())] == ["In Both"]


@pytest.mark.qt
def test_object_list_filter_matches_name_id_and_shows_empty_state(qtbot) -> None:
    scene_query = InMemorySceneQuery()
    store = DomainObjectStore()
    store.add("object.mandible", _NamedObject("Mandible"))
    scene_query._add("object.mandible", None)
    store.add("object.maxilla", _NamedObject("Maxilla"))
    scene_query._add("object.maxilla", None)

    widget = ObjectListWidget(
        scene_query=scene_query,
        domain_object_store=store,
    )
    qtbot.addWidget(widget)
    filter_field = widget.findChild(QLineEdit, "object_list.filter")
    tree = widget.findChild(QTreeWidget, "object_list.tree")
    empty = widget.findChild(QLabel, "object_list.empty")

    assert filter_field is not None
    assert tree is not None
    assert empty is not None

    filter_field.setText("maxilla")
    assert tree.topLevelItemCount() == 1
    assert tree.topLevelItem(0).childCount() == 1
    assert tree.topLevelItem(0).child(0).text(0) == "Maxilla"

    filter_field.setText("object.mandible")
    assert tree.topLevelItem(0).child(0).text(0) == "Mandible"

    filter_field.setText("tooth")
    assert tree.isVisibleTo(widget) is False
    assert empty.isVisibleTo(widget)
    assert empty.text() == "No objects match the current filter."


@pytest.mark.qt
def test_editor_activation_refreshes_scene_membership(qtbot) -> None:
    scene_query = InMemorySceneQuery()
    store = DomainObjectStore()
    editor = ObjectListEditor()
    editor.initialize(_context(scene_query, store))
    content = editor.content_widget()
    qtbot.addWidget(content)
    tree = content.findChild(QTreeWidget, "object_list.tree")
    assert tree is not None
    assert tree.topLevelItemCount() == 0

    store.add("object.guide", _NamedObject("Guide 01"))
    scene_query._add("object.guide", None)

    editor.activate()

    assert tree.topLevelItemCount() == 1
    assert tree.topLevelItem(0).child(0).text(0) == "Guide 01"


@pytest.mark.qt
def test_editor_propagates_command_dispatcher_to_object_list(qtbot) -> None:
    dispatcher = object()
    editor = ObjectListEditor()
    editor.initialize(
        EditorContext(
            editor_id="editor.object_list",
            scene_query=InMemorySceneQuery(),
            domain_object_store=DomainObjectStore(),
            command_dispatcher=dispatcher,  # type: ignore[arg-type]
        )
    )
    content = editor.content_widget()
    qtbot.addWidget(content)

    assert content.command_dispatcher() is dispatcher


@pytest.mark.qt
def test_double_click_emits_object_id(qtbot) -> None:
    scene_query = InMemorySceneQuery()
    store = DomainObjectStore()
    store.add("object.guide", _NamedObject("Guide 01"))
    scene_query._add("object.guide", None)
    widget = ObjectListWidget(
        scene_query=scene_query,
        domain_object_store=store,
    )
    qtbot.addWidget(widget)
    tree = widget.findChild(QTreeWidget, "object_list.tree")
    assert tree is not None
    item = tree.topLevelItem(0).child(0)

    with qtbot.waitSignal(widget.object_activated) as emitted:
        tree.itemDoubleClicked.emit(item, 0)

    assert emitted.args == ["object.guide"]


@pytest.mark.qt
def test_double_click_on_empty_tree_area_requests_editor_expansion(qtbot) -> None:
    scene_query = InMemorySceneQuery()
    store = DomainObjectStore()
    store.add("object.guide", _NamedObject("Guide 01"))
    scene_query._add("object.guide", None)
    editor = ObjectListEditor()
    editor.initialize(_context(scene_query, store))
    content = editor.content_widget()
    qtbot.addWidget(content)
    content.resize(480, 360)
    content.show()
    qtbot.waitExposed(content)
    tree = content.tree_widget()
    blank_position = tree.viewport().rect().bottomRight() - QPoint(8, 8)
    assert tree.itemAt(blank_position) is None

    with qtbot.waitSignal(editor.toggle_expansion_requested) as emitted:
        QTest.mouseDClick(
            tree.viewport(),
            Qt.MouseButton.LeftButton,
            pos=blank_position,
        )

    assert emitted.args == [editor.editor_id]


@pytest.mark.qt
def test_double_click_on_tree_entries_does_not_request_editor_expansion(qtbot) -> None:
    scene_query = InMemorySceneQuery()
    store = DomainObjectStore()
    store.add("object.guide", _NamedObject("Guide 01"))
    scene_query._add("object.guide", None)
    editor = ObjectListEditor()
    editor.initialize(_context(scene_query, store))
    content = editor.content_widget()
    qtbot.addWidget(content)
    content.resize(480, 360)
    content.show()
    qtbot.waitExposed(content)
    tree = content.tree_widget()
    group = tree.topLevelItem(0)
    assert group is not None
    item = group.child(0)
    assert item is not None

    for tree_item in (group, item):
        position = tree.visualItemRect(tree_item).center()
        assert tree.itemAt(position) is not None
        with qtbot.assertNotEmitted(editor.toggle_expansion_requested):
            QTest.mouseDClick(
                tree.viewport(),
                Qt.MouseButton.LeftButton,
                pos=position,
            )


@pytest.mark.qt
def test_tree_groups_meshes_and_other_objects(qtbot) -> None:
    scene_query = InMemorySceneQuery()
    store = DomainObjectStore()
    store.add("object.mesh", _make_mesh())
    scene_query._add("object.mesh", None)
    store.add("object.guide", _NamedObject("Guide 01"))
    scene_query._add("object.guide", None)
    widget = ObjectListWidget(
        scene_query=scene_query,
        domain_object_store=store,
    )
    qtbot.addWidget(widget)
    tree = widget.findChild(QTreeWidget, "object_list.tree")
    assert tree is not None
    assert [tree.topLevelItem(index).text(0) for index in range(tree.topLevelItemCount())] == [
        "Meshes",
        "Other objects",
    ]


@pytest.mark.qt
def test_object_list_visualizes_display_properties(qtbot) -> None:
    scene_query = InMemorySceneQuery()
    store = DomainObjectStore()
    store.add(
        "object.mandible",
        _PropertyObject(
            "Mandible",
            {
                "visible": False,
                "color": "#AABBCC",
                "manipulation_locked": True,
                "opacity": 65,
                "tags": ["bone", "mandible"],
            },
        ),
    )
    scene_query._add("object.mandible", None)
    theme_service = make_theme_service(ThemeMode.DARK)
    widget = ObjectListWidget(
        scene_query=scene_query,
        domain_object_store=store,
        icon_provider=make_icon_provider(theme_service),
        theme_service=theme_service,
    )
    qtbot.addWidget(widget)

    tree = widget.tree_widget()
    group = tree.topLevelItem(0)
    assert group is not None
    item = group.child(0)
    assert tree.columnCount() == 6
    assert tree.isHeaderHidden()
    assert [tree.headerItem().text(column) for column in range(6)] == [
        "",
        "Visibility",
        "Color",
        "Manipulation lock",
        "Opacity",
        "Tags",
    ]
    assert item.text(0) == "Mandible"
    assert item.text(2) == "#FFAABBCC"
    assert item.text(4) == "65%"
    assert item.text(5) == "bone, mandible"
    assert item.toolTip(1) == "Hidden"
    assert item.toolTip(3) == "Locked"
    assert not item.icon(1).isNull()
    assert not item.icon(3).isNull()
    assert "bone, mandible" in item.toolTip(0)


@pytest.mark.qt
def test_object_list_shows_opacity_and_tags_only_when_expanded(qtbot) -> None:
    scene_query = InMemorySceneQuery()
    store = DomainObjectStore()
    store.add("object.mandible", _PropertyObject("Mandible", {"opacity": 65}))
    scene_query._add("object.mandible", None)
    widget = ObjectListWidget(
        scene_query=scene_query,
        domain_object_store=store,
    )
    qtbot.addWidget(widget)
    tree = widget.tree_widget()

    widget.resize(360, 320)
    widget.show()
    qtbot.waitExposed(widget)

    assert not tree.isColumnHidden(0)
    assert not tree.isColumnHidden(1)
    assert not tree.isColumnHidden(2)
    assert not tree.isColumnHidden(3)
    assert tree.isColumnHidden(4)
    assert tree.isColumnHidden(5)
    assert tree.columnWidth(0) > 200

    widget.resize(720, 320)
    qtbot.waitUntil(lambda: not tree.isColumnHidden(4) and not tree.isColumnHidden(5))


@pytest.mark.qt
def test_object_list_uses_default_properties_for_plain_objects(qtbot) -> None:
    scene_query = InMemorySceneQuery()
    store = DomainObjectStore()
    store.add("object.guide", _NamedObject("Guide 01"))
    scene_query._add("object.guide", None)
    widget = ObjectListWidget(
        scene_query=scene_query,
        domain_object_store=store,
    )
    qtbot.addWidget(widget)

    item = widget.tree_widget().topLevelItem(0).child(0)
    assert item.toolTip(1) == "Visible"
    assert item.toolTip(3) == "Unlocked"
    assert item.text(4) == "100%"
    assert item.text(5) == "—"
    assert item.text(2).startswith("#")


@pytest.mark.qt
def test_header_has_import_and_only_one_more_action(qtbot) -> None:
    scene_query = InMemorySceneQuery()
    store = DomainObjectStore()
    theme_service = make_theme_service(ThemeMode.DARK)
    widget = ObjectListWidget(
        scene_query=scene_query,
        domain_object_store=store,
        icon_provider=make_icon_provider(theme_service),
        theme_service=theme_service,
    )
    qtbot.addWidget(widget)

    assert widget.findChild(QLabel, "object_list.count") is None
    assert widget.import_button().objectName() == "object_list.import_objets"
    assert widget.more_button().objectName() == "object_list.more"
    for object_name in (
        "object_list.focus",
        "object_list.expand_all",
        "object_list.collapse_all",
    ):
        button = widget.findChild(QToolButton, object_name)
        assert button is not None
        assert not button.icon().isNull()
    assert not widget.import_button().icon().isNull()
    assert not widget.more_button().icon().isNull()
    assert widget.more_button().menu() is None
    menu = widget.more_menu()
    assert menu is not None
    assert menu.objectName() == "menu.object_list.more"
    assert [action.text() for action in menu.actions()] == ["Sort"]

    sort_action = menu.actions()[0]
    assert sort_action.menu() is not None
    assert sort_action.menu().objectName() == "menu.object_list.sort"
    assert [action.text() for action in sort_action.menu().actions()] == [
        "Alphabetical",
        "Newest first",
        "Oldest first",
    ]
    assert all(isinstance(action, QWidgetAction) for action in sort_action.menu().actions())

    with qtbot.waitSignal(widget.import_requested):
        widget.import_button().click()


@pytest.mark.qt
def test_more_button_opens_menu_without_a_menu_indicator(qtbot) -> None:
    theme_service = make_theme_service(ThemeMode.DARK)
    widget = ObjectListWidget(
        scene_query=InMemorySceneQuery(),
        domain_object_store=DomainObjectStore(),
        icon_provider=make_icon_provider(theme_service),
        theme_service=theme_service,
    )
    qtbot.addWidget(widget)
    widget.show()
    qtbot.waitExposed(widget)
    menu = widget.more_menu()
    assert menu is not None

    widget.more_button().click()
    qtbot.waitUntil(menu.isVisible)

    assert widget.more_button().menu() is None
    menu.close()


@pytest.mark.qt
def test_more_menu_selects_exclusive_sort_modes(qtbot) -> None:
    theme_service = make_theme_service(ThemeMode.DARK)
    widget = ObjectListWidget(
        scene_query=InMemorySceneQuery(),
        domain_object_store=DomainObjectStore(),
        icon_provider=make_icon_provider(theme_service),
        theme_service=theme_service,
    )
    qtbot.addWidget(widget)
    menu = widget.more_menu()
    assert menu is not None
    sort_menu = menu.actions()[0].menu()
    assert sort_menu is not None
    newest = sort_menu.findChild(QWidgetAction, "menu.item.object_list.sort.newest_first")
    oldest = sort_menu.findChild(QWidgetAction, "menu.item.object_list.sort.oldest_first")
    alphabetical = sort_menu.findChild(
        QWidgetAction,
        "menu.item.object_list.sort.alphabetical",
    )
    assert newest is not None
    assert oldest is not None
    assert alphabetical is not None

    alphabetical.trigger()
    newest.trigger()
    assert widget.sort_mode() is ObjectListSortMode.NEWEST_FIRST

    oldest.trigger()
    assert widget.sort_mode() is ObjectListSortMode.OLDEST_FIRST

    sort_menu.aboutToShow.emit()
    assert newest.defaultWidget().isEnabled()
    assert oldest.defaultWidget().isEnabled()


@pytest.mark.qt
def test_sort_modes_order_objects_by_name_and_creation_time(qtbot) -> None:
    scene_query = InMemorySceneQuery()
    store = DomainObjectStore()
    created = datetime(2026, 1, 1, tzinfo=UTC)
    objects = (
        ("object.zulu", _CreatedObject("Zulu", created)),
        ("object.alpha", _CreatedObject("Alpha", created + timedelta(days=2))),
        ("object.mike", _CreatedObject("Mike", created + timedelta(days=1))),
    )
    for object_id, payload in objects:
        store.add(object_id, payload)
        scene_query._add(object_id, None)

    widget = ObjectListWidget(
        scene_query=scene_query,
        domain_object_store=store,
    )
    qtbot.addWidget(widget)
    tree = widget.tree_widget()

    def labels() -> list[str]:
        group = tree.topLevelItem(0)
        assert group is not None
        return [group.child(index).text(0) for index in range(group.childCount())]

    assert labels() == ["Alpha", "Mike", "Zulu"]

    widget.set_sort_mode(ObjectListSortMode.NEWEST_FIRST)
    assert labels() == ["Alpha", "Mike", "Zulu"]

    widget.set_sort_mode(ObjectListSortMode.OLDEST_FIRST)
    assert labels() == ["Zulu", "Mike", "Alpha"]


@pytest.mark.qt
def test_creation_sort_uses_scene_order_when_timestamps_are_unavailable(qtbot) -> None:
    scene_query = InMemorySceneQuery()
    store = DomainObjectStore()
    for object_id, name in (
        ("object.first", "First"),
        ("object.second", "Second"),
        ("object.third", "Third"),
    ):
        store.add(object_id, _NamedObject(name))
        scene_query._add(object_id, None)

    widget = ObjectListWidget(
        scene_query=scene_query,
        domain_object_store=store,
    )
    qtbot.addWidget(widget)
    tree = widget.tree_widget()

    def labels() -> list[str]:
        group = tree.topLevelItem(0)
        assert group is not None
        return [group.child(index).text(0) for index in range(group.childCount())]

    widget.set_sort_mode(ObjectListSortMode.OLDEST_FIRST)
    assert labels() == ["First", "Second", "Third"]

    widget.set_sort_mode(ObjectListSortMode.NEWEST_FIRST)
    assert labels() == ["Third", "Second", "First"]


@pytest.mark.qt
def test_header_centers_tree_actions_between_import_and_more(qtbot) -> None:
    widget = ObjectListWidget(
        scene_query=InMemorySceneQuery(),
        domain_object_store=DomainObjectStore(),
    )
    qtbot.addWidget(widget)
    widget.resize(480, 320)
    widget.show()
    qtbot.waitExposed(widget)

    focus_button = widget.findChild(QToolButton, "object_list.focus")
    collapse_button = widget.findChild(QToolButton, "object_list.collapse_all")
    assert focus_button is not None
    assert collapse_button is not None

    import_center = widget.import_button().geometry().center()
    center_actions_center = (
        focus_button.geometry().left() + collapse_button.geometry().right()
    ) / 2
    more_center = widget.more_button().geometry().center()

    assert import_center.x() < center_actions_center < more_center.x()

    # Dentro do frame de botões, as ações centralizadas devem ficar entre import e more.
    buttons_frame = widget.findChild(QWidget, "object_list.buttons_frame")
    assert buttons_frame is not None
    frame_center_x = buttons_frame.geometry().center().x()
    assert abs(center_actions_center - frame_center_x) <= 2


@pytest.mark.qt
def test_tree_actions_expand_collapse_and_focus(qtbot) -> None:
    scene_query = InMemorySceneQuery()
    store = DomainObjectStore()
    store.add("object.mesh", _make_mesh())
    scene_query._add("object.mesh", None)
    store.add("object.guide", _NamedObject("Guide 01"))
    scene_query._add("object.guide", None)
    widget = ObjectListWidget(
        scene_query=scene_query,
        domain_object_store=store,
    )
    qtbot.addWidget(widget)
    tree = widget.findChild(QTreeWidget, "object_list.tree")
    assert tree is not None

    widget.collapse_all()
    assert all(
        not tree.topLevelItem(index).isExpanded() for index in range(tree.topLevelItemCount())
    )

    widget.expand_all()
    assert all(tree.topLevelItem(index).isExpanded() for index in range(tree.topLevelItemCount()))

    widget.focus_selected()
    assert widget.selected_object_id() == "object.mesh"


@pytest.mark.qt
def test_object_context_menu_contains_required_actions_and_shortcuts(qtbot) -> None:
    scene_query = InMemorySceneQuery()
    store = DomainObjectStore()
    store.add("object.guide", _NamedObject("Guide 01"))
    scene_query._add("object.guide", None)
    theme_service = make_theme_service(ThemeMode.DARK)
    widget = ObjectListWidget(
        scene_query=scene_query,
        domain_object_store=store,
        icon_provider=make_icon_provider(theme_service),
        theme_service=theme_service,
    )
    qtbot.addWidget(widget)

    tree = widget.tree_widget()
    assert tree.contextMenuPolicy() == Qt.ContextMenuPolicy.CustomContextMenu
    menu = widget.context_menu()
    assert menu is not None
    assert menu.objectName() == "menu.object_list.context"

    expected_action_ids = (
        "object_list.object.import",
        "object_list.object.copy",
        "object_list.object.paste",
        "object_list.object.duplicate",
        "object_list.object.rename",
        "object_list.object.delete",
        "object_list.object.create_group",
        "object_list.object.export",
        "object_list.object.show_in_explorer",
        "object_list.object.toggle_visibility",
        "object_list.object.toggle_lock",
        "object_list.object.boolean",
        None,
        "object_list.object.material",
        "object_list.object.properties",
    )
    menu.aboutToShow.emit()
    actions = [action for action in menu.actions() if isinstance(action, QWidgetAction)]
    assert tuple(action.data() for action in actions) == expected_action_ids
    assert sum(not isinstance(action, QWidgetAction) for action in menu.actions()) == 7
    enabled_without_selection = [
        action.data() for action in actions if action.isEnabled() and action.data() is not None
    ]
    assert enabled_without_selection == ["object_list.object.import", "object_list.object.paste"]

    item = tree.topLevelItem(0).child(0)
    tree.setCurrentItem(item)
    menu.aboutToShow.emit()

    assert all(action.isEnabled() for action in actions)
    shortcuts = {
        action.data(): action.defaultWidget().findChild(QLabel, f"{action.objectName()}.shortcut")
        for action in actions
    }
    assert shortcuts["object_list.object.copy"].text() == "Ctrl+C"
    assert shortcuts["object_list.object.paste"].text() == "Ctrl+V"
    assert shortcuts["object_list.object.duplicate"].text() == "Ctrl+D"
    assert shortcuts["object_list.object.rename"].text() == "Shift+F2"
    assert shortcuts["object_list.object.delete"].text() == "Del"
    assert shortcuts["object_list.object.create_group"].text() == "Ctrl+G"
    assert shortcuts["object_list.object.export"].text() == "Ctrl+E"
    assert shortcuts["object_list.object.show_in_explorer"].text() == "F11"
    for action in actions:
        icon = action.defaultWidget().findChild(QLabel, f"{action.objectName()}.icon")
        assert icon is not None
        assert not icon.pixmap().isNull()


@pytest.mark.qt
def test_object_context_menu_uses_visibility_and_lock_labels(qtbot) -> None:
    scene_query = InMemorySceneQuery()
    store = DomainObjectStore()
    store.add(
        "object.mandible",
        _PropertyObject(
            "Mandible",
            {
                "visible": False,
                "manipulation_locked": True,
            },
        ),
    )
    scene_query._add("object.mandible", None)
    theme_service = make_theme_service(ThemeMode.DARK)
    widget = ObjectListWidget(
        scene_query=scene_query,
        domain_object_store=store,
        icon_provider=make_icon_provider(theme_service),
        theme_service=theme_service,
    )
    qtbot.addWidget(widget)

    tree = widget.tree_widget()
    tree.setCurrentItem(tree.topLevelItem(0).child(0))
    menu = widget.context_menu()
    assert menu is not None
    menu.aboutToShow.emit()

    visibility = menu.findChild(
        QWidgetAction,
        "menu.item.object_list.object.toggle_visibility",
    )
    lock = menu.findChild(
        QWidgetAction,
        "menu.item.object_list.object.toggle_lock",
    )
    assert visibility is not None
    assert lock is not None
    visibility_label = visibility.defaultWidget().findChild(
        QLabel,
        "menu.item.object_list.object.toggle_visibility.label",
    )
    lock_label = lock.defaultWidget().findChild(
        QLabel,
        "menu.item.object_list.object.toggle_lock.label",
    )
    assert visibility_label is not None
    assert lock_label is not None
    assert visibility_label.text() == "Show"
    assert lock_label.text() == "Unlock"


@pytest.mark.qt
def test_context_menu_request_selects_row_and_opens_menu(qtbot, monkeypatch) -> None:
    scene_query = InMemorySceneQuery()
    store = DomainObjectStore()
    store.add("object.guide", _NamedObject("Guide 01"))
    scene_query._add("object.guide", None)
    theme_service = make_theme_service(ThemeMode.DARK)
    widget = ObjectListWidget(
        scene_query=scene_query,
        domain_object_store=store,
        icon_provider=make_icon_provider(theme_service),
        theme_service=theme_service,
    )
    qtbot.addWidget(widget)
    widget.resize(480, 320)
    widget.show()
    qtbot.waitExposed(widget)

    tree = widget.tree_widget()
    item = tree.topLevelItem(0).child(0)
    point = tree.visualItemRect(item).center()
    menu = widget.context_menu()
    assert menu is not None
    opened: list[object] = []
    monkeypatch.setattr(menu, "popup", opened.append)

    tree.customContextMenuRequested.emit(point)

    assert widget.selected_object_id() == "object.guide"
    assert len(opened) == 1


@pytest.mark.qt
def test_context_menu_request_without_selection_opens_menu_on_blank_area(
    qtbot,
    monkeypatch,
) -> None:
    scene_query = InMemorySceneQuery()
    store = DomainObjectStore()
    store.add("object.guide", _NamedObject("Guide 01"))
    scene_query._add("object.guide", None)
    theme_service = make_theme_service(ThemeMode.DARK)
    widget = ObjectListWidget(
        scene_query=scene_query,
        domain_object_store=store,
        icon_provider=make_icon_provider(theme_service),
        theme_service=theme_service,
    )
    qtbot.addWidget(widget)
    widget.resize(480, 320)
    widget.show()
    qtbot.waitExposed(widget)

    tree = widget.tree_widget()
    blank_position = tree.viewport().rect().bottomRight() - QPoint(8, 8)
    assert tree.itemAt(blank_position) is None
    menu = widget.context_menu()
    assert menu is not None
    opened: list[object] = []
    monkeypatch.setattr(menu, "popup", opened.append)

    tree.customContextMenuRequested.emit(blank_position)

    assert widget.selected_object_id() is None
    assert len(opened) == 1


@pytest.mark.qt
def test_context_menu_request_without_selection_opens_menu_on_section_header(
    qtbot,
    monkeypatch,
) -> None:
    scene_query = InMemorySceneQuery()
    store = DomainObjectStore()
    store.add("object.guide", _NamedObject("Guide 01"))
    scene_query._add("object.guide", None)
    theme_service = make_theme_service(ThemeMode.DARK)
    widget = ObjectListWidget(
        scene_query=scene_query,
        domain_object_store=store,
        icon_provider=make_icon_provider(theme_service),
        theme_service=theme_service,
    )
    qtbot.addWidget(widget)
    widget.resize(480, 320)
    widget.show()
    qtbot.waitExposed(widget)

    tree = widget.tree_widget()
    header = tree.topLevelItem(0)
    assert header is not None
    header_rect = tree.visualItemRect(header)
    point = QPoint(header_rect.left() + 4, header_rect.top() + 4)
    assert tree.itemAt(point) is header
    menu = widget.context_menu()
    assert menu is not None
    opened: list[object] = []
    monkeypatch.setattr(menu, "popup", opened.append)

    tree.customContextMenuRequested.emit(point)

    # Clicar no cabeçalho de categoria seleciona todos os filhos (Opção 2)
    assert widget.selected_object_id() == "object.guide"
    assert len(opened) == 1


@pytest.mark.qt
def test_context_menu_request_on_empty_state_opens_menu(
    qtbot,
    monkeypatch,
) -> None:
    widget = ObjectListWidget(
        scene_query=InMemorySceneQuery(),
        domain_object_store=DomainObjectStore(),
    )
    qtbot.addWidget(widget)
    widget.resize(480, 320)
    widget.show()
    qtbot.waitExposed(widget)
    empty = widget.findChild(QLabel, "object_list.empty")
    assert empty is not None
    assert empty.isVisibleTo(widget)
    menu = widget.context_menu()
    assert menu is not None
    opened: list[object] = []
    monkeypatch.setattr(menu, "popup", opened.append)

    empty.customContextMenuRequested.emit(QPoint(4, 4))

    assert widget.selected_object_id() is None
    assert len(opened) == 1


@pytest.mark.qt
def test_unimplemented_context_action_shows_information_without_mutating_scene(
    qtbot,
    monkeypatch,
) -> None:
    scene_query = InMemorySceneQuery()
    store = DomainObjectStore()
    store.add("object.guide", _NamedObject("Guide 01"))
    scene_query._add("object.guide", None)
    theme_service = make_theme_service(ThemeMode.DARK)
    widget = ObjectListWidget(
        scene_query=scene_query,
        domain_object_store=store,
        icon_provider=make_icon_provider(theme_service),
        theme_service=theme_service,
    )
    qtbot.addWidget(widget)

    tree = widget.tree_widget()
    tree.setCurrentItem(tree.topLevelItem(0).child(0))
    menu = widget.context_menu()
    assert menu is not None
    menu.aboutToShow.emit()
    action = menu.findChild(QWidgetAction, "menu.item.object_list.object.boolean")
    assert action is not None
    notices: list[tuple[object, str, str]] = []
    monkeypatch.setattr(
        QMessageBox,
        "information",
        lambda parent, title, text: notices.append((parent, title, text)),
    )

    action.trigger()

    assert notices == [
        (
            widget,
            "Boolean operations",
            "This action is not available yet.",
        )
    ]
    assert scene_query.contains("object.guide")
    assert store.contains("object.guide")
