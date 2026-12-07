"""Read-only developer window for application logging records."""

from __future__ import annotations

import logging

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QFont, QFontDatabase, QTextOption
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QCheckBox,
    QDialog,
    QHBoxLayout,
    QPlainTextEdit,
    QPushButton,
    QSizePolicy,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from cranioz.infrastructure.i18n.translation_service import TranslationService
from cranioz.ui.diagnostics.qt_log_handler import (
    LOG_BUFFER_CAPACITY,
    TAB_ALL,
    TAB_NAMES,
    LogEntry,
    LogSnapshot,
    QtLogHandler,
)
from cranioz.ui.icons.provider import IconProvider

_logger = logging.getLogger(__name__)

_COPY_KEY = "diagnostics.logs.copy"
_COPY_TEXT = "Copy Log"
_EXIT_KEY = "diagnostics.logs.exit"
_EXIT_TEXT = "Exit"
_WORD_WRAP_KEY = "diagnostics.logs.word_wrap"
_WORD_WRAP_TEXT = "Word wrap"
_WORD_WRAP_DEFAULT = True


class LogsDialog(QDialog):
    """Reusable, non-modal viewer for technical logging records."""

    def __init__(
        self,
        handler: QtLogHandler,
        *,
        translation_service: TranslationService | None = None,
        icon_provider: IconProvider | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent, Qt.WindowType.Tool)
        self._handler = handler
        self._translation_service = translation_service
        self._editors: dict[str, QPlainTextEdit] = {}
        self._tab_buttons: dict[str, QPushButton] = {}
        self._watermark = 0

        self._configure_window(icon_provider)
        content = self._build_main_area()
        button_layout = self._build_controls_bar()

        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(12, 12, 12, 12)
        root_layout.setSpacing(8)
        root_layout.addWidget(content, 1)
        root_layout.addLayout(button_layout)

        self._bind_events_and_load()

    def _configure_window(self, icon_provider: IconProvider | None) -> None:
        self.setObjectName("cranioz.logs_dialog")
        self.setWindowTitle("CranioZ \u2014 Logs Monitor")
        self.setWindowModality(Qt.WindowModality.NonModal)
        self.setModal(False)
        self.setSizeGripEnabled(True)
        self.resize(900, 600)
        if icon_provider is not None:
            self.setWindowIcon(icon_provider.icon("window_maximize"))

    def _build_main_area(self) -> QWidget:
        content = QWidget(self)
        self._tab_nav = QWidget(content)
        self._tab_nav.setObjectName("cranioz.logs_dialog.tab_nav")
        self._tab_nav.setMinimumWidth(180)
        self._tab_nav.setMaximumWidth(220)

        nav_layout = QVBoxLayout(self._tab_nav)
        nav_layout.setContentsMargins(0, 0, 0, 0)
        nav_layout.setSpacing(4)

        self._tab_group = QButtonGroup(self)
        self._tab_group.setExclusive(True)

        self._pages = QStackedWidget(content)
        self._pages.setObjectName("cranioz.logs_dialog.pages")

        fixed_font = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
        for index, tab in enumerate(TAB_NAMES):
            self._add_tab_and_editor(index, tab, nav_layout, fixed_font)

        nav_layout.addStretch(1)
        self._tab_group.idClicked.connect(self._on_tab_clicked)
        self._tab_buttons[TAB_NAMES[0]].setChecked(True)
        self._pages.setCurrentIndex(0)

        content_layout = QHBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(8)
        content_layout.addWidget(self._tab_nav)
        content_layout.addWidget(self._pages, 1)
        return content

    def _add_tab_and_editor(
        self,
        index: int,
        tab: str,
        nav_layout: QVBoxLayout,
        fixed_font: QFont,
    ) -> None:
        button = QPushButton(self._tr(_tab_key(tab), tab), self._tab_nav)
        button.setObjectName(f"cranioz.logs_dialog.tab.{_object_slug(tab)}")
        button.setProperty("role", "logs-tab")
        button.setCheckable(True)
        button.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed,
        )
        self._tab_group.addButton(button, index)
        nav_layout.addWidget(button)
        self._tab_buttons[tab] = button

        editor = QPlainTextEdit(self._pages)
        editor.setObjectName(f"cranioz.logs_dialog.editor.{_object_slug(tab)}")
        editor.setReadOnly(True)
        editor.setUndoRedoEnabled(False)
        editor.setWordWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
        editor.setMaximumBlockCount(LOG_BUFFER_CAPACITY)
        editor.setFont(fixed_font)
        self._editors[tab] = editor
        self._pages.addWidget(editor)

    def _build_controls_bar(self) -> QHBoxLayout:
        self._word_wrap_checkbox = QCheckBox(self)
        self._word_wrap_checkbox.setObjectName("cranioz.logs_dialog.word_wrap")
        self._word_wrap_checkbox.setChecked(_WORD_WRAP_DEFAULT)
        self._word_wrap_checkbox.toggled.connect(self._set_word_wrap)

        self._copy_button = QPushButton(self)
        self._copy_button.setObjectName("cranioz.logs_dialog.copy")
        self._copy_button.clicked.connect(self.copy_active_log)

        self._exit_button = QPushButton(self)
        self._exit_button.setObjectName("cranioz.logs_dialog.exit")
        self._exit_button.clicked.connect(self.hide)

        button_layout = QHBoxLayout()
        button_layout.setContentsMargins(0, 0, 0, 0)
        button_layout.setSpacing(8)
        button_layout.addStretch(1)
        button_layout.addWidget(self._word_wrap_checkbox)
        button_layout.addWidget(self._copy_button)
        button_layout.addWidget(self._exit_button)
        return button_layout

    def _bind_events_and_load(self) -> None:
        self._set_word_wrap(self._word_wrap_checkbox.isChecked())
        self._handler.record_logged.connect(
            self._on_record,
            Qt.ConnectionType.QueuedConnection,
        )
        self._populate(self._handler.snapshot())
        self.retranslate_ui()

    def snapshot_watermark(self) -> int:
        """Return the last sequence accepted during initial synchronization."""
        return self._watermark

    def editor(self, tab: str) -> QPlainTextEdit:
        """Return the read-only editor for a tab."""
        return self._editors[tab]

    def tab_button(self, tab: str) -> QPushButton:
        """Return the left-side navigation button for a tab."""
        return self._tab_buttons[tab]

    def select_tab(self, tab: str) -> None:
        """Select one tab and show its editor."""
        index = TAB_NAMES.index(tab)
        self._tab_buttons[tab].setChecked(True)
        self._pages.setCurrentIndex(index)

    def copy_active_log(self) -> None:
        """Copy the active tab as text, ending with one trailing newline."""
        current = self._pages.currentWidget()
        if not isinstance(current, QPlainTextEdit):
            return
        text = current.toPlainText()
        if not text:
            return
        if not text.endswith("\n"):
            text += "\n"
        try:
            QApplication.clipboard().setText(text)
        except Exception:
            _logger.warning("Could not copy the active log tab", exc_info=True)

    def retranslate_ui(self) -> None:
        """Update translatable labels after a language change."""
        for tab in TAB_NAMES:
            text = self._tr(_tab_key(tab), tab)
            button = self._tab_buttons[tab]
            button.setText(text)
            button.setAccessibleName(text)

        copy_text = self._tr(_COPY_KEY, _COPY_TEXT)
        self._copy_button.setText(copy_text)
        self._copy_button.setAccessibleName(copy_text)

        word_wrap_text = self._tr(_WORD_WRAP_KEY, _WORD_WRAP_TEXT)
        self._word_wrap_checkbox.setText(word_wrap_text)
        self._word_wrap_checkbox.setAccessibleName(word_wrap_text)

        exit_text = self._tr(_EXIT_KEY, _EXIT_TEXT)
        self._exit_button.setText(exit_text)
        self._exit_button.setAccessibleName(exit_text)

    def changeEvent(self, event: QEvent) -> None:  # noqa: N802
        super().changeEvent(event)
        if event.type() == QEvent.Type.LanguageChange:
            self.retranslate_ui()

    def _on_tab_clicked(self, index: int) -> None:
        self._pages.setCurrentIndex(index)

    def _on_record(self, entry: object) -> None:
        if not isinstance(entry, LogEntry) or entry.sequence <= self._watermark:
            return

        formatted = _format_entry(entry)
        editor = self._editors.get(entry.tab, self._editors[TAB_ALL])
        self._append_formatted_entry(editor, formatted)
        if entry.tab != TAB_ALL:
            self._append_formatted_entry(self._editors[TAB_ALL], formatted)

    def _append_formatted_entry(
        self,
        editor: QPlainTextEdit,
        formatted: str,
    ) -> None:
        scroll_bar = editor.verticalScrollBar()
        follow_output = scroll_bar.value() >= scroll_bar.maximum()
        editor.appendPlainText(formatted)
        if follow_output:
            scroll_bar.setValue(scroll_bar.maximum())

    def _set_word_wrap(self, enabled: bool) -> None:
        mode = (
            QPlainTextEdit.LineWrapMode.WidgetWidth
            if enabled
            else QPlainTextEdit.LineWrapMode.NoWrap
        )
        for editor in self._editors.values():
            editor.setLineWrapMode(mode)

    def _populate(self, snapshot: LogSnapshot) -> None:
        self._watermark = snapshot.watermark
        for tab in TAB_NAMES:
            editor = self._editors[tab]
            entries = snapshot.entries.get(tab, ())
            if entries:
                editor.setPlainText("\n".join(_format_entry(entry) for entry in entries))
                scroll_bar = editor.verticalScrollBar()
                scroll_bar.setValue(scroll_bar.maximum())

    def _tr(self, key: str, source_text: str) -> str:
        if self._translation_service is None:
            return source_text
        return self._translation_service.tr(key, source_text)


def _format_entry(entry: LogEntry) -> str:
    level_name = logging.getLevelName(entry.level)
    return f"{entry.timestamp} {level_name:<8} {entry.logger_name}: {entry.message}"


def _tab_key(tab: str) -> str:
    return f"diagnostics.logs.tab.{_object_slug(tab)}"


def _object_slug(value: str) -> str:
    return "_".join(value.casefold().split())
