"""Tests for FileNavigator."""

from __future__ import annotations

from pathlib import Path

import pytest
from PySide6.QtCore import QItemSelectionModel, QSize, Qt
from PySide6.QtWidgets import QApplication, QListWidget, QTableView
from pytestqt.qtbot import QtBot

from cranioz.ui.widgets.files import FileNavigator, FileSelectionMode
from cranioz.ui.widgets.sections import CollapsibleSection, DragList

_FILE_VIEW_NAME = "cranioz.file_navigator.files"


@pytest.fixture
def navigator(qtbot: QtBot, tmp_path: Path) -> FileNavigator:
    widget = FileNavigator()
    qtbot.addWidget(widget)
    widget.set_start_directory(tmp_path)
    return widget


def _file_view(navigator: FileNavigator) -> QTableView:
    view = navigator.findChild(QTableView, _FILE_VIEW_NAME)
    assert view is not None
    return view


def _visible_names(navigator: FileNavigator) -> set[str]:
    """Return the names listed under the view's current root directory.

    The view uses ``setRootIndex`` to show the current directory, so rows
    must be read relative to ``rootIndex()``. Reading from the invisible
    root of the model would list drives instead of the directory contents.
    """
    view = _file_view(navigator)
    model = view.model()
    assert model is not None
    parent = view.rootIndex()
    if model.canFetchMore(parent):
        model.fetchMore(parent)
    return {str(model.index(row, 0, parent).data()) for row in range(model.rowCount(parent))}


def _row_for_name(navigator: FileNavigator, name: str) -> int:
    view = _file_view(navigator)
    model = view.model()
    assert model is not None
    parent = view.rootIndex()
    for row in range(model.rowCount(parent)):
        if model.index(row, 0, parent).data() == name:
            return row
    raise AssertionError(f"file not visible: {name}")


def test_default_state(navigator: FileNavigator, tmp_path: Path) -> None:
    assert navigator.selection_mode is FileSelectionMode.FILE
    assert navigator.current_directory() == tmp_path.resolve()
    assert navigator.selected_paths() == ()
    assert navigator.accepted_formats() == ()


def test_directory_mode_selects_current_directory(
    navigator: FileNavigator,
    qtbot: QtBot,
    tmp_path: Path,
) -> None:
    target = tmp_path / "series"
    target.mkdir()
    navigator.set_selection_mode(FileSelectionMode.DIRECTORY)

    with qtbot.waitSignal(navigator.selection_changed, timeout=500) as blocker:
        navigator.navigate_to(target)

    assert blocker.args == [(target.resolve(),)]
    assert navigator.selected_paths() == (target.resolve(),)


def test_changing_selection_mode_clears_selection(
    navigator: FileNavigator,
    tmp_path: Path,
) -> None:
    target = tmp_path / "series"
    target.mkdir()
    navigator.set_selection_mode(FileSelectionMode.DIRECTORY)
    navigator.navigate_to(target)

    navigator.set_selection_mode(FileSelectionMode.FILE)

    assert navigator.selected_paths() == ()


def test_navigation_history(
    navigator: FileNavigator,
    tmp_path: Path,
) -> None:
    first = tmp_path / "first"
    second = tmp_path / "second"
    first.mkdir()
    second.mkdir()

    navigator.navigate_to(first)
    navigator.navigate_to(second)
    navigator.go_back()
    assert navigator.current_directory() == first.resolve()

    navigator.go_forward()
    assert navigator.current_directory() == second.resolve()

    navigator.go_up()
    assert navigator.current_directory() == tmp_path.resolve()


def test_navigation_ignores_non_directory(
    navigator: FileNavigator,
    tmp_path: Path,
) -> None:
    current = navigator.current_directory()
    file_path = tmp_path / "not-a-directory.stl"
    file_path.write_text("solid test", encoding="utf-8")

    navigator.navigate_to(file_path)

    assert navigator.current_directory() == current
    assert navigator.selected_paths() == ()


def test_bookmarks_are_normalized_and_deduplicated(
    navigator: FileNavigator,
    tmp_path: Path,
) -> None:
    first = tmp_path / "first"
    second = tmp_path / "second"
    first.mkdir()
    second.mkdir()

    navigator.set_bookmarks((first, first, second, tmp_path / "missing"))

    assert navigator.bookmarks() == (first.resolve(), second.resolve())


