"""Tests for the read-only Logs Monitor window."""

from __future__ import annotations

import logging
from unittest.mock import MagicMock, patch

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon, QTextOption
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QCheckBox,
    QPlainTextEdit,
    QPushButton,
    QStackedWidget,
)
from pytestqt.qtbot import QtBot

from cranioz.infrastructure.i18n.translation_service import IdentityTranslationService
from cranioz.ui.diagnostics.logs_dialog import LogsDialog
from cranioz.ui.diagnostics.qt_log_handler import (
    LOG_BUFFER_CAPACITY,
    TAB_ALL,
    TAB_BOOT,
    TAB_GENERAL,
    TAB_NAMES,
    QtLogHandler,
)
from cranioz.ui.icons.provider import IconProvider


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


def test_dialog_uses_the_maximize_window_icon(qtbot: QtBot) -> None:
    icon_provider = MagicMock(spec=IconProvider)
    icon_provider.icon.return_value = QIcon()

    dialog = LogsDialog(QtLogHandler(), icon_provider=icon_provider)
    qtbot.addWidget(dialog)

    icon_provider.icon.assert_called_once_with("window_maximize")


def test_tabs_follow_the_stable_order(qtbot: QtBot) -> None:
    dialog = _dialog(qtbot, QtLogHandler())

    assert isinstance(dialog._tab_group, QButtonGroup)  # noqa: SLF001
    assert isinstance(dialog._pages, QStackedWidget)  # noqa: SLF001
    buttons: list[QPushButton] = []
    for index in range(len(TAB_NAMES)):
        button = dialog._tab_group.button(index)  # noqa: SLF001
        assert isinstance(button, QPushButton)
        buttons.append(button)
    assert tuple(button.text() for button in buttons) == TAB_NAMES
    assert all(button.property("role") == "logs-tab" for button in buttons)
    assert all("\n" not in button.text() for button in buttons)
    assert all(button.parentWidget() is dialog._tab_nav for button in buttons)  # noqa: SLF001
    assert dialog.tab_button(TAB_ALL).isChecked()
    assert dialog._pages.currentIndex() == 0  # noqa: SLF001


def test_each_editor_is_read_only_wrapped_and_bounded(qtbot: QtBot) -> None:
    dialog = _dialog(qtbot, QtLogHandler())

    for tab in TAB_NAMES:
        editor = dialog.editor(tab)
        assert isinstance(editor, QPlainTextEdit)
        assert editor.isReadOnly()
        assert editor.lineWrapMode() is QPlainTextEdit.LineWrapMode.WidgetWidth
        assert editor.wordWrapMode() is QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere
        assert editor.maximumBlockCount() == LOG_BUFFER_CAPACITY


def test_word_wrap_checkbox_controls_all_editors(qtbot: QtBot) -> None:
    dialog = _dialog(qtbot, QtLogHandler())
    checkbox = dialog.findChild(QCheckBox, "cranioz.logs_dialog.word_wrap")

    assert checkbox is not None
    assert checkbox.text() == "Word wrap"
    assert checkbox.isChecked()

    QTest.mouseClick(checkbox, Qt.MouseButton.LeftButton)

    assert all(
        dialog.editor(tab).lineWrapMode() is QPlainTextEdit.LineWrapMode.NoWrap for tab in TAB_NAMES
    )

    QTest.mouseClick(checkbox, Qt.MouseButton.LeftButton)

    assert all(
        dialog.editor(tab).lineWrapMode() is QPlainTextEdit.LineWrapMode.WidgetWidth
        for tab in TAB_NAMES
    )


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


def test_boot_tab_is_selectable_and_shows_initialization_records(
    qtbot: QtBot,
) -> None:
    handler = QtLogHandler()
    _emit(handler, "initialization record")
    dialog = _dialog(qtbot, handler)

    boot_index = TAB_NAMES.index(TAB_BOOT)
    dialog.tab_button(TAB_BOOT).click()

    assert dialog._pages.currentIndex() == boot_index  # noqa: SLF001
    assert dialog._pages.currentWidget() is dialog.editor(TAB_BOOT)  # noqa: SLF001
    assert "initialization record" in dialog.editor(TAB_BOOT).toPlainText()


def test_live_record_is_appended_to_its_routed_tab(qtbot: QtBot) -> None:
    handler = QtLogHandler()
    dialog = _dialog(qtbot, handler)

    _emit(handler, "unmatched", logger_name="cranioz.unknown")
    qtbot.wait(20)

    assert "unmatched" in dialog.editor(TAB_GENERAL).toPlainText()
    assert "unmatched" in dialog.editor(TAB_ALL).toPlainText()


def test_all_logs_tab_combines_records_from_every_route(qtbot: QtBot) -> None:
    handler = QtLogHandler()
    _emit(handler, "boot record")
    _emit(handler, "project record", logger_name="cranioz.application.project.manager")
    dialog = _dialog(qtbot, handler)

    text = dialog.editor(TAB_ALL).toPlainText()

    assert text.index("boot record") < text.index("project record")


def test_copy_active_log_adds_trailing_newline(qtbot: QtBot) -> None:
    handler = QtLogHandler()
    _emit(handler, "copy me")
    dialog = _dialog(qtbot, handler)
    dialog.select_tab(TAB_BOOT)

    clipboard = QApplication.clipboard()
    with patch.object(
        clipboard, "setText", MagicMock()
    ) as mock_set_text:  # Avoid depending on the system clipboard
        QTest.mouseClick(dialog._copy_button, Qt.MouseButton.LeftButton)  # noqa: SLF001

        mock_set_text.assert_called_once()
        copied = mock_set_text.call_args[0][0]
        assert "copy me" in copied
        assert copied.endswith("\n")
        assert not copied.endswith("\n\n")


def test_copy_does_nothing_for_empty_tab(qtbot: QtBot) -> None:
    dialog = _dialog(qtbot, QtLogHandler())
    clipboard = QApplication.clipboard()
    with (
        patch.object(
            clipboard, "setText", MagicMock()
        ) as mock_set_text,  # Avoid depending on the system clipboard
        patch.object(clipboard, "text", MagicMock(return_value="unchanged")),
    ):
        dialog.copy_active_log()

        mock_set_text.assert_not_called()
        assert clipboard.text() == "unchanged"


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
    dialog.select_tab(TAB_BOOT)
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
