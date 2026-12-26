from cranioz.editors.core.editor.editor_metadata import MATERIAL_EDITOR_ID
from cranioz.ui.workspace.areas.placement import Placement
from cranioz.ui.workspace.workspace_spec import DEFAULT


def test_default_workspace_loads_material_editor_in_right_area() -> None:
    right_area = next(area for area in DEFAULT.areas if area.placement is Placement.RIGHT)

    assert right_area.editor_layout.editor_id == MATERIAL_EDITOR_ID
