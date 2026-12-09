"""Tests for QtLogHandler routing, formatting, and buffering."""

from __future__ import annotations

import logging
import re
import sys
from concurrent.futures import ThreadPoolExecutor

import pytest

from cranioz.ui.diagnostics.qt_log_handler import (
    TAB_ALL,
    TAB_AREAS,
    TAB_BOOT,
    TAB_GENERAL,
    TAB_HOME,
    TAB_IMPORT,
    TAB_NAMES,
    TAB_OBJECT_MANAGER,
    TAB_PROJECT,
    TAB_SCENE,
    TAB_SEGMENTATION,
    TAB_TOMOGRAPHY,
    TAB_VIEWS,
    TAB_WORKSPACE,
    QtLogHandler,
)


def _record(
    logger_name: str,
    *,
    level: int = logging.INFO,
    message: str = "message",
    operation_id: str | None = None,
    area_snapshot: bool = False,
) -> logging.LogRecord:
    record = logging.LogRecord(
        name=logger_name,
        level=level,
        pathname=__file__,
        lineno=1,
        msg=message,
        args=(),
        exc_info=None,
    )
    if operation_id is not None:
        record.operation_id = operation_id  # type: ignore[attr-defined]
    if area_snapshot:
        record.area_snapshot = True  # type: ignore[attr-defined]
    return record


@pytest.mark.parametrize(
    ("logger_name", "expected_tab"),
    [
        ("cranioz.__main__", TAB_BOOT),
        ("cranioz.config.loader", TAB_BOOT),
        ("cranioz.ui.home.home_page", TAB_HOME),
        ("cranioz.ui.workspace.workspace", TAB_WORKSPACE),
        ("cranioz.ui.workspace.areas.area_editor_controller", TAB_AREAS),
        ("cranioz.application.scene.handlers", TAB_SCENE),
        ("cranioz.domain.scene.scene", TAB_SCENE),
        ("cranioz.infrastructure.scene.filesystem_scene_provider", TAB_SCENE),
        ("cranioz.application.project.manager", TAB_PROJECT),
        ("cranioz.infrastructure.project.filesystem_project_repository", TAB_PROJECT),
        ("cranioz.application.object_manager.service", TAB_OBJECT_MANAGER),
        ("cranioz.editors.builtin.object_list.widget", TAB_OBJECT_MANAGER),
        ("cranioz.application.importing.registry", TAB_IMPORT),
        ("cranioz.infrastructure.imaging.dicom.dicom_series_reader", TAB_IMPORT),
        ("cranioz.editors.builtin.tomography.editor", TAB_TOMOGRAPHY),
        ("cranioz.editors.views.mpr_viewer.view", TAB_VIEWS),
        ("cranioz.editors.views.viewport_3d.view", TAB_VIEWS),
        ("cranioz.modules.builtin.segmentation.module", TAB_SEGMENTATION),
        ("cranioz.unknown", TAB_GENERAL),
    ],
)
def test_logger_prefixes_route_to_expected_tab(
    logger_name: str,
    expected_tab: str,
) -> None:
    handler = QtLogHandler()

    handler.handle(_record(logger_name))

    entry = handler.snapshot().entries[expected_tab][-1]
    assert entry.tab == expected_tab


def test_routing_respects_logger_prefix_boundaries() -> None:
    handler = QtLogHandler()

    handler.handle(_record("cranioz.ui.homepage"))

    assert handler.snapshot().entries[TAB_GENERAL]
    assert not handler.snapshot().entries[TAB_HOME]


def test_workspace_area_snapshot_routes_to_areas() -> None:
    handler = QtLogHandler()

    handler.handle(
        _record(
            "cranioz.ui.workspace.workspace",
            area_snapshot=True,
        )
    )

    assert handler.snapshot().entries[TAB_AREAS]
    assert not handler.snapshot().entries[TAB_WORKSPACE]


