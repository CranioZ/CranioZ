"""File-system navigation and selection widget.

``FileNavigator`` is presentation-only. It navigates directories, filters
entries and reports the user's path selection; it does not interpret file
contents or know about import domains.
"""

from __future__ import annotations

from collections.abc import Iterable
from enum import StrEnum
from pathlib import Path
from typing import ClassVar, override

from PySide6.QtCore import (
    QDir,
    QFileInfo,
    QLocale,
    QModelIndex,
    QPersistentModelIndex,
    QSize,
    QSortFilterProxyModel,
    QStandardPaths,
    QStorageInfo,
    Qt,
    Signal,
)
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QFileIconProvider,
    QFileSystemModel,
    QHBoxLayout,
    QHeaderView,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QSplitter,
    QStyle,
    QTableView,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from cranioz.infrastructure.i18n.translation_service import (
    IdentityTranslationService,
    TranslationService,
)
from cranioz.ui.icons.provider import IconProvider
from cranioz.ui.widgets.sections import CollapsibleSection, DragList

_PATH_ROLE = Qt.ItemDataRole.UserRole
_MAX_RECENT_DIRECTORIES = 8
_FILE_ICON_SIZE = QSize(18, 18)
_FILE_ROW_HEIGHT = 26
_NAVIGATION_BUTTON_SIZE = QSize(18, 18)
_NAVIGATION_ICON_SIZE = QSize(14, 14)
_SELECTION_SUMMARY_MAX_HEIGHT = 34
_SELECTION_SUMMARY_MIN_HEIGHT = 30
_SIDEBAR_ICON_SIZE = QSize(18, 18)
_SIDEBAR_ITEM_HEIGHT = 22
_SPLITTER_HANDLE_WIDTH = 2
_SUMMARY_ITEM_HEIGHT = 26


def _refilter(model: QSortFilterProxyModel) -> None:
    """Re-run the proxy model filter without deprecated invalidation APIs.

    ``QSortFilterProxyModel.invalidateFilter()`` (and the per-orientation
    variants) are deprecated in Qt 6.12. ``QAbstractProxyModel.invalidate()``
    is the non-deprecated entry point and triggers the same refilter of the
    proxy model contents.
    """
    model.invalidate()


class _FallbackIconProvider:
    """Minimal ``IconProvider`` implementation used when none is injected.

    Maps ``file_navigator.*`` logical names to Qt standard icons so the
    widget remains usable standalone without a theme service.
    """

    _STANDARD_ICONS: ClassVar[dict[str, QStyle.StandardPixmap]] = {
        "file_navigator.arrow_back": QStyle.StandardPixmap.SP_ArrowBack,
        "file_navigator.arrow_forward": QStyle.StandardPixmap.SP_ArrowForward,
        "file_navigator.arrow_up": QStyle.StandardPixmap.SP_ArrowUp,
        "file_navigator.settings": QStyle.StandardPixmap.SP_BrowserReload,
        "file_navigator.refresh": QStyle.StandardPixmap.SP_BrowserReload,
        "file_navigator.save": QStyle.StandardPixmap.SP_DialogSaveButton,
        "file_navigator.delete": QStyle.StandardPixmap.SP_TrashIcon,
        "file_navigator.favorite": QStyle.StandardPixmap.SP_DialogSaveButton,
        "file_navigator.new_folder": QStyle.StandardPixmap.SP_FileIcon,
        "file_navigator.search": QStyle.StandardPixmap.SP_FileDialogContentsView,
        "file_navigator.folder": QStyle.StandardPixmap.SP_DirIcon,
        "file_navigator.folder_open": QStyle.StandardPixmap.SP_DirOpenIcon,
        "file_navigator.hard_drive": QStyle.StandardPixmap.SP_DriveHDIcon,
        "file_navigator.list": QStyle.StandardPixmap.SP_FileDialogListView,
        "file_navigator.grid": QStyle.StandardPixmap.SP_FileDialogDetailedView,
        "file_navigator.recent": QStyle.StandardPixmap.SP_FileDialogStart,
        "file_navigator.drag": QStyle.StandardPixmap.SP_FileLinkIcon,
    }

    def __init__(self) -> None:
        self._qt_provider = QFileIconProvider()

    def icon(
        self,
        name: str,
        size: int | None = None,
        state: object = None,
    ) -> QIcon:
        standard = self._STANDARD_ICONS.get(name)
        if standard is not None:
            return QApplication.style().standardIcon(standard)
        # Unknown names fall back to a folder icon (used for sidebar paths).
        return self._qt_provider.icon(QFileIconProvider.IconType.Folder)

    def text_glyph(self, _name: str) -> str:
        return ""

    def invalidate_cache(self) -> None:
        pass


