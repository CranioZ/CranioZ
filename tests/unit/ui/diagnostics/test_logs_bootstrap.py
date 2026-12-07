"""Bootstrap lifecycle tests for the diagnostic logging handler."""

from __future__ import annotations

import logging

import yaml

from cranioz.__main__ import _DEFAULT_LOGGING_CONFIG, _shutdown_qt_log_handler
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


def test_default_logging_allows_application_debug_records_in_the_monitor() -> None:
    config = yaml.safe_load(_DEFAULT_LOGGING_CONFIG.read_text(encoding="utf-8"))

    assert config["loggers"]["cranioz"]["level"] == "DEBUG"
    assert config["loggers"]["cranioz"]["propagate"] is True
    assert config["handlers"]["console"]["level"] == "INFO"


def test_application_debug_record_reaches_the_root_monitor_handler() -> None:
    handler = QtLogHandler()
    root_logger = logging.getLogger()
    cranioz_logger = logging.getLogger("cranioz")
    component_logger = logging.getLogger("cranioz.test.downloads")
    previous_level = cranioz_logger.level
    previous_component_level = component_logger.level
    root_logger.addHandler(handler)
    cranioz_logger.setLevel(logging.DEBUG)
    component_logger.setLevel(logging.NOTSET)
    try:
        component_logger.debug("component debug record")
    finally:
        component_logger.setLevel(previous_component_level)
        cranioz_logger.setLevel(previous_level)
        root_logger.removeHandler(handler)

    messages = [
        entry.message
        for entries in handler.snapshot().entries.values()
        for entry in entries
    ]
    assert "component debug record" in messages
    handler.close()
