"""Testes para o painel de fonte de dados."""

from __future__ import annotations

from pathlib import Path

import pytest
from PySide6.QtWidgets import QFileDialog

from cranioz.application.importing.contracts import (
    GeometricType,
    HandlerId,
    ImportOrigin,
    SourceStructure,
    SubcategoryId,
)
from cranioz.application.importing.definitions.model import ImportSubcategoryDefinition
from cranioz.ui.dialogs.import_objects.import_source_panel import ImportSourcePanel


def _make_def(
    structure: SourceStructure, accepted_formats: tuple[str, ...] = ("stl",)
) -> ImportSubcategoryDefinition:
    return ImportSubcategoryDefinition(
        id=SubcategoryId("test_sub"),
        label="Test Sub",
        enabled=True,
        handler=HandlerId("test.handler"),
        geometric_type=GeometricType.MESH,
        accepted_formats=accepted_formats,
        source_structure=structure,
        source_types=("file",),
    )


def test_initial_state_is_empty(qtbot) -> None:
    panel = ImportSourcePanel()
    qtbot.addWidget(panel)
    # Verifica se o texto de estado vazio está visível (ou o widget está oculto).
    # Dependendo do layout do teste, o _empty_label pode estar visível.
    assert panel._definition is None


def test_file_structure_shows_pick_file_button(qtbot) -> None:
    panel = ImportSourcePanel()
    qtbot.addWidget(panel)
    panel.set_definition(_make_def(SourceStructure.FILE))
    label = panel._pick_button.text().lower()
    assert "arquivo" in label or "file" in label
    assert panel._pick_button.isEnabled() is True


def test_directory_structure_shows_pick_dir_button(qtbot) -> None:
    panel = ImportSourcePanel()
    qtbot.addWidget(panel)
    panel.set_definition(_make_def(SourceStructure.DIRECTORY))
    label = panel._pick_button.text().lower()
    assert "pasta" in label or "folder" in label


def test_compound_structure_is_disabled(qtbot) -> None:
    panel = ImportSourcePanel()
    qtbot.addWidget(panel)
    panel.set_definition(_make_def(SourceStructure.COMPOUND))
    assert panel._pick_button.isEnabled() is False


def test_picking_single_file_emits_source(
    qtbot, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    panel = ImportSourcePanel()
    qtbot.addWidget(panel)
    panel.set_definition(_make_def(SourceStructure.FILE))

    emitted = []
    panel.source_changed.connect(emitted.append)

    stl_file = tmp_path / "test.stl"

    # Mock QFileDialog.getOpenFileName
    monkeypatch.setattr(
        QFileDialog,
        "getOpenFileName",
        lambda *args, **kwargs: (str(stl_file), "STL (*.stl)"),
    )

    panel._pick_button.click()

    assert len(emitted) == 1
    source = emitted[-1]
    assert source is not None
    assert source.origin == ImportOrigin.FROM_FILE
    assert source.structure == SourceStructure.FILE
    assert source.paths == (stl_file,)
    assert "test.stl" in panel._selection_label.text()


def test_picking_multiple_files_emits_source(
    qtbot, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    panel = ImportSourcePanel()
    qtbot.addWidget(panel)
    panel.set_definition(_make_def(SourceStructure.FILES))

    emitted = []
    panel.source_changed.connect(emitted.append)

    file_a = tmp_path / "a.stl"
    file_b = tmp_path / "b.stl"

    monkeypatch.setattr(
        QFileDialog,
        "getOpenFileNames",
        lambda *args, **kwargs: ([str(file_a), str(file_b)], "STL (*.stl)"),
    )

    panel._pick_button.click()

    assert len(emitted) == 1
    source = emitted[-1]
    assert source is not None
    assert source.structure == SourceStructure.FILES
    assert source.paths == (file_a, file_b)
    selection_text = panel._selection_label.text()
    assert "2 arquivo(s)" in selection_text or "2 file(s)" in selection_text