class FileSelectionMode(StrEnum):
    """The kind of file-system entry accepted by the navigator."""

    FILE = "file"
    FILES = "files"
    DIRECTORY = "directory"


class _FileSystemFilterProxyModel(QSortFilterProxyModel):
    """Filter file names by search text while keeping directories visible."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._query = ""
        self.setDynamicSortFilter(True)
        self.setSortCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)

    def set_query(self, query: str) -> None:
        normalized = query.strip().casefold()
        if normalized == self._query:
            return
        self._query = normalized
        _refilter(self)

    @override
    def filterAcceptsRow(
        self,
        source_row: int,
        source_parent: QModelIndex | QPersistentModelIndex,
    ) -> bool:
        model = self.sourceModel()
        if not isinstance(model, QFileSystemModel):
            return True

        index = model.index(source_row, 0, source_parent)
        if model.isDir(index):
            return True
        if not self._query:
            return True
        return self._query in model.fileName(index).casefold()


class FileNavigator(QWidget):
    """Navigate and select files or directories from the local file system.

    The widget emits absolute ``Path`` values through ``selection_changed``.
    In directory mode, the current directory becomes the selection after an
    explicit navigation. Programmatic initialisation through
    ``set_start_directory`` does not select a source.
    """

    selection_changed = Signal(object)  # tuple[Path, ...]
    current_directory_changed = Signal(object)  # Path
    settings_requested = Signal()

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        icon_provider: IconProvider | None = None,
        translation_service: TranslationService | None = None,
    ) -> None:
        super().__init__(parent)

        self._icon_provider = icon_provider or _FallbackIconProvider()
        self._ts = translation_service or IdentityTranslationService()

        self._selection_mode = FileSelectionMode.FILE
        self._current_directory: Path | None = None
        self._history: list[Path] = []
        self._history_index = -1
        self._bookmarks: tuple[Path, ...] = ()
        self._recent_directories: tuple[Path, ...] = ()
        self._selected_paths: tuple[Path, ...] = ()
        self._directory_selection_enabled = False

        self._qt_icon_provider = QFileIconProvider()
        self._file_model = QFileSystemModel(self)
        self._file_model.setReadOnly(True)
        self._file_model.setFilter(
            QDir.Filter.AllDirs | QDir.Filter.Files | QDir.Filter.NoDotAndDotDot
        )
        self._file_model.setNameFilterDisables(False)

        self._filter_model = _FileSystemFilterProxyModel(self)
        self._filter_model.setSourceModel(self._file_model)

        self._setup_ui()
        self.set_start_directory(self._default_directory())

    # ----- Construction ---------------------------------------------

    def _setup_ui(self) -> None:
        self.setObjectName("cranioz.file_navigator")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self._build_navigation_bar(layout)
        self._build_browser(layout)
        self._build_selection_summary(layout)
        self._rebuild_sidebar()
        self._update_selection_summary(self._selected_paths)
        self._update_navigation_state()

    def _build_navigation_bar(self, layout: QVBoxLayout) -> None:
        navigation = QWidget(self)
        navigation.setObjectName("cranioz.file_navigator.navigation")
        navigation_layout = QHBoxLayout(navigation)
        navigation_layout.setContentsMargins(0, 0, 0, 0)
        navigation_layout.setSpacing(0)

        self._back_button = self._make_tool_button(
            "file_navigator.arrow_back", self._ts.tr("file_navigator.back", "Back")
        )
        self._back_button.setObjectName("cranioz.file_navigator.back_button")
        self._back_button.clicked.connect(self.go_back)
        self._forward_button = self._make_tool_button(
            "file_navigator.arrow_forward", self._ts.tr("file_navigator.forward", "Forward")
        )
        self._forward_button.setObjectName("cranioz.file_navigator.forward_button")
        self._forward_button.clicked.connect(self.go_forward)
        self._up_button = self._make_tool_button(
            "file_navigator.arrow_up", self._ts.tr("file_navigator.up", "Up")
        )
        self._up_button.setObjectName("cranioz.file_navigator.up_button")
        self._up_button.clicked.connect(self.go_up)
        self._refresh_button = self._make_tool_button(
            "file_navigator.refresh", self._ts.tr("file_navigator.refresh", "Refresh")
        )
        self._refresh_button.setObjectName("cranioz.file_navigator.refresh_button")
        self._refresh_button.clicked.connect(self.refresh_current_directory)
        self._bookmark_button = self._make_tool_button(
            "file_navigator.favorite",
            self._ts.tr("file_navigator.add_bookmark", "Add current folder to favorites"),
        )
        self._bookmark_button.setObjectName("cranioz.file_navigator.bookmark_button")
        self._bookmark_button.clicked.connect(self.add_current_directory_bookmark)

        self._settings_button = self._make_tool_button(
            "file_navigator.settings", self._ts.tr("file_navigator.settings", "Settings")
        )
        self._settings_button.setObjectName("cranioz.file_navigator.settings_button")
        self._settings_button.clicked.connect(self._on_settings_clicked)

        self._path_edit = QLineEdit(navigation)
        self._path_edit.setObjectName("cranioz.file_navigator.path")
        self._path_edit.setPlaceholderText(
            self._ts.tr("file_navigator.path_placeholder", "Enter a folder path")
        )
        self._path_edit.setAccessibleName(
            self._ts.tr("file_navigator.current_folder", "Current folder")
        )
        self._path_edit.returnPressed.connect(self._on_path_entered)

        self._search_edit = QLineEdit(navigation)
        self._search_edit.setObjectName("cranioz.file_navigator.search")
        self._search_edit.setClearButtonEnabled(True)
        self._search_edit.setPlaceholderText(
            self._ts.tr("file_navigator.search_placeholder", "Search in current folder")
        )
        self._search_edit.setAccessibleName(
            self._ts.tr("file_navigator.search_files", "Search files")
        )
        self._search_edit.textChanged.connect(self._filter_model.set_query)

        navigation_layout.addWidget(self._back_button)
        navigation_layout.addWidget(self._forward_button)
        navigation_layout.addWidget(self._up_button)
        navigation_layout.addWidget(self._refresh_button)
        navigation_layout.addWidget(self._path_edit, 1)
        navigation_layout.addWidget(self._search_edit)
        navigation_layout.addWidget(self._bookmark_button)
        navigation_layout.addWidget(self._settings_button)
        layout.addWidget(navigation)

    def _build_browser(self, layout: QVBoxLayout) -> None:
        self._sidebar = DragList(self, compact=True)
        self._sidebar.setObjectName("cranioz.file_navigator.sidebar")
        self._sidebar_lists: dict[str, QListWidget] = {}

        sidebar_sections = (
            ("favorites", self._ts.tr("file_navigator.favorites", "Favorites")),
            ("recent", self._ts.tr("file_navigator.recent", "Recent")),
            ("locations", self._ts.tr("file_navigator.locations", "Locations")),
            ("volumes", self._ts.tr("file_navigator.volumes", "Volumes")),
        )
        for key, title in sidebar_sections:
            path_list = QListWidget(self)
            path_list.setObjectName(f"cranioz.file_navigator.sidebar.{key}")
            path_list.setProperty("role", "file-navigator-sidebar-list")
            path_list.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
            path_list.setIconSize(_SIDEBAR_ICON_SIZE)
            path_list.setUniformItemSizes(True)
            path_list.itemClicked.connect(self._on_sidebar_item_clicked)

            section = CollapsibleSection(
                title,
                expanded=True,
                icon_provider=self._icon_provider,
                parent=self,
                compact=True,
            )
            section.setObjectName(f"cranioz.file_navigator.sidebar.section.{key}")
            section.set_body_widget(path_list)
            self._sidebar_lists[key] = path_list
            self._sidebar.add_section(key, section)

        self._file_view = QTableView(self)
        self._file_view.setObjectName("cranioz.file_navigator.files")
        self._file_view.setModel(self._filter_model)
        self._file_view.setIconSize(_FILE_ICON_SIZE)
        self._file_view.setAlternatingRowColors(True)
        self._file_view.setShowGrid(False)
        self._file_view.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._file_view.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self._file_view.setSortingEnabled(True)
        self._file_view.sortByColumn(0, Qt.SortOrder.AscendingOrder)
        self._file_view.verticalHeader().hide()
        self._file_view.verticalHeader().setDefaultSectionSize(_FILE_ROW_HEIGHT)
        header = self._file_view.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self._file_view.setColumnHidden(2, True)
        self._file_view.activated.connect(self._on_file_activated)
        selection_model = self._file_view.selectionModel()
        if selection_model is not None:
            selection_model.selectionChanged.connect(self._on_file_selection_changed)

        self._splitter = QSplitter(Qt.Orientation.Horizontal, self)
        self._splitter.setObjectName("cranioz.file_navigator.splitter")
        self._splitter.setChildrenCollapsible(False)
        self._splitter.setHandleWidth(_SPLITTER_HANDLE_WIDTH)
        self._splitter.addWidget(self._sidebar)
        self._splitter.addWidget(self._file_view)
        self._splitter.setStretchFactor(0, 1)
        self._splitter.setStretchFactor(1, 4)
        self._splitter.setSizes([155, 645])
        layout.addWidget(self._splitter, 1)

    def _build_selection_summary(self, layout: QVBoxLayout) -> None:
        self._selection_summary = QListWidget(self)
        self._selection_summary.setObjectName("cranioz.file_navigator.selection_summary")
        self._selection_summary.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self._selection_summary.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._selection_summary.setIconSize(_SIDEBAR_ICON_SIZE)
        self._selection_summary.setMinimumHeight(_SELECTION_SUMMARY_MIN_HEIGHT)
        self._selection_summary.setMaximumHeight(_SELECTION_SUMMARY_MAX_HEIGHT)
        layout.addWidget(self._selection_summary)

        self.setAccessibleName(self._ts.tr("file_navigator.name", "File navigator"))
        self._file_view.setAccessibleName(
            self._ts.tr("file_navigator.available_files", "Available files")
        )
        self._selection_summary.setAccessibleName(
            self._ts.tr("file_navigator.selected_items", "Selected items")
        )

    def _make_tool_button(
        self,
        icon_name: str,
        tooltip: str,
    ) -> QToolButton:
        button = QToolButton(self)
        button.setProperty("class", "compact-icon")
        button.setFixedSize(_NAVIGATION_BUTTON_SIZE)
        button.setAutoRaise(True)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setIconSize(_NAVIGATION_ICON_SIZE)
        button.setIcon(self._icon_provider.icon(icon_name))
        self._set_button_text(button, tooltip)
        return button

    def retranslate_ui(self) -> None:
        """Reapply translated texts without changing navigation or selection."""
        tr = self._ts.tr
        self._set_button_text(self._back_button, tr("file_navigator.back", "Back"))
        self._set_button_text(self._forward_button, tr("file_navigator.forward", "Forward"))
        self._set_button_text(self._up_button, tr("file_navigator.up", "Up"))
        self._set_button_text(self._refresh_button, tr("file_navigator.refresh", "Refresh"))
        self._set_button_text(
            self._bookmark_button,
            tr("file_navigator.add_bookmark", "Add current folder to favorites"),
        )
        self._set_button_text(self._settings_button, tr("file_navigator.settings", "Settings"))

        self._path_edit.setPlaceholderText(
            tr("file_navigator.path_placeholder", "Enter a folder path")
        )
        self._path_edit.setAccessibleName(tr("file_navigator.current_folder", "Current folder"))
        self._search_edit.setPlaceholderText(
            tr("file_navigator.search_placeholder", "Search in current folder")
        )
        self._search_edit.setAccessibleName(tr("file_navigator.search_files", "Search files"))

        self.setAccessibleName(tr("file_navigator.name", "File navigator"))
        self._file_view.setAccessibleName(tr("file_navigator.available_files", "Available files"))
        self._selection_summary.setAccessibleName(
            tr("file_navigator.selected_items", "Selected items")
        )
        self._sidebar.section("favorites").set_title(tr("file_navigator.favorites", "Favorites"))
        self._sidebar.section("recent").set_title(tr("file_navigator.recent", "Recent"))
        self._sidebar.section("locations").set_title(tr("file_navigator.locations", "Locations"))
        self._sidebar.section("volumes").set_title(tr("file_navigator.volumes", "Volumes"))

        self._rebuild_sidebar()
        self._update_selection_summary(self._selected_paths)

    # ----- Public configuration -------------------------------------

    @property
    def selection_mode(self) -> FileSelectionMode:
        return self._selection_mode

    def set_selection_mode(self, mode: FileSelectionMode) -> None:
        if not isinstance(mode, FileSelectionMode):
            raise TypeError("selection mode must be a FileSelectionMode")
        self._selection_mode = mode
        self._directory_selection_enabled = False
        self._file_view.clearSelection()

        if mode is FileSelectionMode.FILES:
            qt_mode = QAbstractItemView.SelectionMode.ExtendedSelection
        else:
            qt_mode = QAbstractItemView.SelectionMode.SingleSelection
        self._file_view.setSelectionMode(qt_mode)
        self._refresh_selection()

    def set_accepted_formats(self, formats: Iterable[str]) -> None:
        normalized = tuple(
            dict.fromkeys(
                item.strip().casefold().lstrip(".") for item in formats if item.strip().lstrip(".")
            )
        )
        name_filters = [f"*.{item}" for item in normalized] or ["*"]
        self._file_model.setNameFilters(name_filters)
        _refilter(self._filter_model)
        self._file_view.clearSelection()
        self._refresh_selection()

    def accepted_formats(self) -> tuple[str, ...]:
        filters = self._file_model.nameFilters()
        if filters == ["*"]:
            return ()
        return tuple(item.removeprefix("*.") for item in filters)

    def set_start_directory(self, path: Path) -> None:
        target = self._validated_directory(path)
        if target is None:
            return
        self._history = [target]
        self._history_index = 0
        self._directory_selection_enabled = False
        self._file_view.clearSelection()
        self._set_current_directory(target)
        self._rebuild_sidebar()
        self._refresh_selection()
        self._update_navigation_state()

    def set_bookmarks(self, paths: Iterable[Path]) -> None:
        normalized: list[Path] = []
        for path in paths:
            target = self._validated_directory(path)
            if target is not None and target not in normalized:
                normalized.append(target)
        self._bookmarks = tuple(normalized)
        self._rebuild_sidebar()

    def bookmarks(self) -> tuple[Path, ...]:
        return self._bookmarks

    def recent_directories(self) -> tuple[Path, ...]:
        return self._recent_directories

    def add_current_directory_bookmark(self) -> bool:
        current = self._current_directory
        if current is None or current in self._bookmarks:
            return False
        self._bookmarks = (*self._bookmarks, current)
        self._rebuild_sidebar()
        self._sidebar.section("favorites").set_expanded(True)
        return True

    def set_search_text(self, text: str) -> None:
        self._search_edit.setText(text)
        self._filter_model.set_query(text)

    def search_text(self) -> str:
        return self._search_edit.text()

    # ----- Public navigation ----------------------------------------

    def current_directory(self) -> Path:
        if self._current_directory is None:
            return self._default_directory()
        return self._current_directory

    def selected_paths(self) -> tuple[Path, ...]:
        return self._selected_paths

    def navigate_to(self, path: Path) -> None:
        target = self._validated_directory(path)
        if target is None:
            return

        if target != self._current_directory:
            del self._history[self._history_index + 1 :]
            self._history.append(target)
            self._history_index = len(self._history) - 1

        self._set_current_directory(target)
        self._record_recent(target)
        if self._selection_mode is FileSelectionMode.DIRECTORY:
            self._directory_selection_enabled = True
        self._refresh_selection()
        self._update_navigation_state()

    def go_back(self) -> None:
        if self._history_index <= 0:
            return
        self._history_index -= 1
        self._show_history_directory(self._history[self._history_index])

    def go_forward(self) -> None:
        if self._history_index >= len(self._history) - 1:
            return
        self._history_index += 1
        self._show_history_directory(self._history[self._history_index])

    def go_up(self) -> None:
        current = self.current_directory()
        parent = current.parent
        if parent != current:
            self.navigate_to(parent)

    def refresh_current_directory(self) -> None:
        self._set_view_root()
        _refilter(self._filter_model)
        self._file_view.viewport().update()

    def _on_settings_clicked(self) -> None:
        self.settings_requested.emit()

    # ----- Navigation internals -------------------------------------

    def _show_history_directory(self, directory: Path) -> None:
        self._set_current_directory(directory)
        self._record_recent(directory)
        if self._selection_mode is FileSelectionMode.DIRECTORY:
            self._directory_selection_enabled = True
        self._refresh_selection()
        self._update_navigation_state()

    def _set_current_directory(self, directory: Path) -> None:
        changed = directory != self._current_directory
        self._current_directory = directory
        if changed:
            self._file_view.clearSelection()
        self._path_edit.setText(str(directory))
        self._set_view_root()
        self._search_edit.clear()
        if changed:
            self.current_directory_changed.emit(directory)

    def _set_view_root(self) -> None:
        current = self.current_directory()
        root = self._file_model.setRootPath(str(current))
        self._file_view.setRootIndex(self._filter_model.mapFromSource(root))

    def _update_navigation_state(self) -> None:
        self._back_button.setEnabled(self._history_index > 0)
        self._forward_button.setEnabled(self._history_index < len(self._history) - 1)
        current = self.current_directory()
        self._up_button.setEnabled(current.parent != current)

    def _record_recent(self, directory: Path) -> None:
        updated = (directory, *(path for path in self._recent_directories if path != directory))
        self._recent_directories = updated[:_MAX_RECENT_DIRECTORIES]
        self._rebuild_sidebar()

    def _on_path_entered(self) -> None:
        text = self._path_edit.text().strip()
        if text:
            self.navigate_to(Path(text))

    def _on_file_activated(self, index: QModelIndex) -> None:
        source_index = self._filter_model.mapToSource(index)
        if self._file_model.isDir(source_index):
            self.navigate_to(Path(self._file_model.filePath(source_index)))

    def _on_sidebar_item_clicked(self, item: QListWidgetItem) -> None:
        raw_path = item.data(_PATH_ROLE)
        if isinstance(raw_path, str) and raw_path:
            self.navigate_to(Path(raw_path))

    # ----- Selection ------------------------------------------------

    def _on_file_selection_changed(
        self,
        _selected: object = None,
        _deselected: object = None,
    ) -> None:
        if self._selection_mode is FileSelectionMode.DIRECTORY:
            return
        self._refresh_selection()

    def _refresh_selection(self) -> None:
        selection: tuple[Path, ...]
        if self._selection_mode is FileSelectionMode.DIRECTORY:
            if self._directory_selection_enabled:
                selection = (self.current_directory(),)
            else:
                selection = ()
        else:
            selection = self._selected_files_from_view()

        if selection == self._selected_paths:
            self._update_selection_summary(selection)
            return

        self._selected_paths = selection
        self._update_selection_summary(selection)
        self.selection_changed.emit(selection)

    def _selected_files_from_view(self) -> tuple[Path, ...]:
        selection_model = self._file_view.selectionModel()
        paths: list[Path] = []
        for index in selection_model.selectedRows(0):
            source_index = self._filter_model.mapToSource(index)
            if self._file_model.isDir(source_index):
                continue
            paths.append(Path(self._file_model.filePath(source_index)))
        return tuple(sorted(paths, key=lambda item: str(item).casefold()))

    def _update_selection_summary(self, paths: tuple[Path, ...]) -> None:
        self._selection_summary.clear()
        if not paths:
            item = QListWidgetItem(self._ts.tr("file_navigator.no_selection", "No item selected"))
            item.setFlags(Qt.ItemFlag.NoItemFlags)
            self._selection_summary.addItem(item)
            return

        for path in paths:
            info = QFileInfo(str(path))
            name = info.fileName() or path.anchor or str(path)
            if info.isDir():
                detail = self._ts.tr("file_navigator.folder", "Folder")
            else:
                detail = self._format_size(info.size())
            modified = QLocale().toString(
                info.lastModified(),
                QLocale.FormatType.ShortFormat,
            )
            item = QListWidgetItem(
                self._qt_icon_provider.icon(info),
                f"{name} | {detail} | {modified}",
            )
            item.setFlags(Qt.ItemFlag.ItemIsEnabled)
            item.setSizeHint(QSize(0, _SUMMARY_ITEM_HEIGHT))
            item.setToolTip(str(path))
            self._selection_summary.addItem(item)

    # ----- Sidebar --------------------------------------------------

    def _rebuild_sidebar(self) -> None:
        if not hasattr(self, "_sidebar_lists"):
            return

        for path_list in self._sidebar_lists.values():
            path_list.blockSignals(True)
            path_list.clear()

        self._rebuild_favorites()
        self._rebuild_recent()
        self._rebuild_locations()
        self._rebuild_volumes()

        for key, path_list in self._sidebar_lists.items():
            if self._sidebar_section_is_empty(key, path_list):
                self._sidebar.section(key).set_expanded(False)

        self._highlight_current_directory_in_sidebar()
        for path_list in self._sidebar_lists.values():
            path_list.blockSignals(False)

    def _sidebar_section_is_empty(self, key: str, path_list: QListWidget) -> bool:
        if key == "favorites":
            return not self._bookmarks
        if key == "recent":
            return not self._recent_directories
        return path_list.count() == 0

    def _rebuild_favorites(self) -> None:
        favorites = self._sidebar_lists["favorites"]
        if self._bookmarks:
            for path in self._bookmarks:
                self._add_sidebar_path(favorites, path)
            return
        self._add_sidebar_caption(
            favorites,
            self._ts.tr("file_navigator.no_favorites", "No favorites"),
        )

    def _rebuild_recent(self) -> None:
        recent = self._sidebar_lists["recent"]
        if self._recent_directories:
            for path in self._recent_directories:
                self._add_sidebar_path(recent, path)
            return
        self._add_sidebar_caption(
            recent,
            self._ts.tr("file_navigator.no_recent", "No recent directories"),
        )

    def _rebuild_locations(self) -> None:
        locations = self._sidebar_lists["locations"]
        for label, location in self._standard_locations():
            raw_path = QStandardPaths.writableLocation(location)
            location_path = Path(raw_path) if raw_path else None
            if location_path is not None and location_path.is_dir():
                self._add_sidebar_path(
                    locations,
                    location_path,
                    label=self._ts.tr(f"file_navigator.location.{label.lower()}", label),
                )

    def _rebuild_volumes(self) -> None:
        volumes = self._sidebar_lists["volumes"]
        for volume in QStorageInfo.mountedVolumes():
            if volume.isValid() and volume.isReady():
                path = Path(volume.rootPath())
                label = volume.displayName() or path.anchor or str(path)
                self._add_sidebar_path(volumes, path, label=label)

    def _highlight_current_directory_in_sidebar(self) -> None:
        if self._current_directory is None:
            return
        current = str(self._current_directory)
        for path_list in self._sidebar_lists.values():
            for row in range(path_list.count()):
                item = path_list.item(row)
                if item is not None and item.data(_PATH_ROLE) == current:
                    path_list.setCurrentRow(row)
                    return

    def _add_sidebar_caption(self, path_list: QListWidget, title: str) -> None:
        item = QListWidgetItem(title)
        item.setFlags(Qt.ItemFlag.NoItemFlags)
        item.setSizeHint(QSize(0, _SIDEBAR_ITEM_HEIGHT))
        path_list.addItem(item)

    def _add_sidebar_path(
        self,
        path_list: QListWidget,
        path: Path,
        *,
        label: str | None = None,
    ) -> None:
        display = label or self._path_display_name(path)
        item = QListWidgetItem(self._icon_provider.icon("file_navigator.folder"), display)
        item.setData(_PATH_ROLE, str(path))
        item.setToolTip(str(path))
        item.setSizeHint(QSize(0, _SIDEBAR_ITEM_HEIGHT))
        path_list.addItem(item)

    @staticmethod
    def _standard_locations() -> tuple[tuple[str, QStandardPaths.StandardLocation], ...]:
        location = QStandardPaths.StandardLocation
        return (
            ("Home", location.HomeLocation),
            ("Desktop", location.DesktopLocation),
            ("Documents", location.DocumentsLocation),
            ("Downloads", location.DownloadLocation),
            ("Pictures", location.PicturesLocation),
            ("Music", location.MusicLocation),
            ("Videos", location.MoviesLocation),
        )

    # ----- Helpers --------------------------------------------------

    @staticmethod
    def _default_directory() -> Path:
        raw_path = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.HomeLocation)
        return Path(raw_path) if raw_path else Path.home()

    @staticmethod
    def _normalized_path(path: Path) -> Path:
        expanded = path.expanduser()
        try:
            return expanded.resolve(strict=False)
        except OSError:
            return expanded.absolute()

    @classmethod
    def _validated_directory(cls, path: Path) -> Path | None:
        target = cls._normalized_path(path)
        return target if target.is_dir() else None

    @staticmethod
    def _path_display_name(path: Path) -> str:
        return path.name or path.anchor.rstrip("\\/") or str(path)

    @staticmethod
    def _format_size(size: int) -> str:
        value = float(size)
        units = ("B", "KB", "MB", "GB", "TB")
        for unit in units:
            if value < 1024.0 or unit == units[-1]:
                if unit == "B":
                    return f"{int(value)} {unit}"
                return f"{value:.1f} {unit}"
            value /= 1024.0
        return f"{size} B"

    @staticmethod
    def _set_button_text(button: QToolButton, text: str) -> None:
        button.setToolTip(text)
        button.setAccessibleName(text)
