"""Tests for the shared dialog shell."""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QDialog, QLabel, QLineEdit, QPushButton

from cranioz.ui.dialogs.base import BaseDialog


@dataclass(frozen=True)
class _DialogRequest:
    value: str


class _TestDialog(BaseDialog[_DialogRequest]):
    def __init__(self, *, value: str = "selected") -> None:
        super().__init__("Test dialog")
        self._value = value
        self.retranslate_calls = 0
        self.set_content(QLabel("Content"))
        self.add_cancel_action()
        self.set_primary_action("Add")

    def _build_request(self) -> _DialogRequest | None:
        if not self._value:
            return None
        return _DialogRequest(self._value)

    def retranslate_ui(self) -> None:
        super().retranslate_ui()
        self.retranslate_calls += 1


def test_shell_defaults(qtbot) -> None:
    dialog = _TestDialog()
    qtbot.addWidget(dialog)

    assert dialog.windowTitle() == "Test dialog"
    assert dialog.accessibleName() == "Test dialog"
    assert dialog.windowModality() is Qt.WindowModality.WindowModal
    assert dialog.styleSheet() == ""
    assert dialog.content_widget() is not None
    assert dialog.cancel_button is not None
    assert dialog.primary_button is not None
    assert dialog.request() is None
    assert dialog.window_header is None
    assert dialog.close_button is None
    assert dialog.expand_button is None
    assert bool(
        dialog.windowFlags() & Qt.WindowType.FramelessWindowHint
    ) is False


def test_shell_uses_expand_icon_by_default(qtbot) -> None:
    dialog = BaseDialog[object]("Default icon")
    qtbot.addWidget(dialog)

    assert dialog.windowIcon().isNull() is False
    assert dialog.windowIcon().pixmap(16, 16).isNull() is False


def test_window_icon_can_be_set_and_cleared(qtbot) -> None:
    pixmap = QPixmap(16, 16)
    pixmap.fill(Qt.GlobalColor.red)
    icon = QIcon(pixmap)
    dialog = BaseDialog[object]("With icon", window_icon=icon)
    qtbot.addWidget(dialog)

    assert dialog.windowIcon().isNull() is False

    dialog.set_window_icon(None)

    assert dialog.windowIcon().isNull() is True


def test_optional_in_window_header_adds_window_controls(qtbot) -> None:
    dialog = BaseDialog[object](
        "Compact window",
        in_window_header=True,
    )
    qtbot.addWidget(dialog)

    assert dialog.window_header is not None
    assert dialog.close_button is not None
    assert dialog.expand_button is not None
    assert dialog.close_button.accessibleName() == "Close"
    assert dialog.expand_button.accessibleName() == "Expand"
    assert dialog.close_button.icon().isNull() is False
    assert dialog.expand_button.icon().isNull() is False
    assert bool(
        dialog.windowFlags() & Qt.WindowType.FramelessWindowHint
    ) is True


def test_in_window_close_button_rejects_dialog(qtbot) -> None:
    dialog = BaseDialog[object]("Closable", in_window_header=True)
    qtbot.addWidget(dialog)
    dialog.show()
    close_button = dialog.close_button
    assert close_button is not None

    QTest.mouseClick(close_button, Qt.MouseButton.LeftButton)

    assert dialog.result() == QDialog.DialogCode.Rejected


def test_in_window_expand_button_toggles_maximized(
    qtbot,
    monkeypatch,
) -> None:
    dialog = BaseDialog[object]("Expandable", in_window_header=True)
    qtbot.addWidget(dialog)
    state = {"maximized": False}
    calls: list[str] = []
    monkeypatch.setattr(dialog, "isMaximized", lambda: state["maximized"])

    def show_maximized() -> None:
        calls.append("maximize")
        state["maximized"] = True

    def show_normal() -> None:
        calls.append("restore")
        state["maximized"] = False

    monkeypatch.setattr(dialog, "showMaximized", show_maximized)
    monkeypatch.setattr(dialog, "showNormal", show_normal)
    expand_button = dialog.expand_button
    assert expand_button is not None

    QTest.mouseClick(expand_button, Qt.MouseButton.LeftButton)
    assert calls == ["maximize"]
    assert expand_button.accessibleName() == "Restore"

    QTest.mouseClick(expand_button, Qt.MouseButton.LeftButton)
    assert calls == ["maximize", "restore"]
    assert expand_button.accessibleName() == "Expand"


def test_cancel_rejects_without_request(qtbot) -> None:
    dialog = _TestDialog()
    qtbot.addWidget(dialog)
    dialog.show()

    cancel = dialog.cancel_button
    assert cancel is not None
    QTest.mouseClick(cancel, Qt.MouseButton.LeftButton)

    assert dialog.result() == QDialog.DialogCode.Rejected
    assert dialog.request() is None


def test_primary_accepts_with_immutable_request(qtbot) -> None:
    dialog = _TestDialog()
    qtbot.addWidget(dialog)
    dialog.show()

    primary = dialog.primary_button
    assert primary is not None
    QTest.mouseClick(primary, Qt.MouseButton.LeftButton)

    assert dialog.result() == QDialog.DialogCode.Accepted
    assert dialog.request() == _DialogRequest("selected")


def test_missing_request_prevents_acceptance(qtbot) -> None:
    dialog = _TestDialog(value="")
    qtbot.addWidget(dialog)
    dialog.show()

    primary = dialog.primary_button
    assert primary is not None
    QTest.mouseClick(primary, Qt.MouseButton.LeftButton)

    assert dialog.result() == QDialog.DialogCode.Rejected
    assert dialog.request() is None


