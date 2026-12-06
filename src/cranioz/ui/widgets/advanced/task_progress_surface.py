"""Generic task progress surface.

A non-modal top-level widget that reflects the lifecycle of a dispatched
``Task`` (ADR-0011) to the user. It is intentionally *not* import-specific:
any long-running operation (import, export, segmentation) can bind a
``TaskHandle`` to it and drive its callbacks.

Design constraints:

- The widget does **not** dispatch tasks and does **not** subscribe to
  anything. ``bind(handle)`` only stores the handle so that a user click
  on *Cancel* can call ``handle.cancel()``. The ``on_*`` methods are the
  public entry points through which the caller (usually an application
  service) forwards the ``TaskManager`` callbacks.
- The widget owns no colors or opacities. Appearance comes from the
  global theme (``ThemeCompiler``); the surface only sets an
  ``objectName`` and a ``state`` dynamic property so future QSS rules
  can target it without touching this module.
- All user-facing strings go through ``self.tr(...)`` with the English
  text as the source. This mirrors ``SearchField`` and keeps the widget
  translatable without a hard dependency on ``TranslationService``.
- The widget is a top-level ``QWidget`` with ``WA_DeleteOnClose``. The
  caller is responsible for positioning and showing it. A future
  overlay adapter can host it in the ``OverlayManager`` without changing
  this contract.

State machine (invalid transitions are logged and ignored, never
raised — the widget is reactive to external callbacks and must not
crash the caller):

    IDLE       -> RUNNING        (on_progress)
    RUNNING    -> CANCELLING     (cancel_requested)
    RUNNING    -> COMPLETED      (on_result)
    RUNNING    -> FAILED         (on_error)
    RUNNING    -> CANCELLED      (on_cancel)
    CANCELLING -> CANCELLED      (on_cancel)
    CANCELLING -> COMPLETED      (on_result — terminal race)
    CANCELLING -> FAILED         (on_error — terminal race)
    {COMPLETED, FAILED, CANCELLED} -> IDLE (reset)
"""

from __future__ import annotations

import logging
from enum import StrEnum
from typing import TYPE_CHECKING

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from cranioz.ui.widgets.advanced.progress_bar import ProgressBar

if TYPE_CHECKING:
    from cranioz.application.tasks.base import TaskHandle

_logger = logging.getLogger(__name__)


class TaskProgressState(StrEnum):
    """Lifecycle state of the progress surface.

    The string values mirror ``TaskState`` where a counterpart exists,
    so the widget stays easy to reason about without importing the
    application task module at runtime.
    """

    IDLE = "idle"
    RUNNING = "running"
    CANCELLING = "cancelling"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


_TERMINAL_STATES: frozenset[TaskProgressState] = frozenset(
    {
        TaskProgressState.COMPLETED,
        TaskProgressState.FAILED,
        TaskProgressState.CANCELLED,
    }
)


