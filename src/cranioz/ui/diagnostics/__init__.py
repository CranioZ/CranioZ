"""Developer diagnostics surfaces and adapters."""

from cranioz.ui.diagnostics.logs_dialog import LogsDialog
from cranioz.ui.diagnostics.qt_log_handler import (
    LOG_BUFFER_CAPACITY,
    TAB_NAMES,
    TAB_ROUTES,
    LogEntry,
    LogSnapshot,
    QtLogHandler,
)

__all__ = [
    "LOG_BUFFER_CAPACITY",
    "TAB_NAMES",
    "TAB_ROUTES",
    "LogEntry",
    "LogSnapshot",
    "LogsDialog",
    "QtLogHandler",
]
