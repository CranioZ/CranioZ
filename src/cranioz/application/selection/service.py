"""Workspace-scoped object selection service.

Owns the selected object id for a workspace. Editors and the Object
Manager read/write selection through this service; the Scene never
knows about selection (see ``scene.py`` docstring).
"""

from __future__ import annotations

import logging

from PySide6.QtCore import QObject, Signal

_logger = logging.getLogger(__name__)


class WorkspaceSelectionService(QObject):
    """Per-workspace object selection state.

    Structurally satisfies ``SelectionServicePort`` (no inheritance to
    avoid QObject/Protocol metaclass conflict). Emits
    ``selection_changed`` whenever the selected object id changes.
    All setters are idempotent: setting the same id twice does not
    re-emit.
    """

    selection_changed = Signal(object)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._selected_object_id: str | None = None

    # ----- SelectionServicePort (structural) ------------------------

    @property
    def selected_object_id(self) -> str | None:
        """Return the currently selected object id, or ``None``."""
        return self._selected_object_id

    def set_selected_object_id(self, object_id: str | None) -> None:
        """Set the selected object id.

        Emits ``selection_changed`` only if the id actually changes.
        """
        if object_id == self._selected_object_id:
            return
        self._selected_object_id = object_id
        _logger.debug("Selection changed: object_id=%s", object_id)
        self.selection_changed.emit(object_id)

    def clear_selection(self) -> None:
        """Clear the selection (equivalent to ``set_selected_object_id(None)``)."""
        self.set_selected_object_id(None)
