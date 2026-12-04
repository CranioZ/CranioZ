"""Integration tests for the Area plus-to-AddEditorDialog flow."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime

import pytest
from PySide6.QtWidgets import QDialog, QMessageBox, QPushButton
from pytestqt.qtbot import QtBot
from tests.fixtures.editors.test_editor import DummyEditor

import cranioz.ui.workspace.workspace as workspace_module
from cranioz.application.project.context import ProjectContext
from cranioz.domain.patient.enums.patient_sex import PatientSex
from cranioz.domain.patient.patient_summary import PatientSummary
from cranioz.domain.patient.value_objects.patient_id import PatientId
from cranioz.domain.project.project_id import ProjectId
from cranioz.domain.project.project_metadata import ProjectMetadata
from cranioz.domain.project.project_status import ProjectStatus
from cranioz.editors.core.editor.editor_catalog import EditorCatalog
from cranioz.editors.core.editor.editor_registry import EditorRegistry
from cranioz.ui.dialogs.workspace import EditorSelectionRequest
from cranioz.ui.icons.provider import IconProvider
from cranioz.ui.theme.service import ThemeService
from cranioz.ui.tools.registry.tool_registry import ToolRegistry
from cranioz.ui.workspace.areas.area import Area
from cranioz.ui.workspace.areas.area_widget import AreaWidget
from cranioz.ui.workspace.areas.editor_layout_spec import EditorLayoutSpec
from cranioz.ui.workspace.areas.placement import Placement
from cranioz.ui.workspace.specs.area_spec import AreaSpec
from cranioz.ui.workspace.specs.module_ui_spec import ModuleUISpec
from cranioz.ui.workspace.workspace import Workspace


@dataclass(frozen=True)
class _DialogOutcome:
    result: QDialog.DialogCode
    editor_id: str | None = None
    before_result: Callable[[Area], None] | None = None


class _FakeAddEditorDialog:
    """Deterministic dialog result for Workspace integration tests."""

    def __init__(
        self,
        target_area: Area,
        *,
        items: tuple,
        icon_provider: IconProvider,
        notice: str | None,
        parent: AreaWidget,
    ) -> None:
        self.target_area = target_area
        self.items = items
        self.icon_provider = icon_provider
        self.notice = notice
        self.parent = parent
        self.outcome: _DialogOutcome | None = None
        self._request: EditorSelectionRequest | None = None

    def exec(self) -> QDialog.DialogCode:
        outcome = self.outcome
        if outcome is None:
            raise AssertionError("dialog outcome was not configured")
        if outcome.before_result is not None:
            outcome.before_result(self.target_area)
        if outcome.result is QDialog.DialogCode.Accepted and outcome.editor_id is not None:
            self._request = EditorSelectionRequest(
                area_id=self.target_area.area_id,
                editor_id=outcome.editor_id,
            )
        return outcome.result

    def request(self) -> EditorSelectionRequest | None:
        return self._request


@pytest.fixture
def project_context() -> ProjectContext:
    project_id = ProjectId("p-add-editor")
    return ProjectContext(
        project_id=project_id,
        metadata=ProjectMetadata(
            project_id=project_id,
            project_name="Add Editor Integration",
            patient_id="pat-add-editor",
            patient_display_name="Integration Patient",
            clinical_procedure="orthognathic",
            status=ProjectStatus.ACTIVE,
            created_at=datetime(2026, 12, 3, 12, 0, tzinfo=UTC),
            updated_at=datetime(2026, 12, 3, 12, 0, tzinfo=UTC),
            last_opened_at=None,
            schema_version=1,
        ),
        patient_summary=PatientSummary(
            patient_id=PatientId("pat-add-editor"),
            display_name="Integration Patient",
            birth_date=None,
            sex=PatientSex.FEMALE,
        ),
    )


@pytest.fixture
def registry() -> EditorRegistry:
    editor_registry = EditorRegistry()
    editor_registry.register("editor.initial", DummyEditor)
    editor_registry.register("editor.extra", DummyEditor)
    editor_registry.register("editor.central_only", DummyEditor)
    return editor_registry


@pytest.fixture
def catalog(registry: EditorRegistry) -> EditorCatalog:
    return EditorCatalog(
        registry,
        compatibility={
            "editor.central_only": frozenset({Placement.CENTRAL}),
        },
        categories={
            "editor.initial": "Initial",
            "editor.extra": "Shared",
            "editor.central_only": "Central",
        },
        titles={
            "editor.initial": "Initial Editor",
            "editor.extra": "Extra Editor",
            "editor.central_only": "Central Editor",
        },
    )


@pytest.fixture
def make_workspace(  # noqa: PLR0917
    qtbot: QtBot,
    registry: EditorRegistry,
    catalog: EditorCatalog,
    project_context: ProjectContext,
    tool_registry: ToolRegistry,
    theme_service: ThemeService,
    icon_provider: IconProvider,
) -> Callable[[Placement], Workspace]:
    def factory(placement: Placement = Placement.CENTRAL) -> Workspace:
        workspace = Workspace(
            editor_registry=registry,
            editor_catalog=catalog,
            tool_registry=tool_registry,
            theme_service=theme_service,
            icon_provider=icon_provider,
            project_context=project_context,
        )
        qtbot.addWidget(workspace)
        areas = [
            AreaSpec(
                area_id="area.central",
                title="Central",
                placement=Placement.CENTRAL,
                editor_layout=EditorLayoutSpec.leaf("editor.initial"),
            )
        ]
        if placement is not Placement.CENTRAL:
            areas.append(
                AreaSpec(
                    area_id=f"area.{placement.value}",
                    title=placement.value.title(),
                    placement=placement,
                    editor_layout=EditorLayoutSpec.leaf("editor.initial"),
                )
            )
        workspace.load_spec(
            ModuleUISpec(
                areas=tuple(areas),
            )
        )
        return workspace

    return factory


def _install_dialog_script(
    monkeypatch: pytest.MonkeyPatch,
    *outcomes: _DialogOutcome,
) -> list[_FakeAddEditorDialog]:
    instances: list[_FakeAddEditorDialog] = []
    pending = list(outcomes)

    def factory(*args: object, **kwargs: object) -> _FakeAddEditorDialog:
        if not pending:
            raise AssertionError("unexpected AddEditorDialog instance")
        dialog = _FakeAddEditorDialog(*args, **kwargs)  # type: ignore[arg-type]
        dialog.outcome = pending.pop(0)
        instances.append(dialog)
        return dialog

    monkeypatch.setattr(workspace_module, "AddEditorDialog", factory)
    return instances


def _click_add(workspace: Workspace, placement: Placement = Placement.CENTRAL) -> None:
    area = next(area for area in workspace.areas() if area.placement is placement)
    widget = workspace._layout_renderer.cached_area_widget(area.area_id)
    assert widget is not None
    add_button = widget.findChild(QPushButton, "editor_stack.add")
    assert add_button is not None
    add_button.click()


def test_plus_attaches_selected_editor_and_initializes_context(
    make_workspace: Callable[[Placement], Workspace],
    monkeypatch: pytest.MonkeyPatch,
    icon_provider: IconProvider,
    tool_registry: ToolRegistry,
) -> None:
    workspace = make_workspace()
    dialogs = _install_dialog_script(
        monkeypatch,
        _DialogOutcome(QDialog.DialogCode.Accepted, "editor.extra"),
    )

    _click_add(workspace)

    area = workspace.areas()[0]
    assert [editor.editor_id for editor in area.editors()] == [
        "editor.initial",
        "editor.extra",
    ]
    assert len(dialogs) == 1
    assert dialogs[0].parent is workspace._layout_renderer.cached_area_widget(area.area_id)
    assert [item.editor_id for item in dialogs[0].items] == [
        "editor.extra",
        "editor.central_only",
    ]
    extra = area.get_editor("editor.extra")
    assert isinstance(extra, DummyEditor)
    assert extra.title == "Extra Editor"
    assert extra._context is not None
    assert extra._context.icon_provider is icon_provider
    assert extra._context.tool_registry is tool_registry


def test_cancel_leaves_area_unchanged(
    make_workspace: Callable[[Placement], Workspace],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    workspace = make_workspace()
    dialogs = _install_dialog_script(
        monkeypatch,
        _DialogOutcome(QDialog.DialogCode.Rejected),
    )

    _click_add(workspace)

    assert len(dialogs) == 1
    assert [editor.editor_id for editor in workspace.areas()[0].editors()] == ["editor.initial"]


@pytest.mark.parametrize("placement", list(Placement))
def test_all_area_placements_use_the_same_parameterized_dialog(
    make_workspace: Callable[[Placement], Workspace],
    monkeypatch: pytest.MonkeyPatch,
    placement: Placement,
) -> None:
    workspace = make_workspace(placement)
    dialogs = _install_dialog_script(
        monkeypatch,
        _DialogOutcome(QDialog.DialogCode.Accepted, "editor.extra"),
    )

    _click_add(workspace, placement)

    assert len(dialogs) == 1
    assert dialogs[0].target_area.placement is placement
    expected_candidates = {"editor.extra"}
    if placement is Placement.CENTRAL:
        expected_candidates.add("editor.central_only")
    assert {item.editor_id for item in dialogs[0].items} == expected_candidates
    target_area = next(area for area in workspace.areas() if area.placement is placement)
    assert target_area.contains("editor.extra")


def test_stale_selection_is_rejected_and_dialog_reopens_with_refresh_notice(
    make_workspace: Callable[[Placement], Workspace],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    workspace = make_workspace()

    def attach_extra_while_dialog_is_open(area: Area) -> None:
        area.add_editor(DummyEditor(editor_id="editor.extra"))

    dialogs = _install_dialog_script(
        monkeypatch,
        _DialogOutcome(
            QDialog.DialogCode.Accepted,
            "editor.extra",
            attach_extra_while_dialog_is_open,
        ),
        _DialogOutcome(QDialog.DialogCode.Rejected),
    )
    translated_message = "A Area foi atualizada; os editores foram recarregados."

    def translate(key: str, source_text: str, **params: object) -> str:
        del params
        if key == "workspace.add_editor.notice":
            return translated_message
        if key == "workspace.add_editor.stale.title":
            return "Area atualizada"
        return source_text

    information_calls: list[tuple[str, str]] = []

    def information(
        parent: object, title: str, text: str, *args: object
    ) -> QMessageBox.StandardButton:
        del parent, args
        information_calls.append((title, text))
        return QMessageBox.StandardButton.Ok

    monkeypatch.setattr(workspace_module, "tr", translate)
    monkeypatch.setattr(QMessageBox, "information", information)

    _click_add(workspace)

    area = workspace.areas()[0]
    assert [editor.editor_id for editor in area.editors()].count("editor.extra") == 1
    assert len(dialogs) == 2
    assert information_calls == [("Area atualizada", translated_message)]
    assert dialogs[0].notice is None
    assert dialogs[1].notice == translated_message
    assert [item.editor_id for item in dialogs[1].items] == ["editor.central_only"]
