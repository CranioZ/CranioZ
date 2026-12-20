"""Material Editor built-in Editor package."""

from cranioz.editors.builtin.material.editor import MaterialEditor
from cranioz.editors.builtin.material.presets_dialog import MaterialPresetsDialog
from cranioz.editors.builtin.material.widget import MaterialEditorWidget

__all__ = [
    "MaterialEditor",
    "MaterialEditorWidget",
    "MaterialPresetsDialog",
]
