"""Unit tests for ObjectListEditor's import orchestration."""

from __future__ import annotations

import logging
from pathlib import Path
from unittest.mock import MagicMock

from PySide6.QtWidgets import QDialog

from cranioz.application.importing.contracts import (
    CategoryId,
    ImportContext,
    ImportedObject,
    ImportMetadata,
    ImportOptions,
    ImportOrigin,
    ImportRequest,
    ImportResult,
    ImportSource,
    ObjectId,
    ProjectId,
    SourceStructure,
    SubcategoryId,
)
from cranioz.application.importing.errors import ImportSourceError
from cranioz.application.importing.registry import ImportRegistry
from cranioz.domain.scene.object_classification import ObjectClassification
from cranioz.editors.builtin.object_list.editor import ObjectListEditor
from cranioz.editors.core.editor.editor_context import EditorContext

# ----- Helpers -------------------------------------------------------


class _FakeTaskHandle:
    def __init__(self) -> None:
        self.cancelled = False

    def cancel(self) -> None:
        self.cancelled = True


class _FakeImportService:
    def __init__(self) -> None:
        self.requests: list[ImportRequest] = []
        self.callbacks: dict[str, object] = {}
        self.handle = _FakeTaskHandle()

    def submit(self, request, *, on_progress=None, on_result=None, on_error=None, on_cancel=None):
        self.requests.append(request)
        self.callbacks = {
            "on_progress": on_progress,
            "on_result": on_result,
            "on_error": on_error,
            "on_cancel": on_cancel,
        }
        return self.handle


def _make_request(source_path: Path) -> ImportRequest:
    return ImportRequest(
        context=ImportContext(
            project_id=ProjectId("project-1"),
            category=CategoryId("scans"),
            subcategory=SubcategoryId("arches"),
        ),
        source=ImportSource(
            origin=ImportOrigin.FROM_FILE,
            structure=SourceStructure.FILE,
            paths=(source_path,),
        ),
        options=ImportOptions(),
    )


def _make_result(source_path: Path) -> ImportResult:
    imported_object = ImportedObject(
        object_id=ObjectId("obj-1"),
        geometric_type="mesh",  # type: ignore[arg-type]
        classification=ObjectClassification(category="scans", subcategory="arches"),
        metadata=ImportMetadata(
            source_name=source_path.name,
            source_format="stl",
            source_reference=str(source_path),
            imported_at=__import__("datetime").datetime.now(__import__("datetime").UTC),
        ),
    )
    return ImportResult(
        imported_objects=(imported_object,),
    )


def _make_context(
    *,
    import_service: object | None = None,
    import_registry: ImportRegistry | None = None,
    project_id: ProjectId | None = None,
) -> EditorContext:
    return EditorContext(
        editor_id="editor.object_list",
        import_service=import_service,  # type: ignore[arg-type]
        import_registry=import_registry,
        project_id=project_id,
        translation_service=None,
        theme_service=None,
        icon_provider=None,
        domain_object_store=MagicMock(),
        scene_query=MagicMock(),
        command_dispatcher=None,
    )


def _start_import_flow(editor: ObjectListEditor, monkeypatch, qtbot, tmp_path: Path) -> None:
    """Open the mocked import dialog as accepted so _progress_surface is created."""
    source_path = tmp_path / "arch.stl"
    request = _make_request(source_path)

    dialog_instance = MagicMock()
    dialog_instance.exec.return_value = QDialog.DialogCode.Accepted
    dialog_instance.request.return_value = request

    monkeypatch.setattr(
        "cranioz.editors.builtin.object_list.editor.ImportObjectsDialog",
        lambda *args, **kwargs: dialog_instance,
    )

    content = editor.content_widget()
    qtbot.addWidget(content)
    content.import_requested.emit()


# ----- Tests ---------------------------------------------------------


def test_import_requested_opens_dialog_and_submits_request(monkeypatch, qtbot, tmp_path: Path):
    editor = ObjectListEditor()
    service = _FakeImportService()
    registry = MagicMock(spec=ImportRegistry)
    source_path = tmp_path / "arch.stl"
    request = _make_request(source_path)

    dialog_instance = MagicMock()
    dialog_instance.exec.return_value = QDialog.DialogCode.Accepted
    dialog_instance.request.return_value = request

    def _fake_dialog_factory(*args, **kwargs):
        return dialog_instance

    monkeypatch.setattr(
        "cranioz.editors.builtin.object_list.editor.ImportObjectsDialog",
        _fake_dialog_factory,
    )

    editor.initialize(
        _make_context(
            import_service=service,
            import_registry=registry,
            project_id=ProjectId("project-1"),
        )
    )
    content = editor.content_widget()
    qtbot.addWidget(content)

    content.import_requested.emit()

    assert dialog_instance.exec.called
    assert service.requests == [request]
    assert callable(service.callbacks["on_result"])
    assert callable(service.callbacks["on_error"])
    assert callable(service.callbacks["on_cancel"])