class TaskProgressSurface(QWidget):
    """Non-modal surface that reflects a dispatched task's progress.

    Signals:
        cancel_requested: emitted when the user clicks *Cancel* in a
            cancellable state. The caller may forward it to a service.
        dismissed: emitted when the user clicks *Dismiss* after a
            terminal state. The caller may close or delete the widget.
    """

    cancel_requested = Signal()
    dismissed = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("cranioz.task_progress_surface")
        self.setWindowFlags(Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)

        self._state: TaskProgressState = TaskProgressState.IDLE
        self._handle: TaskHandle | None = None

        self._title_label = QLabel(self)
        self._title_label.setObjectName("cranioz.task_progress_surface.title")
        self._title_label.setProperty("role", "title")
        self._title_label.setWordWrap(True)

        self._progress_bar = ProgressBar(self)
        self._progress_bar.setObjectName("cranioz.task_progress_surface.bar")
        self._progress_bar.set_indeterminate(False)
        self._progress_bar.setValue(0)

        self._message_label = QLabel(self)
        self._message_label.setObjectName("cranioz.task_progress_surface.message")
        self._message_label.setProperty("role", "caption")
        self._message_label.setWordWrap(True)
        self._message_label.hide()

        self._cancel_button = QPushButton(self.tr("Cancel"), self)
        self._cancel_button.setObjectName("cranioz.task_progress_surface.cancel")
        self._cancel_button.setAutoDefault(False)
        self._cancel_button.clicked.connect(self._on_cancel_clicked)
        self._cancel_button.hide()

        self._dismiss_button = QPushButton(self.tr("Dismiss"), self)
        self._dismiss_button.setObjectName("cranioz.task_progress_surface.dismiss")
        self._dismiss_button.setAutoDefault(False)
        self._dismiss_button.clicked.connect(self._on_dismiss_clicked)
        self._dismiss_button.hide()

        actions = QHBoxLayout()
        actions.setContentsMargins(0, 0, 0, 0)
        actions.setSpacing(8)
        actions.addStretch(1)
        actions.addWidget(self._cancel_button)
        actions.addWidget(self._dismiss_button)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)
        layout.addWidget(self._title_label)
        layout.addWidget(self._progress_bar)
        layout.addWidget(self._message_label)
        layout.addLayout(actions)

        self._apply_state(TaskProgressState.IDLE)
        self._update_accessible_name()

    # ----- Public API ----------------------------------------------

    def bind(self, handle: TaskHandle) -> None:
        """Store the handle so *Cancel* can call ``handle.cancel()``.

        The handle is not subscribed to; the caller forwards
        ``TaskManager`` callbacks through ``on_progress`` / ``on_result``
        / ``on_error`` / ``on_cancel``.
        """
        self._handle = handle

    def state(self) -> TaskProgressState:
        """Return the current state (for tests and callers)."""
        return self._state

    def on_progress(self, value: float) -> None:
        """Reflect a progress update.

        ``value < 0`` means *indeterminate*. ``value >= 0`` is a
        percentage in the ``[0, 100]`` range (values above 100 are
        clamped by ``QProgressBar``).
        """
        if self._state in _TERMINAL_STATES:
            _logger.debug(
                "task_progress_surface: ignoring progress %r in terminal state %s",
                value,
                self._state,
            )
            return

        if self._state is TaskProgressState.IDLE:
            self._apply_state(TaskProgressState.RUNNING)

        if value < 0:
            self._progress_bar.set_indeterminate(True)
        else:
            self._progress_bar.set_indeterminate(False)
            self._progress_bar.setValue(int(value))

    def on_result(self, value: object) -> None:
        """Mark the surface as completed. ``value`` is not displayed."""
        del value  # The surface deliberately does not render the result.
        if self._state in _TERMINAL_STATES:
            _logger.warning(
                "task_progress_surface: on_result after terminal state %s",
                self._state,
            )
            return
        self._progress_bar.set_indeterminate(False)
        self._progress_bar.setValue(100)
        self._apply_state(TaskProgressState.COMPLETED)

    def on_error(self, exc: BaseException) -> None:
        """Mark the surface as failed and render the error message."""
        if self._state in _TERMINAL_STATES:
            _logger.warning(
                "task_progress_surface: on_error after terminal state %s",
                self._state,
            )
            return
        self._progress_bar.set_indeterminate(False)
        self._message_label.setText(str(exc) or type(exc).__name__)
        self._message_label.show()
        self._apply_state(TaskProgressState.FAILED)

    def on_cancel(self) -> None:
        """Mark the surface as cancelled."""
        if self._state in _TERMINAL_STATES:
            _logger.warning(
                "task_progress_surface: on_cancel after terminal state %s",
                self._state,
            )
            return
        self._progress_bar.set_indeterminate(False)
        self._apply_state(TaskProgressState.CANCELLED)

    def reset(self) -> None:
        """Return the surface to ``IDLE`` and clear transient UI."""
        self._handle = None
        self._progress_bar.set_indeterminate(False)
        self._progress_bar.setValue(0)
        self._message_label.clear()
        self._message_label.hide()
        self._apply_state(TaskProgressState.IDLE)

    # ----- Internal ------------------------------------------------

    def _on_cancel_clicked(self) -> None:
        if self._state is not TaskProgressState.RUNNING:
            return
        if self._handle is None:
            _logger.warning("task_progress_surface: cancel clicked without a bound handle")
            return
        self._apply_state(TaskProgressState.CANCELLING)
        self._handle.cancel()
        self.cancel_requested.emit()

    def _on_dismiss_clicked(self) -> None:
        if self._state not in _TERMINAL_STATES:
            return
        self.dismissed.emit()

    def _apply_state(self, state: TaskProgressState) -> None:
        self._state = state
        self.setProperty("state", state.value)

        running = state in (TaskProgressState.RUNNING, TaskProgressState.CANCELLING)
        terminal = state in _TERMINAL_STATES

        self._cancel_button.setVisible(running)
        self._cancel_button.setEnabled(state is TaskProgressState.RUNNING)
        self._dismiss_button.setVisible(terminal)
        self._dismiss_button.setEnabled(terminal)

        if state is TaskProgressState.CANCELLING:
            self._progress_bar.set_indeterminate(True)

        self._title_label.setText(self._title_for_state(state))
        self._update_accessible_name()

        # Re-polish so QSS rules keyed on [state="..."] take effect.
        style = self.style()
        if style is not None:
            style.unpolish(self)
            style.polish(self)

    def _title_for_state(self, state: TaskProgressState) -> str:
        if state is TaskProgressState.IDLE:
            return self.tr("Ready")
        if state is TaskProgressState.RUNNING:
            return self.tr("Working…")
        if state is TaskProgressState.CANCELLING:
            return self.tr("Cancelling…")
        if state is TaskProgressState.COMPLETED:
            return self.tr("Completed")
        if state is TaskProgressState.FAILED:
            return self.tr("Failed")
        return self.tr("Cancelled")

    def _update_accessible_name(self) -> None:
        self.setAccessibleName(self._title_label.text())
