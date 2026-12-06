"""Tests for ``TaskProgressSurface``.

The surface is exercised directly through its public callbacks. Two
helpers are defined locally:

- ``_FakeTaskHandle`` — a mutable ``TaskHandle`` that lets the test
  observe state and verify that ``cancel()`` was called. ``NoOpTaskManager``
  cannot be used for intermediate states because it runs synchronously
  and returns a handle already in a terminal state.
- ``_FakeTask`` — a synchronous ``Task`` used for the end-to-end test
  with the real ``NoOpTaskManager``.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from cranioz.application.tasks.base import (
    CancelToken,
    TaskCancelled,
    TaskState,
)
from cranioz.application.tasks.noop_task_manager import NoOpTaskManager
from cranioz.ui.widgets.advanced.task_progress_surface import (
    TaskProgressState,
    TaskProgressSurface,
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


class _FakeTaskHandle:
    """Mutable ``TaskHandle`` for widget-level tests."""

    def __init__(self, handle_id: str = "fake-handle") -> None:
        self._id = handle_id
        self._state = TaskState.PENDING
        self.cancel_calls = 0

    @property
    def id(self) -> str:
        return self._id

    @property
    def state(self) -> TaskState:
        return self._state

    def set_state(self, state: TaskState) -> None:
        self._state = state

    def cancel(self) -> None:
        self.cancel_calls += 1

    def wait(self, timeout: float | None = None) -> None:  # noqa: ARG002
        return None


class _FakeTask:
    """Synchronous ``Task`` returning a fixed value or raising."""

    def __init__(
        self,
        *,
        result: Any = None,
        error: BaseException | None = None,
        progress_values: tuple[float, ...] = (),
        cancel_after_progress: bool = False,
    ) -> None:
        self._result = result
        self._error = error
        self._progress_values = progress_values
        self._cancel_after_progress = cancel_after_progress

    def run(
        self,
        progress: Callable[[float], None],
        cancel_token: CancelToken,
    ) -> Any:
        for value in self._progress_values:
            progress(value)
        if self._error is not None:
            raise self._error
        if self._cancel_after_progress:
            raise TaskCancelled()
        return self._result


@pytest.fixture
def surface(qtbot: Any) -> TaskProgressSurface:
    widget = TaskProgressSurface()
    qtbot.addWidget(widget)
    widget.show()
    return widget


@pytest.fixture(autouse=True)
def _ensure_qapp() -> None:
    # pytest-qt creates the QApplication lazily; this keeps the module
    # self-contained if a future test is added without ``qtbot``.
    assert QApplication.instance() is not None or QApplication([]) is not None


# ---------------------------------------------------------------------------
# Initial state
# ---------------------------------------------------------------------------


def test_initial_state_is_idle(surface: TaskProgressSurface) -> None:
    assert surface.state() is TaskProgressState.IDLE
    assert surface.property("state") == "idle"
    assert (
        surface.findChild(type(surface._cancel_button), "cranioz.task_progress_surface.cancel")
        is not None
    )
    assert surface._cancel_button.isHidden()
    assert surface._dismiss_button.isHidden()
    assert surface._message_label.isHidden()


def test_object_name_and_delete_on_close(surface: TaskProgressSurface) -> None:
    assert surface.objectName() == "cranioz.task_progress_surface"
    assert surface.testAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)


# ---------------------------------------------------------------------------
# Progress
# ---------------------------------------------------------------------------


def test_progress_transitions_to_running(surface: TaskProgressSurface) -> None:
    surface.on_progress(50.0)
    assert surface.state() is TaskProgressState.RUNNING
    assert surface.property("state") == "running"
    assert surface._progress_bar.value() == 50
    assert surface._progress_bar.indeterminate is False
    assert surface._cancel_button.isVisible()
    assert surface._cancel_button.isEnabled()
    assert surface._dismiss_button.isHidden()


def test_negative_progress_is_indeterminate(surface: TaskProgressSurface) -> None:
    surface.on_progress(-1.0)
    assert surface.state() is TaskProgressState.RUNNING
    assert surface._progress_bar.indeterminate is True


def test_progress_after_indeterminate_returns_to_deterministic(
    surface: TaskProgressSurface,
) -> None:
    surface.on_progress(-1.0)
    assert surface._progress_bar.indeterminate is True
    surface.on_progress(25.0)
    assert surface._progress_bar.indeterminate is False
    assert surface._progress_bar.value() == 25


# ---------------------------------------------------------------------------
# Terminal transitions
# ---------------------------------------------------------------------------


def test_on_result_completes(surface: TaskProgressSurface) -> None:
    surface.on_progress(40.0)
    surface.on_result(object())
    assert surface.state() is TaskProgressState.COMPLETED
    assert surface.property("state") == "completed"
    assert surface._cancel_button.isHidden()
    assert surface._dismiss_button.isVisible()
    assert surface._dismiss_button.isEnabled()


def test_on_error_fails_and_shows_message(surface: TaskProgressSurface) -> None:
    surface.on_progress(10.0)
    surface.on_error(RuntimeError("boom"))
    assert surface.state() is TaskProgressState.FAILED
    assert surface.property("state") == "failed"
    assert "boom" in surface._message_label.text()
    assert surface._message_label.isVisible()
    assert surface._cancel_button.isHidden()
    assert surface._dismiss_button.isVisible()


def test_on_cancel_from_running(surface: TaskProgressSurface) -> None:
    surface.on_progress(10.0)
    surface.on_cancel()
    assert surface.state() is TaskProgressState.CANCELLED
    assert surface._cancel_button.isHidden()
    assert surface._dismiss_button.isVisible()


def test_on_cancel_from_cancelling(surface: TaskProgressSurface) -> None:
    handle = _FakeTaskHandle()
    surface.bind(handle)
    surface.on_progress(10.0)
    surface._on_cancel_clicked()
    assert surface.state() is TaskProgressState.CANCELLING
    surface.on_cancel()
    assert surface.state() is TaskProgressState.CANCELLED


# ---------------------------------------------------------------------------
# Cancel request
# ---------------------------------------------------------------------------


def test_cancel_request_calls_handle_and_emits_signal(
    surface: TaskProgressSurface,
    qtbot: Any,
) -> None:
    handle = _FakeTaskHandle()
    surface.bind(handle)
    surface.on_progress(10.0)

    with qtbot.waitSignal(surface.cancel_requested, timeout=1000):
        surface._cancel_button.click()

    assert handle.cancel_calls == 1
    assert surface.state() is TaskProgressState.CANCELLING
    assert surface._cancel_button.isEnabled() is False
    assert surface._progress_bar.indeterminate is True


@pytest.mark.parametrize(
    "state",
    [
        TaskProgressState.IDLE,
        TaskProgressState.COMPLETED,
        TaskProgressState.FAILED,
        TaskProgressState.CANCELLED,
    ],
)
def test_cancel_request_is_noop_outside_running(
    surface: TaskProgressSurface,
    state: TaskProgressState,
) -> None:
    handle = _FakeTaskHandle()
    surface.bind(handle)
    # Force the state without going through on_progress.
    surface._apply_state(state)

    emitted: list[None] = []
    surface.cancel_requested.connect(lambda: emitted.append(None))
    surface._on_cancel_clicked()

    assert handle.cancel_calls == 0
    assert emitted == []
    assert surface.state() is state


def test_cancel_without_bound_handle_logs_and_does_nothing(
    surface: TaskProgressSurface,
) -> None:
    surface.on_progress(10.0)
    emitted: list[None] = []
    surface.cancel_requested.connect(lambda: emitted.append(None))
    surface._on_cancel_clicked()
    assert emitted == []
    assert surface.state() is TaskProgressState.RUNNING


# ---------------------------------------------------------------------------
# Terminal guards
# ---------------------------------------------------------------------------


def test_progress_after_terminal_is_ignored(surface: TaskProgressSurface) -> None:
    surface.on_progress(10.0)
    surface.on_result(object())
    assert surface.state() is TaskProgressState.COMPLETED
    surface.on_progress(80.0)
    assert surface.state() is TaskProgressState.COMPLETED
    assert surface._progress_bar.value() == 100


def test_result_after_cancel_is_ignored(surface: TaskProgressSurface) -> None:
    surface.on_progress(10.0)
    surface.on_cancel()
    assert surface.state() is TaskProgressState.CANCELLED
    surface.on_result(object())
    assert surface.state() is TaskProgressState.CANCELLED


def test_error_after_cancel_is_ignored(surface: TaskProgressSurface) -> None:
    surface.on_progress(10.0)
    surface.on_cancel()
    surface.on_error(RuntimeError("late"))
    assert surface.state() is TaskProgressState.CANCELLED


# ---------------------------------------------------------------------------
# Reset and dismiss
# ---------------------------------------------------------------------------


def test_reset_returns_to_idle(surface: TaskProgressSurface) -> None:
    surface.on_progress(10.0)
    surface.on_error(RuntimeError("boom"))
    surface.reset()
    assert surface.state() is TaskProgressState.IDLE
    assert surface._progress_bar.value() == 0
    assert surface._progress_bar.indeterminate is False
    assert surface._message_label.text() == ""
    assert surface._message_label.isHidden()
    assert surface._cancel_button.isHidden()
    assert surface._dismiss_button.isHidden()


def test_dismiss_emits_signal(surface: TaskProgressSurface, qtbot: Any) -> None:
    surface.on_progress(10.0)
    surface.on_result(object())
    with qtbot.waitSignal(surface.dismissed, timeout=1000):
        surface._dismiss_button.click()


def test_dismiss_is_noop_outside_terminal(surface: TaskProgressSurface) -> None:
    emitted: list[None] = []
    surface.dismissed.connect(lambda: emitted.append(None))
    surface._on_dismiss_clicked()
    assert emitted == []


# ---------------------------------------------------------------------------
# End-to-end with the real NoOpTaskManager
# ---------------------------------------------------------------------------


def test_full_flow_with_noop_task_manager(
    surface: TaskProgressSurface,
) -> None:
    manager = NoOpTaskManager()
    task = _FakeTask(result="done", progress_values=(0.0, 50.0, 100.0))
    handle = manager.dispatch(
        task,
        on_progress=surface.on_progress,
        on_result=surface.on_result,
        on_error=surface.on_error,
        on_cancel=surface.on_cancel,
    )
    assert handle.state is TaskState.COMPLETED
    assert surface.state() is TaskProgressState.COMPLETED


def test_full_flow_with_noop_task_manager_failure(
    surface: TaskProgressSurface,
) -> None:
    manager = NoOpTaskManager()
    task = _FakeTask(error=RuntimeError("nope"), progress_values=(10.0,))
    manager.dispatch(
        task,
        on_progress=surface.on_progress,
        on_result=surface.on_result,
        on_error=surface.on_error,
        on_cancel=surface.on_cancel,
    )
    assert surface.state() is TaskProgressState.FAILED
    assert "nope" in surface._message_label.text()


def test_full_flow_with_noop_task_manager_cancellation(
    surface: TaskProgressSurface,
) -> None:
    manager = NoOpTaskManager()
    task = _FakeTask(progress_values=(10.0,), cancel_after_progress=True)
    manager.dispatch(
        task,
        on_progress=surface.on_progress,
        on_result=surface.on_result,
        on_error=surface.on_error,
        on_cancel=surface.on_cancel,
    )
    assert surface.state() is TaskProgressState.CANCELLED
