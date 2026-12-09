"""Qt-backed handler for the developer Logs Monitor.

The handler is an additive ``logging.Handler``. It formats and buffers
records for the UI, while leaving file, console, and telemetry handlers
independent.
"""

from __future__ import annotations

import logging
import threading
import time
from collections import deque
from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

from PySide6.QtCore import QObject, Signal

LOG_BUFFER_CAPACITY = 5_000

TAB_ALL = "All Logs"
TAB_BOOT = "Boot"
TAB_HOME = "Home Page"
TAB_WORKSPACE = "Workspace"
TAB_AREAS = "Areas"
TAB_SCENE = "Scene"
TAB_PROJECT = "Project"
TAB_OBJECT_MANAGER = "Object Manager"
TAB_IMPORT = "Import"
TAB_TOMOGRAPHY = "Tomography"
TAB_VIEWS = "Views"
TAB_SEGMENTATION = "Segmentation"
TAB_GENERAL = "General"

TAB_NAMES: tuple[str, ...] = (
    TAB_ALL,
    TAB_GENERAL,
    TAB_BOOT,
    TAB_HOME,
    TAB_WORKSPACE,
    TAB_AREAS,
    TAB_SCENE,
    TAB_PROJECT,
    TAB_OBJECT_MANAGER,
    TAB_IMPORT,
    TAB_TOMOGRAPHY,
    TAB_VIEWS,
    TAB_SEGMENTATION,
)

# Workspace-wide records use the Workspace tab. Area-specific loggers
# always use the Areas tab, and area_snapshot redirects Workspace
# snapshots to the same tab.
TAB_ROUTES: tuple[tuple[str, str], ...] = (
    ("cranioz.__main__", TAB_BOOT),
    ("cranioz.config", TAB_BOOT),
    ("cranioz.ui.home", TAB_HOME),
    ("cranioz.ui.workspace.areas", TAB_AREAS),
    ("cranioz.ui.workspace", TAB_WORKSPACE),
    ("cranioz.application.scene", TAB_SCENE),
    ("cranioz.domain.scene", TAB_SCENE),
    ("cranioz.infrastructure.scene", TAB_SCENE),
    ("cranioz.application.project", TAB_PROJECT),
    ("cranioz.infrastructure.project", TAB_PROJECT),
    ("cranioz.application.object_manager", TAB_OBJECT_MANAGER),
    ("cranioz.editors.builtin.object_list", TAB_OBJECT_MANAGER),
    ("cranioz.application.importing", TAB_IMPORT),
    ("cranioz.infrastructure.imaging.dicom", TAB_IMPORT),
    ("cranioz.editors.builtin.tomography", TAB_TOMOGRAPHY),
    ("cranioz.editors.views", TAB_VIEWS),
    ("cranioz.infrastructure.visualization", TAB_TOMOGRAPHY),
    ("cranioz.modules.builtin.segmentation", TAB_SEGMENTATION),
)

_WORKSPACE_LOGGER_PREFIX = "cranioz.ui.workspace"
_AREAS_LOGGER_PREFIX = "cranioz.ui.workspace.areas"
_logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class LogEntry:
    """Immutable record displayed by the Logs Monitor."""

    sequence: int
    timestamp: str
    level: int
    logger_name: str
    tab: str
    message: str
    operation_id: str | None = None


@dataclass(frozen=True, slots=True)
class LogSnapshot:
    """Atomic point-in-time view of all tab buffers."""

    entries: Mapping[str, tuple[LogEntry, ...]]
    watermark: int


class QtLogHandler(QObject, logging.Handler):
    """Route logging records into bounded per-tab Qt-visible buffers."""

    record_logged = Signal(object)

    def __init__(
        self,
        *,
        capacity: int = LOG_BUFFER_CAPACITY,
        parent: QObject | None = None,
    ) -> None:
        if capacity <= 0:
            raise ValueError("capacity must be greater than zero")

        QObject.__init__(self, parent)
        logging.Handler.__init__(self, level=logging.DEBUG)

        self._capacity = capacity
        self._formatter = logging.Formatter("%(message)s")
        self._lock = threading.Lock()
        self._buffers: dict[str, deque[LogEntry]] = {
            tab: deque(maxlen=capacity) for tab in TAB_NAMES
        }
        self._sequence = 0
        self._area_snapshot_warned_loggers: set[str] = set()

    @property
    def capacity(self) -> int:
        return self._capacity

    def emit(self, record: logging.LogRecord) -> None:  # type: ignore[override]
        """Convert and deliver one record without affecting other handlers."""
        try:
            message = self._formatter.format(record)
            timestamp = time.strftime("%H:%M:%S", time.localtime(record.created))
            raw_operation_id = getattr(record, "operation_id", None)
            operation_id = str(raw_operation_id) if raw_operation_id is not None else None

            with self._lock:
                tab, inconsistent_logger = self._resolve_tab(record)
                self._sequence += 1
                entry = LogEntry(
                    sequence=self._sequence,
                    timestamp=timestamp,
                    level=record.levelno,
                    logger_name=record.name,
                    tab=tab,
                    message=message,
                    operation_id=operation_id,
                )
                self._buffers[tab].append(entry)
                self._buffers[TAB_ALL].append(entry)

            if inconsistent_logger is not None:
                _logger.warning(
                    "Ignoring area_snapshot=True from non-Workspace logger %s",
                    inconsistent_logger,
                )

            self.record_logged.emit(entry)
        except Exception:
            self.handleError(record)

    def snapshot(self) -> LogSnapshot:
        """Return every buffer and its sequence watermark atomically."""
        with self._lock:
            watermark = self._sequence
            entries = {tab: tuple(self._buffers[tab]) for tab in TAB_NAMES}
        return LogSnapshot(
            entries=MappingProxyType(entries),
            watermark=watermark,
        )

    def _resolve_tab(self, record: logging.LogRecord) -> tuple[str, str | None]:
        area_snapshot = bool(getattr(record, "area_snapshot", False))
        if area_snapshot and not _matches_prefix(record.name, _WORKSPACE_LOGGER_PREFIX):
            inconsistent_logger: str | None = None
            if record.name not in self._area_snapshot_warned_loggers:
                self._area_snapshot_warned_loggers.add(record.name)
                inconsistent_logger = record.name
            return TAB_GENERAL, inconsistent_logger

        if _matches_prefix(record.name, _AREAS_LOGGER_PREFIX):
            return TAB_AREAS, None

        if _matches_prefix(record.name, _WORKSPACE_LOGGER_PREFIX):
            return (TAB_AREAS if area_snapshot else TAB_WORKSPACE), None

        for prefix, tab in TAB_ROUTES:
            if _matches_prefix(record.name, prefix):
                return tab, None
        return TAB_GENERAL, None


def _matches_prefix(logger_name: str, prefix: str) -> bool:
    """Return whether a logger belongs to a namespace prefix."""
    return logger_name == prefix or logger_name.startswith(f"{prefix}.")
