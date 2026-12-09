"""Editor that lists the objects in the active Scene."""

from __future__ import annotations

import logging
from collections.abc import Callable

from PySide6.QtCore import QEvent, QObject, Qt, Signal
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QDialog, QLabel, QTreeWidget, QWidget

from cranioz.editors.builtin.object_list.widget import ObjectListWidget
from cranioz.editors.core.editor.base_editor import Editor
from cranioz.editors.core.editor.editor_context import EditorContext
from cranioz.editors.core.editor.editor_metadata import OBJECT_LIST_EDITOR_ID
from cranioz.ui.dialogs.system.import_objects_dialog import ImportObjectsDialog
from cranioz.ui.widgets.advanced.task_progress_surface import TaskProgressSurface

_logger = logging.getLogger(__name__)


class _ObjectListEditorSignals(QObject):
    """Qt signal carrier for ObjectListEditor."""

    import_completed = Signal()


class _EmptyAreaDoubleClickFilter(QObject):
    """Toggle Editor expansion only for double-clicks on empty space."""

    def __init__(
        self,
        *,
        content: QWidget,
        tree: QTreeWidget,
        empty_state: QLabel,
        callback: Callable[[], None],
    ) -> None:
        super().__init__(content)
        self._content = content
        self._tree = tree
        self._viewport = tree.viewport()
        self._empty_state = empty_state
        self._callback = callback

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # noqa: N802
        if (
            event.type() != QEvent.Type.MouseButtonDblClick
            or not isinstance(event, QMouseEvent)
            or event.button() != Qt.MouseButton.LeftButton
        ):
            return False

        position = event.position().toPoint()
        if watched is self._viewport:
            if self._tree.itemAt(position) is not None:
                return False
        elif watched is self._content:
            child = self._content.childAt(position)
            if child is not None and child is not self._empty_state:
                return False
        elif watched is not self._empty_state:
            return False

        self._callback()
        event.accept()
        return True


class ObjectListEditor(Editor):
    """Left-area editor for browsing Scene membership."""

    def __init__(
        self,
        editor_id: str = OBJECT_LIST_EDITOR_ID,
        title: str = "Objects",
    ) -> None:
        super().__init__(editor_id=editor_id, title=title)
        self._object_list_signals = _ObjectListEditorSignals()
        self.import_completed = self._object_list_signals.import_completed
        self._context: EditorContext | None = None
        self._content: ObjectListWidget | None = None
        self._progress_surface: TaskProgressSurface | None = None
        self._empty_area_double_click_filter: _EmptyAreaDoubleClickFilter | None = None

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
            self._content.import_requested.connect(self._on_import_requested)
            self._install_empty_area_double_click_filter(self._content)
        return self._content

    def activate(self) -> None:
        _logger.info("Object Manager editor activated: editor_id=%s", self.editor_id)
        self.refresh_scene()

    def refresh_scene(self) -> None:
        if self._content is not None:
            self._content.refresh()

    def dispose(self) -> None:
        _logger.info("Object Manager editor disposed: editor_id=%s", self.editor_id)
        self._dismiss_progress_surface()
        if self._content is not None:
            self._content.setParent(None)
            self._content.deleteLater()
            self._content = None
        self._empty_area_double_click_filter = None
        self._context = None

    def _install_empty_area_double_click_filter(self, content: ObjectListWidget) -> None:
        empty_state = content.findChild(QLabel, "object_list.empty")
        if empty_state is None:
            _logger.warning("Object Manager empty-state widget was not materialized")
            return

        event_filter = _EmptyAreaDoubleClickFilter(
            content=content,
            tree=content.tree_widget(),
            empty_state=empty_state,
            callback=self._request_expansion_toggle,
        )
        content.installEventFilter(event_filter)
        content.tree_widget().viewport().installEventFilter(event_filter)
        empty_state.installEventFilter(event_filter)
        self._empty_area_double_click_filter = event_filter

    def _request_expansion_toggle(self) -> None:
        self.toggle_expansion_requested.emit(self.editor_id)

    # ----- Import flow ----------------------------------------------

    def _on_import_requested(self) -> None:
        """Open the Unified Import Window and submit the resulting request."""
        context = self._context
        content = self._content
        if context is None or content is None:
            return
        if context.import_service is None:
            _logger.warning("Object Manager cannot import: EditorContext has no import_service")
            return
        if context.import_registry is None or context.project_id is None:
            _logger.warning(
                "Object Manager cannot import: EditorContext is missing "
                "import_registry or project_id"
            )
            return

        dialog = ImportObjectsDialog(
            project_id=context.project_id,
            registry=context.import_registry,
            translation_service=context.translation_service,
            icon_provider=context.icon_provider,
            parent=content,
        )
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        request = dialog.request()
        if request is None:
            return

        surface = self._ensure_progress_surface(content)
        surface.reset()
        surface.show()

        handle = context.import_service.submit(
            request,
            on_progress=surface.on_progress,
            on_result=self._on_import_result,
            on_error=self._on_import_error,
            on_cancel=self._on_import_cancelled,
        )
        surface.bind(handle)

    def _ensure_progress_surface(self, parent: QWidget) -> TaskProgressSurface:
        surface = self._progress_surface
        if surface is not None:
            return surface
        surface = TaskProgressSurface(parent=parent)
        self._progress_surface = surface
        return surface

    def _on_import_result(self, result: object) -> None:
        surface = self._progress_surface
        if surface is not None:
            surface.on_result(result)
            self._dismiss_progress_surface()
        if self._content is not None:
            self._content.refresh()
        _logger.info("Object Manager import completed; Scene reconciled")
        self.import_completed.emit()

    def _on_import_error(self, error: BaseException) -> None:
        surface = self._progress_surface
        if surface is not None:
            surface.on_error(error)

    def _on_import_cancelled(self) -> None:
        surface = self._progress_surface
        if surface is not None:
            surface.on_cancel()

    def _dismiss_progress_surface(self) -> None:
        surface = self._progress_surface
        if surface is None:
            return
        self._progress_surface = None
        surface.deleteLater()
