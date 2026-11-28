"""Unit tests for flow-to-workspace module projection."""

from __future__ import annotations

from cranioz.application.flows.definition import FlowDefinition, FlowStep
from cranioz.ui.workspace.areas.placement import Placement
from cranioz.ui.workspace.module_controller import workspace_modules_from_flow
from cranioz.ui.workspace.specs.area_spec import AreaSpec
from cranioz.ui.workspace.specs.editor_layout_spec import EditorLayoutSpec
from cranioz.ui.workspace.specs.module_ui_spec import ModuleUISpec
from cranioz.ui.workspace.workspace_spec import PLACEHOLDER_EDITOR_ID


def test_workspace_modules_from_flow_preserves_order_and_deduplicates() -> None:
    flow = FlowDefinition(
        flow_id="test_flow",
        name_key="flows.test",
        version=1,
        steps=(
            FlowStep("a1", "steps.a1", "a"),
            FlowStep("b1", "steps.b1", "b"),
            FlowStep("a2", "steps.a2", "a"),
        ),
    )
    spec = ModuleUISpec(
        areas=(
            AreaSpec(
                area_id="area.central",
                title="A",
                placement=Placement.CENTRAL,
                editor_layout=EditorLayoutSpec.leaf(PLACEHOLDER_EDITOR_ID),
            ),
        )
    )

    modules = workspace_modules_from_flow(
        flow,
        {"a": spec},
        translate=lambda key, fallback: key,
    )

    assert tuple(module.module_id for module in modules) == ("a", "b")
    assert modules[0].available is True
    assert modules[1].available is False
    assert modules[0].label == "steps.a1"
