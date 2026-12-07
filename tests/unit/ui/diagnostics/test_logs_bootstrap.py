"""Bootstrap lifecycle tests for the diagnostic logging handler."""

from __future__ import annotations

import logging

from cranioz.__main__ import _shutdown_qt_log_handler
from cranioz.ui.diagnostics.qt_log_handler import QtLogHandler


class _TaskManagerProbe:
    def __init__(self, handler: QtLogHandler) -> None:
        self._handler = handler
        self.handler_was_attached: bool | None = None

    def shutdown(self) -> None:
        self.handler_was_attached = self._handler in logging.getLogger().handlers


def test_shutdown_detaches_handler_before_task_manager_shutdown() -> None:
    handler = QtLogHandler()
    root_logger = logging.getLogger()
    root_logger.addHandler(handler)
    task_manager = _TaskManagerProbe(handler)

    _shutdown_qt_log_handler(handler, task_manager)  # type: ignore[arg-type]

    assert task_manager.handler_was_attached is False
    assert handler not in root_logger.handlers
