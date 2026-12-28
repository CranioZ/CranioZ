"""Tests for the origin selector."""

from __future__ import annotations

from cranioz.application.importing.contracts import ImportOrigin
from cranioz.ui.dialogs.import_objects.import_origin_selector import ImportOriginSelector


def test_populates_origins(qtbot) -> None:
    combo = ImportOriginSelector()
    qtbot.addWidget(combo)

    assert combo.count() > 0
    assert combo.itemData(0) == ImportOrigin.FROM_FILE


def test_from_project_disabled_if_exists(qtbot) -> None:
    combo = ImportOriginSelector()
    qtbot.addWidget(combo)

    # If FROM_PROJECT is in the Enum, it must be disabled.
    for i in range(combo.count()):
        if combo.itemData(i) != ImportOrigin.FROM_FILE:
            assert not combo.model().item(i).isEnabled()


def test_selection_emits_correct_signal(qtbot) -> None:
    combo = ImportOriginSelector()
    qtbot.addWidget(combo)

    emitted = []
    combo.origin_selected.connect(emitted.append)

    combo.setCurrentIndex(0)
    assert emitted[-1] == ImportOrigin.FROM_FILE


def test_reset_clears_selection(qtbot) -> None:
    combo = ImportOriginSelector()
    qtbot.addWidget(combo)

    emitted = []
    combo.origin_selected.connect(emitted.append)

    combo.setCurrentIndex(0)
    combo.reset()
    assert emitted[-1] is None