def test_all_logs_buffer_contains_every_record_in_sequence_order() -> None:
    handler = QtLogHandler()

    handler.handle(_record("cranioz.__main__", message="boot"))
    handler.handle(_record("cranioz.application.project.manager", message="project"))
    handler.handle(_record("cranioz.unknown", message="general"))

    entries = handler.snapshot().entries[TAB_ALL]
    assert [entry.message for entry in entries] == ["boot", "project", "general"]
    assert [entry.tab for entry in entries] == [TAB_BOOT, TAB_PROJECT, TAB_GENERAL]


def test_inconsistent_area_snapshot_warns_once_per_logger(
    caplog: pytest.LogCaptureFixture,
) -> None:
    handler = QtLogHandler()
    caplog.set_level(
        logging.WARNING,
        logger="cranioz.ui.diagnostics.qt_log_handler",
    )

    handler.handle(_record("cranioz.application.scene.handlers", area_snapshot=True))
    handler.handle(_record("cranioz.application.scene.handlers", area_snapshot=True))
    handler.handle(_record("cranioz.domain.scene.scene", area_snapshot=True))

    assert len(handler.snapshot().entries[TAB_GENERAL]) == 3
    warnings = [record for record in caplog.records if record.levelno == logging.WARNING]
    assert len(warnings) == 2
    assert "cranioz.application.scene.handlers" in warnings[0].getMessage()
    assert "cranioz.domain.scene.scene" in warnings[1].getMessage()


def test_entry_preserves_timestamp_level_and_operation_id() -> None:
    handler = QtLogHandler()

    handler.handle(
        _record(
            "cranioz.application.importing.registry",
            level=logging.WARNING,
            message="first line\nsecond line",
            operation_id="op-42",
        )
    )

    entry = handler.snapshot().entries[TAB_IMPORT][0]
    assert re.fullmatch(r"\d{2}:\d{2}:\d{2}", entry.timestamp)
    assert entry.level == logging.WARNING
    assert entry.message == "first line\nsecond line"
    assert entry.operation_id == "op-42"


def test_formatter_preserves_exception_traceback() -> None:
    handler = QtLogHandler()
    try:
        raise ValueError("diagnostic failure")
    except ValueError:
        record = _record("cranioz.application.project.manager", level=logging.ERROR)
        record.exc_info = sys.exc_info()

    handler.handle(record)

    message = handler.snapshot().entries[TAB_PROJECT][0].message
    assert "Traceback (most recent call last)" in message
    assert "ValueError: diagnostic failure" in message


def test_buffer_overflow_discards_oldest_records() -> None:
    handler = QtLogHandler(capacity=3)

    for sequence in range(5):
        handler.handle(_record("cranioz.application.project.manager", message=str(sequence)))

    entries = handler.snapshot().entries[TAB_PROJECT]
    assert [entry.message for entry in entries] == ["2", "3", "4"]
    assert [entry.sequence for entry in entries] == [3, 4, 5]
    assert [entry.message for entry in handler.snapshot().entries[TAB_ALL]] == [
        "2",
        "3",
        "4",
    ]


def test_snapshot_contains_every_tab_and_sequence_watermark() -> None:
    handler = QtLogHandler()

    handler.handle(_record("cranioz.__main__"))
    handler.handle(_record("cranioz.unknown"))
    snapshot = handler.snapshot()

    assert tuple(snapshot.entries) == TAB_NAMES
    assert snapshot.watermark == 2


def test_concurrent_records_have_unique_monotonic_sequences() -> None:
    handler = QtLogHandler(capacity=1_000)

    def emit(index: int) -> None:
        handler.handle(_record("cranioz.application.project.manager", message=str(index)))

    with ThreadPoolExecutor(max_workers=4) as executor:
        tuple(executor.map(emit, range(1_000)))

    snapshot = handler.snapshot()
    sequences = [
        entry.sequence
        for tab, entries in snapshot.entries.items()
        if tab != TAB_ALL
        for entry in entries
    ]
    assert snapshot.watermark == 1_000
    assert sorted(sequences) == list(range(1, 1_001))
    assert [entry.sequence for entry in snapshot.entries[TAB_ALL]] == list(range(1, 1_001))
