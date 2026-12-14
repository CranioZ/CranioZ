"""Application contracts for the per-workspace selection model.

Selection is an Application/UI concern (see ``scene.py`` docstring).
The ``SelectionServicePort`` protocol defines the API that editors and
the Object Manager use to read/write the selected object within a
workspace. ``WorkspaceSelectionService`` satisfies it structurally.
"""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class SelectionServicePort(Protocol):
    """Per-workspace object selection state.

    Owned by the UI/Workspace layer, not by the Scene. Editors that
    present Scene data (TomographyEditor, Viewport3DEditor) read the
    selected object id from this service to decide which Volume or Mesh
    is "active" for visualization purposes.
    """

    @property
    def selected_object_id(self) -> str | None: ...

    def set_selected_object_id(self, object_id: str | None) -> None: ...

    def clear_selection(self) -> None: ...

    # Emitted when the selection changes (carries the new object_id or
    # None). Typed as Any because PySide6 Signal is not a standard
    # Python attribute.
    selection_changed: Any
