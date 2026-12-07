"""Read-only developer window for application logging records."""

from __future__ import annotations

import logging

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QFontDatabase
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QHBoxLayout,
    QPlainTextEdit,
    QPushButton,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from cranioz.infrastructure.i18n.translation_service import TranslationService
from cranioz.ui.diagnostics.qt_log_handler import (
    LOG_BUFFER_CAPACITY,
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
        self._watermark = 0

        self.setObjectName("cranioz.logs_dialog")
        self.setWindowTitle("CranioZ \u2014 Logs Monitor")
        self.setWindowModality(Qt.WindowModality.NonModal)
        self.setModal(False)
        self.setSizeGripEnabled(True)
        self.resize(900, 600)
        if icon_provider is not None:
            self.setWindowIcon(icon_provider.icon("logs"))

        self._tabs = QTabWidget(self)
        self._tabs.setObjectName("cranioz.logs_dialog.tabs")
        self._tabs.setDocumentMode(True)

        fixed_font = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
        for tab in TAB_NAMES:
            editor = QPlainTextEdit(self._tabs)
            editor.setObjectName(f"cranioz.logs_dialog.editor.{_object_slug(tab)}")
            editor.setReadOnly(True)
            editor.setUndoRedoEnabled(False)
            editor.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
            editor.setMaximumBlockCount(LOG_BUFFER_CAPACITY)
            editor.setFont(fixed_font)
            self._editors[tab] = editor
            self._tabs.addTab(editor, self._tr(_tab_key(tab), tab))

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
        button_layout.addWidget(self._copy_button)
        button_layout.addWidget(self._exit_button)

        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(12, 12, 12, 12)
        root_layout.setSpacing(8)
        root_layout.addWidget(self._tabs, 1)
        root_layout.addLayout(button_layout)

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

    def copy_active_log(self) -> None:
        """Copy the active tab as text, ending with one trailing newline."""
        current = self._tabs.currentWidget()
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
        for index, tab in enumerate(TAB_NAMES):
            self._tabs.setTabText(index, self._tr(_tab_key(tab), tab))

        copy_text = self._tr(_COPY_KEY, _COPY_TEXT)
        self._copy_button.setText(copy_text)
        self._copy_button.setAccessibleName(copy_text)

        exit_text = self._tr(_EXIT_KEY, _EXIT_TEXT)
        self._exit_button.setText(exit_text)
        self._exit_button.setAccessibleName(exit_text)

    def changeEvent(self, event: QEvent) -> None:  # noqa: N802
        super().changeEvent(event)
        if event.type() == QEvent.Type.LanguageChange:
            self.retranslate_ui()

    def _on_record(self, entry: object) -> None:
        if not isinstance(entry, LogEntry) or entry.sequence <= self._watermark:
            return

        editor = self._editors.get(entry.tab)
        if editor is None:
            editor = self._editors["General"]

        scroll_bar = editor.verticalScrollBar()
        follow_output = scroll_bar.value() >= scroll_bar.maximum()
        editor.appendPlainText(_format_entry(entry))
        if follow_output:
            scroll_bar.setValue(scroll_bar.maximum())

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