def test_direct_accept_is_rejected_without_request(qtbot) -> None:
    dialog = _TestDialog()
    qtbot.addWidget(dialog)
    dialog.show()

    dialog.accept()

    assert dialog.result() == QDialog.DialogCode.Rejected
    assert dialog.request() is None


def test_disabled_primary_reports_reason(qtbot) -> None:
    dialog = _TestDialog()
    qtbot.addWidget(dialog)

    dialog.set_primary_action_enabled(False, "Select an item")

    primary = dialog.primary_button
    assert primary is not None
    validation = dialog.findChild(QLabel, "cranioz.dialog.validation")
    assert validation is not None
    assert primary.isEnabled() is False
    assert primary.accessibleDescription() == "Select an item"
    assert validation.text() == "Select an item"
    assert validation.isHidden() is False

    dialog.set_primary_action_enabled(True)
    assert validation.isHidden() is True
    assert primary.accessibleDescription() == ""


def test_enter_in_text_field_does_not_accept(qtbot) -> None:
    dialog = _TestDialog()
    qtbot.addWidget(dialog)
    editor = QLineEdit()
    dialog.set_content(editor)
    dialog.show()
    editor.setFocus()

    accepted: list[bool] = []
    dialog.accepted.connect(lambda: accepted.append(True))
    QTest.keyClick(editor, Qt.Key.Key_Return)

    assert accepted == []
    assert dialog.request() is None


def test_enter_on_primary_action_accepts(qtbot) -> None:
    dialog = _TestDialog()
    qtbot.addWidget(dialog)
    dialog.show()

    primary = dialog.primary_button
    assert primary is not None
    primary.setFocus()
    QTest.keyClick(primary, Qt.Key.Key_Return)

    assert dialog.result() == QDialog.DialogCode.Accepted
    assert dialog.request() == _DialogRequest("selected")


def test_escape_cancels_only_when_cancellable(qtbot) -> None:
    dialog = _TestDialog()
    qtbot.addWidget(dialog)
    dialog.show()

    rejected: list[bool] = []
    dialog.rejected.connect(lambda: rejected.append(True))
    dialog.set_cancellable(False)
    QTest.keyClick(dialog, Qt.Key.Key_Escape)
    assert rejected == []

    dialog.set_cancellable(True)
    QTest.keyClick(dialog, Qt.Key.Key_Escape)
    assert rejected == [True]


def test_language_change_retranslates_existing_instance(qtbot) -> None:
    dialog = _TestDialog()
    qtbot.addWidget(dialog)

    change_event = QEvent(QEvent.Type.LanguageChange)
    dialog.changeEvent(change_event)

    assert dialog.retranslate_calls == 1


def test_non_modal_dialog_is_deleted_on_close(qtbot) -> None:
    dialog = BaseDialog[object](
        "Non-modal",
        window_modality=Qt.WindowModality.NonModal,
    )
    qtbot.addWidget(dialog)

    assert dialog.windowModality() is Qt.WindowModality.NonModal
    assert dialog.testAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)


def test_actions_have_no_automatic_default_buttons(qtbot) -> None:
    dialog = _TestDialog()
    qtbot.addWidget(dialog)

    primary = dialog.primary_button
    cancel = dialog.cancel_button
    assert isinstance(primary, QPushButton)
    assert isinstance(cancel, QPushButton)
    assert primary.autoDefault() is False
    assert primary.isDefault() is False
    assert cancel.autoDefault() is False


def test_secondary_and_leading_actions_are_inserted_in_order(qtbot) -> None:
    dialog = _TestDialog()
    qtbot.addWidget(dialog)

    leading = dialog.add_leading_action("Restore Defaults")
    secondary = dialog.add_secondary_action("Apply")

    assert dialog.leading_button is leading
    assert dialog.secondary_button is secondary
    assert leading.text() == "Restore Defaults"
    assert secondary.text() == "Apply"
    assert leading.accessibleName() == "Restore Defaults"
    assert secondary.accessibleName() == "Apply"
    assert leading.autoDefault() is False
    assert secondary.autoDefault() is False
    assert leading.isDefault() is False
    assert secondary.isDefault() is False
    assert leading.property("class") == "secondary"
    assert secondary.property("class") == "secondary"

    layout = dialog._action_layout  # noqa: SLF001
    validation = dialog.findChild(QLabel, "cranioz.dialog.validation")
    cancel = dialog.cancel_button
    primary = dialog.primary_button
    assert validation is not None
    assert cancel is not None
    assert primary is not None
    indices = [
        layout.indexOf(leading),
        layout.indexOf(validation),
        layout.indexOf(secondary),
        layout.indexOf(cancel),
        layout.indexOf(primary),
    ]
    assert indices == sorted(indices)


def test_adding_secondary_action_after_primary_places_it_before_cancel(qtbot) -> None:
    dialog = BaseDialog[object]("Ordered")
    qtbot.addWidget(dialog)
    dialog.add_cancel_action()
    dialog.set_primary_action("OK")

    secondary = dialog.add_secondary_action("Apply")
    leading = dialog.add_leading_action("Restore Defaults")

    layout = dialog._action_layout  # noqa: SLF001
    cancel = dialog.cancel_button
    primary = dialog.primary_button
    assert cancel is not None
    assert primary is not None
    assert layout.indexOf(leading) < layout.indexOf(secondary)
    assert layout.indexOf(secondary) < layout.indexOf(cancel)
    assert layout.indexOf(cancel) < layout.indexOf(primary)

    secondary.setText("Apply changed")
    assert dialog.add_secondary_action("Apply again") is secondary
    assert secondary.text() == "Apply again"
    assert secondary.accessibleName() == "Apply again"
