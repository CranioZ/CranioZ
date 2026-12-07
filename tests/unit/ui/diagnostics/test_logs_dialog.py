"""Tests for the read-only Logs Monitor window."""

from __future__ import annotations

import logging

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QPlainTextEdit
from pytestqt.qtbot import QtBot

from cranioz.infrastructure.i18n.translation_service import IdentityTranslationService
from cranioz.ui.diagnostics.logs_dialog import LogsDialog
from cranioz.ui.diagnostics.qt_log_handler import (
    LOG_BUFFER_CAPACITY,
    TAB_BOOT,
    TAB_GENERAL,
    TAB_NAMES,
    QtLogHandler,
)


def _emit(
    handler: QtLogHandler,
    message: str,
    *,
    logger_name: str = "cranioz.__main__",
) -> None:
    handler.handle(
        logging.LogRecord(
            name=logger_name,
            level=logging.INFO,
            pathname=__file__,
            lineno=1,
            msg=message,
            args=(),
            exc_info=None,
        )
    )


def _dialog(qtbot: QtBot, handler: QtLogHandler) -> LogsDialog:
    dialog = LogsDialog(
        handler,
        translation_service=IdentityTranslationService(),
    )
    qtbot.addWidget(dialog)
    return dialog


def test_dialog_is_reusable_non_modal_tool(qtbot: QtBot) -> None:
    dialog = _dialog(qtbot, QtLogHandler())

    assert dialog.windowTitle() == "CranioZ \u2014 Logs Monitor"
    assert dialog.windowModality() is Qt.WindowModality.NonModal
    assert bool(dialog.windowFlags() & Qt.WindowType.Tool)
    assert dialog.isModal() is False


def test_tabs_follow_the_stable_order(qtbot: QtBot) -> None:
    dialog = _dialog(qtbot, QtLogHandler())

    assert (
        tuple(
            dialog._tabs.tabText(index)  # noqa: SLF001
            for index in range(dialog._tabs.count())  # noqa: SLF001
        )
        == TAB_NAMES
    )


def test_each_editor_is_read_only_unwrapped_and_bounded(qtbot: QtBot) -> None:
    dialog = _dialog(qtbot, QtLogHandler())

    for tab in TAB_NAMES:
        editor = dialog.editor(tab)
        assert isinstance(editor, QPlainTextEdit)
        assert editor.isReadOnly()
        assert editor.lineWrapMode() is QPlainTextEdit.LineWrapMode.NoWrap
        assert editor.maximumBlockCount() == LOG_BUFFER_CAPACITY


def test_initial_snapshot_is_shown_without_queued_duplicates(
    qtbot: QtBot,
) -> None:
    handler = QtLogHandler()
    _emit(handler, "before dialog")

    dialog = _dialog(qtbot, handler)
    _emit(handler, "after dialog")
    qtbot.wait(20)

    text = dialog.editor(TAB_BOOT).toPlainText()
    assert text.count("before dialog") == 1
    assert text.count("after dialog") == 1


def test_live_record_is_appended_to_its_routed_tab(qtbot: QtBot) -> None:
    handler = QtLogHandler()
    dialog = _dialog(qtbot, handler)

    _emit(handler, "unmatched", logger_name="cranioz.unknown")
    qtbot.wait(20)

    assert "unmatched" in dialog.editor(TAB_GENERAL).toPlainText()


def test_copy_active_log_adds_trailing_newline(qtbot: QtBot) -> None:
    handler = QtLogHandler()
    _emit(handler, "copy me")
    dialog = _dialog(qtbot, handler)
    dialog._tabs.setCurrentIndex(0)  # noqa: SLF001

    QApplication.clipboard().clear()
    QTest.mouseClick(dialog._copy_button, Qt.MouseButton.LeftButton)  # noqa: SLF001

    copied = QApplication.clipboard().text()
    assert "copy me" in copied
    assert copied.endswith("\n")
    assert not copied.endswith("\n\n")


def test_copy_does_nothing_for_empty_tab(qtbot: QtBot) -> None:
    dialog = _dialog(qtbot, QtLogHandler())
    QApplication.clipboard().setText("unchanged")

    dialog.copy_active_log()

    assert QApplication.clipboard().text() == "unchanged"


def test_exit_button_hides_without_destroying_dialog(qtbot: QtBot) -> None:
    dialog = _dialog(qtbot, QtLogHandler())
    dialog.show()
    qtbot.wait(10)

    QTest.mouseClick(dialog._exit_button, Qt.MouseButton.LeftButton)  # noqa: SLF001

    assert dialog.isVisible() is False
    assert dialog.isHidden() is True


def test_follow_output_stops_when_user_scrolls_up(qtbot: QtBot) -> None:
    handler = QtLogHandler(capacity=200)
    for index in range(120):
        _emit(handler, f"line {index}")
    dialog = _dialog(qtbot, handler)
    dialog.resize(500, 300)
    dialog.show()
    qtbot.wait(20)
    editor = dialog.editor(TAB_BOOT)
    scroll_bar = editor.verticalScrollBar()
    assert scroll_bar.maximum() > 0

    scroll_bar.setValue(0)
    _emit(handler, "while scrolled up")
    qtbot.wait(20)
    assert scroll_bar.value() == 0

    scroll_bar.setValue(scroll_bar.maximum())
    _emit(handler, "after returning to bottom")
    qtbot.wait(20)
    assert scroll_bar.value() == scroll_bar.maximum()