def test_import_cancelled_dialog_does_not_submit(monkeypatch):
    editor = ObjectListEditor()
    service = _FakeImportService()
    registry = MagicMock(spec=ImportRegistry)

    dialog_instance = MagicMock()
    dialog_instance.exec.return_value = QDialog.DialogCode.Rejected

    monkeypatch.setattr(
        "cranioz.editors.builtin.object_list.editor.ImportObjectsDialog",
        lambda *a, **kw: dialog_instance,
    )

    editor.initialize(
        _make_context(
            import_service=service,
            import_registry=registry,
            project_id=ProjectId("project-1"),
        )
    )
    editor.content_widget().import_requested.emit()

    assert service.requests == []


def test_import_result_refreshes_and_emits_import_completed(monkeypatch, qtbot, tmp_path: Path):
    editor = ObjectListEditor()
    service = _FakeImportService()
    registry = MagicMock(spec=ImportRegistry)

    editor.initialize(
        _make_context(
            import_service=service,
            import_registry=registry,
            project_id=ProjectId("project-1"),
        )
    )
    _start_import_flow(editor, monkeypatch, qtbot, tmp_path)

    refresh_spy = MagicMock()
    editor._content.refresh = refresh_spy  # type: ignore[union-attr]

    completed_events: list[None] = []
    editor.import_completed.connect(lambda: completed_events.append(None))

    editor._on_import_result(_make_result(tmp_path / "arch.stl"))

    assert completed_events == [None]
    refresh_spy.assert_called_once()
    assert editor._progress_surface is None


def test_import_error_marks_surface_failed(monkeypatch, qtbot, tmp_path: Path):
    editor = ObjectListEditor()
    service = _FakeImportService()
    registry = MagicMock(spec=ImportRegistry)

    editor.initialize(
        _make_context(
            import_service=service,
            import_registry=registry,
            project_id=ProjectId("project-1"),
        )
    )
    _start_import_flow(editor, monkeypatch, qtbot, tmp_path)

    editor._on_import_error(ImportSourceError("missing file"))

    assert editor._progress_surface is not None
    assert editor._progress_surface.state().value == "failed"


def test_import_cancelled_marks_surface_cancelled(monkeypatch, qtbot, tmp_path: Path):
    editor = ObjectListEditor()
    service = _FakeImportService()
    registry = MagicMock(spec=ImportRegistry)

    editor.initialize(
        _make_context(
            import_service=service,
            import_registry=registry,
            project_id=ProjectId("project-1"),
        )
    )
    _start_import_flow(editor, monkeypatch, qtbot, tmp_path)

    editor._on_import_cancelled()

    assert editor._progress_surface is not None
    assert editor._progress_surface.state().value == "cancelled"


def test_import_requested_without_service_is_noop(caplog, qtbot):
    editor = ObjectListEditor()
    registry = MagicMock(spec=ImportRegistry)

    editor.initialize(_make_context(import_service=None, import_registry=registry, project_id=None))
    with caplog.at_level(logging.WARNING):
        editor.content_widget().import_requested.emit()

    assert any("import_service" in rec.message for rec in caplog.records)


def test_progress_surface_is_overlay_over_object_list(monkeypatch, qtbot, tmp_path: Path):
    """The progress surface should be an in-place overlay over the Object List,
    not a floating top-level window."""
    editor = ObjectListEditor()
    service = _FakeImportService()
    registry = MagicMock(spec=ImportRegistry)

    editor.initialize(
        _make_context(
            import_service=service,
            import_registry=registry,
            project_id=ProjectId("project-1"),
        )
    )
    content = editor.content_widget()
    qtbot.addWidget(content)
    content.show()
    qtbot.waitExposed(content)

    _start_import_flow(editor, monkeypatch, qtbot, tmp_path)

    surface = editor._progress_surface
    assert surface is not None
    assert surface.parent() is content
    assert surface.isVisible()
    assert surface.size() == content.size()

    # Resizing the content should resize the overlay accordingly.
    content.resize(800, 600)
    qtbot.waitUntil(lambda: surface.size() == content.size())
    assert surface.size() == content.size()
