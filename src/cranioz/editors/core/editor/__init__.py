"""Editor contracts, registry, and catalog."""

from cranioz.editors.core.editor.base_editor import Editor
from cranioz.editors.core.editor.editor_catalog import (
    DEFAULT_EDITOR_CATEGORY,
    EditorCatalog,
    EditorDescriptor,
)
from cranioz.editors.core.editor.editor_context import EditorContext
from cranioz.editors.core.editor.editor_registry import EditorRegistry
from cranioz.editors.core.editor.placeholder_editor import (
    PLACEHOLDER_EDITOR_ID,
    PlaceholderEditor,
)

__all__ = [
    "DEFAULT_EDITOR_CATEGORY",
    "PLACEHOLDER_EDITOR_ID",
    "Editor",
    "EditorCatalog",
    "EditorContext",
    "EditorDescriptor",
    "EditorRegistry",
    "PlaceholderEditor",
]