def test_current_directory_can_be_bookmarked(
    navigator: FileNavigator,
    tmp_path: Path,
) -> None:
    target = tmp_path / "series"
    target.mkdir()
    navigator.navigate_to(target)

    assert navigator.add_current_directory_bookmark() is True
    assert navigator.add_current_directory_bookmark() is False
    assert navigator.bookmarks() == (target.resolve(),)
    sidebar = navigator.findChild(DragList, "cranioz.file_navigator.sidebar")
    assert sidebar is not None
    assert sidebar.section("favorites").expanded is True


def test_navigation_updates_recent_directories(
    navigator: FileNavigator,
    tmp_path: Path,
) -> None:
    first = tmp_path / "first"
    second = tmp_path / "second"
    first.mkdir()
    second.mkdir()

    navigator.navigate_to(first)
    navigator.navigate_to(second)

    assert navigator.recent_directories() == (second.resolve(), first.resolve())
    sidebar = navigator.findChild(DragList, "cranioz.file_navigator.sidebar")
    assert sidebar is not None
    assert sidebar.section("recent").expanded is False


def test_sidebar_uses_collapsible_sections(
    navigator: FileNavigator,
    tmp_path: Path,
) -> None:
    target = tmp_path / "favorites"
    target.mkdir()
    navigator.set_bookmarks((target,))

    sidebar = navigator.findChild(DragList, "cranioz.file_navigator.sidebar")
    assert sidebar is not None
    assert sidebar.keys() == ["favorites", "recent", "locations", "volumes"]

    favorites = sidebar.section("favorites")
    assert isinstance(favorites, CollapsibleSection)
    assert isinstance(favorites.body_widget, QListWidget)
    item = favorites.body_widget.item(0)
    assert item is not None
    assert item.data(Qt.ItemDataRole.UserRole) == str(target.resolve())


def test_sidebar_section_order_is_kept_in_memory(
    navigator: FileNavigator,
) -> None:
    sidebar = navigator.findChild(DragList, "cranioz.file_navigator.sidebar")
    assert sidebar is not None

    sidebar.set_order(["volumes", "locations", "recent", "favorites"])

    assert sidebar.keys() == ["volumes", "locations", "recent", "favorites"]


def test_sidebar_uses_compact_sections_and_collapses_empty_groups(
    navigator: FileNavigator,
) -> None:
    sidebar = navigator.findChild(DragList, "cranioz.file_navigator.sidebar")
    assert sidebar is not None
    layout = sidebar.layout()
    assert layout is not None
    assert layout.spacing() == 2

    keys = sidebar.keys()
    assert keys == ["favorites", "recent", "locations", "volumes"]

    for key in keys:
        section = sidebar.section(key)
        assert section.property("density") == "compact"
        assert isinstance(section.body_widget, QListWidget)
        assert section.body_widget.property("role") == "file-navigator-sidebar-list"
        assert section.body_widget.iconSize() == QSize(18, 18)

    assert sidebar.section("favorites").expanded is False
    assert sidebar.section("recent").expanded is False


def test_navigation_controls_and_tables_use_compact_dimensions(
    navigator: FileNavigator,
    qtbot: QtBot,
) -> None:
    compact_icon = QSize(14, 14)
    button_size = QSize(18, 18)
    buttons = (
        navigator._back_button,
        navigator._forward_button,
        navigator._up_button,
        navigator._refresh_button,
        navigator._bookmark_button,
        navigator._settings_button,
    )

    navigator.show()
    qtbot.waitExposed(navigator)

    assert navigator._splitter.handleWidth() == 2
    assert navigator._selection_summary.minimumHeight() == 30
    assert navigator._selection_summary.maximumHeight() == 34
    assert navigator._selection_summary.iconSize() == QSize(18, 18)
    assert _file_view(navigator).verticalHeader().defaultSectionSize() == 26
    assert _file_view(navigator).iconSize() == QSize(18, 18)

    icon_mismatches = {
        (button.objectName() or f"btn_{idx}"): button.iconSize()
        for idx, button in enumerate(buttons)
        if button.iconSize() != compact_icon
    }
    assert not icon_mismatches, f"Unexpected button icon sizes: {icon_mismatches}"

    size_mismatches = {
        (button.objectName() or f"btn_{idx}"): {
            "size": (button.size().width(), button.size().height()),
            "min": (button.minimumSize().width(), button.minimumSize().height()),
            "max": (button.maximumSize().width(), button.maximumSize().height()),
            "qss": button.styleSheet(),
        }
        for idx, button in enumerate(buttons)
        if button.size() != button_size
    }
    q_app = QApplication.instance()
    app_qss_len = len(q_app.styleSheet()) if isinstance(q_app, QApplication) else 0
    # When a global application stylesheet is active (e.g. a theme applied by
    # another test), it overrides the fixed button sizes set by the navigator.
    # Only assert compact button dimensions when no global stylesheet is set.
    if app_qss_len == 0:
        assert not size_mismatches, (
            f"Unexpected button sizes (app_qss_len={app_qss_len}): {size_mismatches}"
        )


