"""Editor that lists the objects in the active Scene."""

from __future__ import annotations

import logging

from PySide6.QtWidgets import QWidget

from cranioz.editors.builtin.object_list.widget import ObjectListWidget
from cranioz.editors.core.editor.base_editor import Editor
from cranioz.editors.core.editor.editor_context import EditorContext
from cranioz.editors.core.editor.editor_metadata import OBJECT_LIST_EDITOR_ID

_logger = logging.getLogger(__name__)


class ObjectListEditor(Editor):
    """Left-area editor for browsing Scene membership."""

    def __init__(
        self,
        editor_id: str = OBJECT_LIST_EDITOR_ID,
        title: str = "Objects",
    ) -> None:
        super().__init__(editor_id=editor_id, title=title)
        self._context: EditorContext | None = None
        self._content: ObjectListWidget | None = None

    def initialize(self, context: EditorContext) -> None:
        self._context = context
        _logger.info("Object Manager editor initialized: editor_id=%s", self.editor_id)

    def content_widget(self) -> QWidget:
        if self._content is None:
            context = self._context
            if context is None:
                raise RuntimeError(
                    "ObjectListEditor.initialize() must be called before content_widget()"
                )
            self._content = ObjectListWidget(
                scene_query=context.scene_query,
                domain_object_store=context.domain_object_store,
                translation_service=context.translation_service,
                icon_provider=context.icon_provider,
                theme_service=context.theme_service,
                command_dispatcher=context.command_dispatcher,
            )
        return self._content

    def activate(self) -> None:
        _logger.info("Object Manager editor activated: editor_id=%s", self.editor_id)
        self.refresh_scene()

    def refresh_scene(self) -> None:
        if self._content is not None:
            self._content.refresh()

    def dispose(self) -> None:
        _logger.info("Object Manager editor disposed: editor_id=%s", self.editor_id)
        if self._content is not None:
            self._content.setParent(None)
            self._content.deleteLater()
            self._content = None
        self._context = None