def test_extension_filter_keeps_directories_visible(
    navigator: FileNavigator,
    qtbot: QtBot,
    tmp_path: Path,
) -> None:
    folder = tmp_path / "series"
    folder.mkdir()
    accepted = tmp_path / "accepted.stl"
    accepted.write_text("solid test", encoding="utf-8")
    ignored = tmp_path / "ignored.txt"
    ignored.write_text("not a mesh", encoding="utf-8")

    navigator.set_accepted_formats((".stl", "stl"))
    qtbot.waitUntil(
        lambda: {"accepted.stl", "series"} <= _visible_names(navigator),
        timeout=5000,
    )

    assert navigator.accepted_formats() == ("stl",)
    assert "ignored.txt" not in _visible_names(navigator)


def test_search_filters_files_and_keeps_directories(
    navigator: FileNavigator,
    qtbot: QtBot,
    tmp_path: Path,
) -> None:
    folder = tmp_path / "series"
    folder.mkdir()
    matching = tmp_path / "allowed.stl"
    matching.write_text("solid test", encoding="utf-8")
    other = tmp_path / "other.stl"
    other.write_text("solid test", encoding="utf-8")
    navigator.set_accepted_formats((".stl",))
    qtbot.waitUntil(
        lambda: {"allowed.stl", "other.stl", "series"} <= _visible_names(navigator),
        timeout=5000,
    )

    navigator.set_search_text("allowed")
    qtbot.waitUntil(
        lambda: _visible_names(navigator) == {"allowed.stl", "series"},
        timeout=5000,
    )

    assert "series" in _visible_names(navigator)


def test_single_file_selection(
    navigator: FileNavigator,
    qtbot: QtBot,
    tmp_path: Path,
) -> None:
    source = tmp_path / "accepted.stl"
    source.write_text("solid test", encoding="utf-8")
    navigator.set_accepted_formats((".stl",))
    qtbot.waitUntil(lambda: "accepted.stl" in _visible_names(navigator), timeout=5000)

    view = _file_view(navigator)
    with qtbot.waitSignal(navigator.selection_changed, timeout=500) as blocker:
        view.selectRow(_row_for_name(navigator, "accepted.stl"))

    assert blocker.args == [(source.resolve(),)]
    assert navigator.selected_paths() == (source.resolve(),)
    summary_item = navigator._selection_summary.item(0)
    assert summary_item is not None
    assert "\n" not in summary_item.text()
    assert summary_item.sizeHint().height() == 26


def test_multiple_file_selection(
    navigator: FileNavigator,
    qtbot: QtBot,
    tmp_path: Path,
) -> None:
    first = tmp_path / "first.stl"
    second = tmp_path / "second.stl"
    first.write_text("solid test", encoding="utf-8")
    second.write_text("solid test", encoding="utf-8")
    navigator.set_selection_mode(FileSelectionMode.FILES)
    navigator.set_accepted_formats((".stl",))
    qtbot.waitUntil(
        lambda: {"first.stl", "second.stl"} <= _visible_names(navigator),
        timeout=5000,
    )

    view = _file_view(navigator)
    model = view.model()
    selection_model = view.selectionModel()
    assert model is not None
    assert selection_model is not None
    parent = view.rootIndex()
    flags = QItemSelectionModel.SelectionFlag.Select | QItemSelectionModel.SelectionFlag.Rows
    for name in ("first.stl", "second.stl"):
        row = _row_for_name(navigator, name)
        selection_model.select(model.index(row, 0, parent), flags)

    assert navigator.selected_paths() == (first.resolve(), second.resolve())


def test_retranslate_preserves_directory_selection(
    navigator: FileNavigator,
    tmp_path: Path,
) -> None:
    target = tmp_path / "series"
    target.mkdir()
    navigator.set_selection_mode(FileSelectionMode.DIRECTORY)
    navigator.navigate_to(target)

    navigator.retranslate_ui()

    assert navigator.current_directory() == target.resolve()
    assert navigator.selected_paths() == (target.resolve(),)
