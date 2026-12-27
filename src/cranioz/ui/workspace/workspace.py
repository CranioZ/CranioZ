"""Workspace.

The Workspace is the runtime environment where clinical work happens.
It is the composition of Areas — containers that host Editors — and
Overlays — floating layers over regions.

Responsibilities:

- Materialize a ModuleUISpec as Areas, QSplitters, and Editor widgets.
- Manage the AreaManager, the LayoutRenderer, and the OverlayManager.
- Own the shared TopOverlay (ADR-0005).
- Own the runtime visibility state of the toggleable Areas
  (WorkspaceLayoutState). The state is runtime-only and is not
  persisted (ADR-0010 is Phase 5).
- Apply the visibility state to the rendered AreaWidgets and to the
  Region computation used by the OverlayManager. A hidden Area does
  not contribute to the Region bounds (see
  ``LayoutRenderer.compute_region_bounds``).
- Hide Left, Right and Bottom after each ``load_spec``. The prototype
  shows only the Central Area on first load; lateral Areas become
  visible when the user toggles them from the Top Bar. This default
  will be replaced by the WorkflowEngine in Phase 5.
- Receive and forward the TaskManager, TelemetrySink, CommandDispatcher,
  SceneQuery, EventSubscription, TranslationService, and IconProvider
  to the Editors it hosts (ADR-0011, ADR-0012, ADR-0007, ADR-0013,
  Sprint B, Sprint F).
- Receive and forward the ImportRegistry and the ImportServicePort
  so that Editors (notably the Object Manager) can open the Unified
  Import Window and submit an ``ImportRequest`` without depending on
  the concrete ``ImportApplicationService`` (import_objects.md §17.1).
- Apply the default percentage-based sizes to the splitters (Block
  5.5). Left = 20%, Right = 25%, Bottom = 20%, Central = fill. The
  Central Area never drops below the Top Bar's dynamic minimum
  (``TopOverlay.minimum_width()``). Persistence of the user's
  custom sizes is Phase 4.5 (ADR-0010).

Sprint H adds support for the Editor Layout Tree. The LayoutBuilder
must propagate the `EditorLayoutSpec` from the `AreaSpec` to the
`Area` so the `AreaLayoutRenderer` can materialize it.

Non-responsibilities:

- Persistence of layout state (Bloco 11 / ADR-0010).
- Drag-and-drop, floating Areas, multi-monitor (Bloco 14).
- Top Bar content: populated by the MainWindow (ADR-0006).
- Steps Panel: a second shared Overlay, added with the Flow system.
- Module lifecycle: owned by the Application layer (modules.md v10 §11).
- Deciding which Areas exist. The ModuleUISpec decides; the Workspace
  materializes what the spec declares. An Area declared in the spec
  hosts at least one Editor (the placeholder or a real one), so the
  concept of an "empty Area" does not exist at this level.

Block 5.5 fix (layout architecture):

- A single QTimer (``_layout_update_timer``) with a 50 ms debounce
  coalesces multiple layout requests (load_spec, set_area_visible,
  resizeEvent, showEvent, Top Bar content change) into a single
  ``_apply_default_splitter_sizes`` call. This avoids O(N) work on
  every ``resizeEvent`` during a window drag and prevents the
  "flash" of overlays repositioning with stale Bounds.
- ``_is_applying_sizes`` guards against reentrancy: ``setSizes()``
  emits ``splitterMoved``, which the renderer forwards to
  ``_reposition_overlays``; without the guard, a resize could
  cascade into another resize.
- ``_apply_default_splitter_sizes`` reads ``self._root_widget``
  width/height (the widget actually being split), not the top-level
  window, so the 20% / 25% / 20% ratios are relative to the
  available layout space, not to the OS window frame.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QResizeEvent, QShowEvent
from PySide6.QtWidgets import QDialog, QMessageBox, QSizePolicy, QSplitter, QVBoxLayout, QWidget

from cranioz.application.importing.contracts import (
    ImportServicePort,
)
from cranioz.application.importing.contracts import (
    ProjectId as ImportProjectId,
)
from cranioz.application.importing.registry import ImportRegistry
from cranioz.application.project.context import ProjectContext
from cranioz.application.selection.contracts import SelectionServicePort
from cranioz.application.selection.service import WorkspaceSelectionService
from cranioz.editors.core.editor.base_editor import Editor
from cranioz.editors.core.editor.editor_catalog import EditorCatalog
from cranioz.editors.core.editor.editor_context import EditorContext
from cranioz.editors.core.editor.editor_metadata import (
    MATERIAL_EDITOR_ID,
    OBJECT_PROPERTIES_EDITOR_ID,
)
from cranioz.editors.core.editor.editor_registry import EditorRegistry
from cranioz.infrastructure.i18n import tr
from cranioz.ui.dialogs.workspace import AddEditorDialog
from cranioz.ui.icons.provider import IconProvider
from cranioz.ui.theme.service import ThemeService
from cranioz.ui.tools.registry.tool_registry import ToolRegistry
from cranioz.ui.workspace.areas.area import Area
from cranioz.ui.workspace.areas.area_editor_controller import (
    AreaEditorController,
    AreaEditorControllerError,
)
from cranioz.ui.workspace.areas.area_manager import AreaManager
from cranioz.ui.workspace.areas.area_widget import AreaWidget
from cranioz.ui.workspace.areas.editor_layout_spec import SplitDirection
from cranioz.ui.workspace.areas.editor_stack import EditorStack
from cranioz.ui.workspace.areas.placement import Placement
from cranioz.ui.workspace.layout.layout_builder import BuildResult, LayoutBuilder
from cranioz.ui.workspace.layout.layout_renderer import LayoutRenderer
from cranioz.ui.workspace.layout.layout_state import WorkspaceLayoutState
from cranioz.ui.workspace.overlays.overlay_manager import OverlayManager
from cranioz.ui.workspace.overlays.region import Bounds, Region
from cranioz.ui.workspace.overlays.top_overlay import TopOverlay
from cranioz.ui.workspace.specs.module_ui_spec import ModuleUISpec

if TYPE_CHECKING:
    from cranioz.application.commands.dispatcher import CommandDispatcher
    from cranioz.application.events.base import EventSubscription
    from cranioz.application.material.contracts import MaterialApplicationService
    from cranioz.application.scene.scene_query import SceneQuery
    from cranioz.application.tasks.base import TaskManager
    from cranioz.application.telemetry.base import TelemetrySink
    from cranioz.domain.scene.domain_object_store import DomainObjectStore
    from cranioz.editors.views.viewport_3d.view import Viewport3DView  # Moved here to fix PLC0415
    from cranioz.infrastructure.i18n.translation_service import TranslationService

_logger = logging.getLogger(__name__)

_ADD_EDITOR_STALE_TITLE_KEY = "workspace.add_editor.stale.title"
_ADD_EDITOR_STALE_TITLE = "Area updated"
_ADD_EDITOR_STALE_MESSAGE_KEY = "workspace.add_editor.notice"
_ADD_EDITOR_STALE_MESSAGE = (
    "The Area changed while this dialog was open. The available editors were refreshed."
)
_ADD_EDITOR_FAILED_TITLE_KEY = "workspace.add_editor.failed.title"
_ADD_EDITOR_FAILED_TITLE = "Could not add editor"
_ADD_EDITOR_FAILED_MESSAGE_KEY = "workspace.add_editor.failed.message"
_ADD_EDITOR_FAILED_MESSAGE = "The selected editor could not be added to the Area."


class WorkspaceError(RuntimeError):
    """Raised when the Workspace is used in an invalid state."""


class Workspace(QWidget):
    """The Workspace facade."""

    _LEFT_RATIO: float = 0.23
    _RIGHT_RATIO: float = 0.23
    _BOTTOM_RATIO: float = 0.23
    _LAYOUT_DEBOUNCE_MS: int = 50

    def __init__(
        self,
        *,
        project_context: ProjectContext,
        command_dispatcher: CommandDispatcher | None = None,
        scene_query: SceneQuery | None = None,
        domain_object_store: DomainObjectStore | None = None,
        event_subscription: EventSubscription | None = None,
        task_manager: TaskManager | None = None,
        telemetry: TelemetrySink | None = None,
        editor_registry: EditorRegistry,
        editor_catalog: EditorCatalog,
        tool_registry: ToolRegistry,
        theme_service: ThemeService,
        icon_provider: IconProvider,
        translation_service: TranslationService | None = None,
        editor_context_extras: dict[str, Any] | None = None,
        import_registry: ImportRegistry | None = None,
        import_service: ImportServicePort | None = None,
        material_service: MaterialApplicationService | None = None,
        selection_service: SelectionServicePort | None = None,
        debug_colors: bool = False,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("workspace")
        if project_context is None:
            raise WorkspaceError(
                "Workspace requires a ProjectContext; it exists only "
                "within an opened project (ADR-0006)."
            )
        if editor_catalog is None:
            raise WorkspaceError("Workspace requires an EditorCatalog.")

        self._project_context = project_context
        self._command_dispatcher = command_dispatcher
        self._scene_query = scene_query
        self._domain_object_store = domain_object_store
        self._event_subscription = event_subscription
        self._task_manager = task_manager
        self._telemetry = telemetry

        self._editor_registry = editor_registry
        self._editor_catalog = editor_catalog
        self._tool_registry = tool_registry
        self._theme_service = theme_service
        self._icon_provider = icon_provider
        self._translation_service = translation_service
        self._editor_context_extras = dict(editor_context_extras or {})
        self._import_registry = import_registry
        self._import_service = import_service
        self._material_service = material_service
        self._selection_service = selection_service or WorkspaceSelectionService()
        self._debug_colors = debug_colors

        self._init_layout_and_overlays()

    def _init_layout_and_overlays(self) -> None:
        """Initialize layout engine, debounce timer, and workspace overlays."""
        self._layout_builder = LayoutBuilder(self._editor_registry, self._editor_catalog)
        self._layout_renderer = LayoutRenderer(
            self._tool_registry,
            self._theme_service,
            icon_provider=self._icon_provider,
            debug_colors=self._debug_colors,
            on_splitter_moved=self._reposition_overlays,
        )
        self._overlay_manager = OverlayManager()
        self._top_overlay = TopOverlay(parent=self)
        self._layout_state = WorkspaceLayoutState()
        self._build_result: BuildResult | None = None
        self._root_widget: QWidget | None = None
        self._maximized_stack: EditorStack | None = None

        self._layout_update_timer = QTimer(self)
        self._layout_update_timer.setSingleShot(True)
        self._layout_update_timer.setInterval(self._LAYOUT_DEBOUNCE_MS)
        self._layout_update_timer.timeout.connect(self._apply_default_splitter_sizes)
        self._is_applying_sizes: bool = False
        self._layout_snapshot_sequence = 0

        self._root_layout = QVBoxLayout(self)
        self._root_layout.setContentsMargins(0, 0, 0, 0)
        self._root_layout.setSpacing(0)

        self._overlay_manager.register(self._top_overlay)
        self._top_overlay.widget().setParent(self)

        self._maximized_editor_overlay = QWidget(self)
        self._maximized_editor_overlay.setObjectName("workspace.maximized_editor_overlay")
        self._maximized_editor_layout = QVBoxLayout(self._maximized_editor_overlay)
        self._maximized_editor_layout.setContentsMargins(0, 0, 0, 0)
        self._maximized_editor_layout.setSpacing(0)
        self._maximized_editor_overlay.hide()

        if self._debug_colors:
            self.setStyleSheet("QWidget#workspace { background-color: #ffffff; }")
            self._top_overlay.widget().setStyleSheet(
                "QFrame#top_overlay { background-color: #fadbd8; border: 1px solid #e74c3c; }"
            )

    # ----- Public API -----------------------------------------------
    @property
    def project_context(self) -> ProjectContext:
        return self._project_context

    def task_manager(self) -> TaskManager | None:
        return self._task_manager

    def telemetry(self) -> TelemetrySink | None:
        return self._telemetry

    def selection_service(self) -> SelectionServicePort:
        """Return the workspace-scoped selection service."""
        return self._selection_service

    def load_spec(self, spec: ModuleUISpec) -> None:
        """Materialize a ModuleUISpec atomically."""
        new_result = self._layout_builder.build(
            spec,
            context_extras=self._editor_context_extras,
            shared_context={
                "task_manager": self._task_manager,
                "telemetry": self._telemetry,
                "command_dispatcher": self._command_dispatcher,
                "scene_query": self._scene_query,
                "domain_object_store": self._domain_object_store,
                "event_subscription": self._event_subscription,
                "translation_service": self._translation_service,
                "theme_service": self._theme_service,
                "icon_provider": self._icon_provider,
                "tool_registry": self._tool_registry,
                "import_registry": self._import_registry,
                "import_service": self._import_service,
                "material_service": self._material_service,
                "selection_service": self._selection_service,
                "project_id": ImportProjectId(self._project_context.project_id.value),
            },
        )

        if self._build_result is not None:
            self.clear()

        new_root = self._layout_renderer.render(new_result.tree)

        self._build_result = new_result
        self._root_widget = new_root
        self._root_layout.addWidget(new_root)

        # Phase 4B: Wire attach/detach handlers to AreaWidgets
        self._wire_area_editors(new_result)

        self._hide_lateral_areas_by_default()

    def clear(self) -> None:
        """Tear down the current composition."""
        self._dismiss_maximized_editor()

        if self._build_result is not None:
            for area in self._build_result.areas:
                for editor in area.editors():
                    try:
                        editor.dispose()
                    except Exception:
                        _logger.exception("Editor.dispose() failed for %r", editor.editor_id)

        if self._root_widget is not None:
            self._root_layout.removeWidget(self._root_widget)
            self._root_widget.setParent(None)
            self._root_widget.deleteLater()
            self._root_widget = None

        self._layout_renderer.clear_cache()
        self._build_result = None

    def areas(self) -> tuple[Area, ...]:
        if self._build_result is None:
            return ()
        return self._build_result.areas

    def area_manager(self) -> AreaManager | None:
        if self._build_result is None:
            return None
        return self._build_result.area_manager

    def overlay_manager(self) -> OverlayManager:
        return self._overlay_manager

    def top_overlay(self) -> TopOverlay:
        return self._top_overlay

    def find_viewport_3d(self) -> Viewport3DView | None:
        """Return the first Viewport3DView hosted by an Editor."""
        if self._build_result is None:
            return None

        from cranioz.editors.views.viewport_3d.view import Viewport3DView  # noqa: PLC0415

        for area in self._build_result.areas:
            for editor in area.editors():
                for view in editor.views():
                    if isinstance(view, Viewport3DView):
                        return view
        return None

    # ----- Area visibility ------------------------------------------
    def layout_state(self) -> WorkspaceLayoutState:
        return self._layout_state

    def area_widget(self, area_id: str) -> AreaWidget | None:
        """Return the Qt widget materializing the given Area, if any.

        Useful for callers that need to interact with a specific
        AreaWidget (for example, to install event filters) without
        reaching into the LayoutRenderer directly.
        """
        return self._layout_renderer.cached_area_widget(area_id)

    def set_area_visible(self, placement: Placement, visible: bool) -> None:
        self._layout_state.set_visible(placement, visible)
        if self._build_result is None:
            return
        for area in self._build_result.areas:
            if area.placement is not placement:
                continue
            if visible:
                area.show()
            else:
                area.hide()
            widget = self._layout_renderer.cached_area_widget(area.area_id)
            if widget is not None:
                widget.setVisible(visible)
        self._apply_default_splitter_sizes()
        self._reposition_overlays()

    def reload_volume(self) -> None:
        """Ask every hosted Editor to re-resolve its volume."""
        if self._build_result is None:
            return
        for area in self._build_result.areas:
            for editor in area.editors():
                reload = getattr(editor, "reload_volume", None)
                if callable(reload):
                    try:
                        reload()
                    except Exception:
                        _logger.exception(
                            "Editor.reload_volume() failed for %r",
                            editor.editor_id,
                        )
        self.refresh_scene_editors()

    def refresh_scene_editors(self) -> None:
        """Ask Editors that present Scene data to refresh their content."""
        if self._build_result is None:
            return
        for area in self._build_result.areas:
            for editor in area.editors():
                refresh = getattr(editor, "refresh_scene", None)
                if callable(refresh):
                    try:
                        refresh()
                    except Exception:
                        _logger.exception(
                            "Editor.refresh_scene() failed for %r",
                            editor.editor_id,
                        )

    def is_loaded(self) -> bool:
        return self._build_result is not None

    # ----- Qt events ------------------------------------------------
    def resizeEvent(self, event: QResizeEvent) -> None:  # noqa: N802
        super().resizeEvent(event)
        self._schedule_layout_update()
        if self._maximized_stack is not None:
            self._position_maximized_editor()

    def showEvent(self, event: QShowEvent) -> None:  # noqa: N802
        super().showEvent(event)
        self._schedule_layout_update()

    # ----- Internals ------------------------------------------------
    def _wire_area_editors(self, result: BuildResult) -> None:
        """Connect AreaWidget signals to AreaEditorController."""
        controller = result.area_editor_controller
        if controller is None:
            return

        for area in result.areas:
            widget = self._layout_renderer.cached_area_widget(area.area_id)
            if widget is None:
                continue

            def make_attach_handler(
                area: Area,
                ctrl: AreaEditorController,
                w: AreaWidget,
            ) -> Callable[[str], None]:
                def handler(_area_id: str) -> None:
                    self._request_editor_for_area(area, ctrl, w)

                return handler

            def make_detach_handler(
                area: Area,
                ctrl: AreaEditorController,
                w: AreaWidget,
            ) -> Callable[[str, str], None]:
                def handler(_aid: str, eid: str) -> None:
                    removed = ctrl.detach(eid, area.area_id)
                    if removed is not None:
                        available = tuple(
                            editor
                            for editor in ctrl.available_editors()
                            if editor.editor_id != removed.editor_id
                        )
                        ctrl.set_available((removed, *available))
                        self._sync_area_editor_layout(area, w)

                return handler

            def make_expand_handler(
                area: Area,
                w: AreaWidget,
            ) -> Callable[[str, str | None], None]:
                def handler(_aid: str, _eid: str | None) -> None:
                    # The AreaLayoutRenderer already updated
                    # Area.maximized_editor_id before calling this handler.
                    self._sync_area_editor_layout(area, w)

                return handler

            def make_split_handler(
                area: Area,
                w: AreaWidget,
            ) -> Callable[[str, str, SplitDirection], None]:
                def handler(_area_id: str, editor_id: str, direction: SplitDirection) -> None:
                    self._split_area_editor(area, w, editor_id, direction)

                return handler

            widget.set_attach_handler(
                make_attach_handler(area, controller, widget),
            )
            widget.set_detach_handler(
                make_detach_handler(area, controller, widget),
            )
            widget.set_expand_handler(make_expand_handler(area, widget))
            widget.set_split_handler(make_split_handler(area, widget))

            # Connect the Editors' signals (when present) to the
            # Workspace-level handlers and Scene-wide refresh.
            for editor in area.editors():
                self._connect_editor_signals(editor)

    def _connect_editor_signals(self, editor: Editor) -> None:
        self._connect_editor_import_completed(editor)
        self._connect_editor_signal(
            editor,
            "edit_material_requested",
            self._on_edit_material_requested,
        )
        self._connect_editor_signal(
            editor,
            "material_editor_requested",
            self._on_material_editor_requested,
        )
        self._connect_editor_signal(
            editor,
            "object_properties_editor_requested",
            self._on_object_properties_editor_requested,
        )

    @staticmethod
    def _connect_editor_signal(
        editor: Editor,
        name: str,
        handler: Callable[[str], None],
    ) -> None:
        try:
            signal = getattr(editor, name, None)
        except SystemError:
            signal = None
        if signal is not None and hasattr(signal, "connect"):
            signal.connect(handler)

    def _connect_editor_import_completed(self, editor: Editor) -> None:
        """Connect an Editor's ``import_completed`` signal to the Scene refresh.

        Used for Editors present at ``load_spec`` time and for Editors added
        dynamically afterwards (e.g. via ``AddEditorDialog``), so every
        Scene-driven Editor reconciles after an import regardless of when it
        was attached to the Workspace.
        """
        try:
            import_completed = getattr(editor, "import_completed", None)
        except SystemError:
            # ``import_completed`` declared as a class-level ``Signal`` on a
            # non-QObject Editor (or not bound to this instance); nothing to
            # connect. Editors that expose the signal bind it as an instance
            # attribute (see ``ObjectListEditor``).
            import_completed = None
        if import_completed is not None and hasattr(import_completed, "connect"):
            import_completed.connect(self.refresh_scene_editors)

        try:
            scene_changed = getattr(editor, "scene_changed", None)
        except SystemError:
            scene_changed = None
        if scene_changed is not None and hasattr(scene_changed, "connect"):
            scene_changed.connect(self.refresh_scene_editors)

    def _on_edit_material_requested(self, material_id: str) -> None:
        """Open/focus the Material Editor and select the given material.

        Handles the ``edit_material_requested`` signal emitted by the
        Object Properties Editor (Slice 4B.4.9-B2).
        """
        if not material_id:
            return
        material_editor = self._focus_hosted_editor(MATERIAL_EDITOR_ID)
        if material_editor is None:
            return
        self._select_material_definition(material_editor, material_id)

    def _on_material_editor_requested(self, object_id: str) -> None:
        """Open/focus the Material Editor for an object from the Object List."""
        if not object_id:
            return
        material_editor = self._focus_hosted_editor(MATERIAL_EDITOR_ID)
        if material_editor is None:
            return
        material_id = self._assigned_material_id(object_id)
        if material_id is not None:
            self._select_material_definition(material_editor, material_id)

    def _on_object_properties_editor_requested(self, object_id: str) -> None:
        """Open/focus the Object Properties Editor for an object."""
        if not object_id:
            return
        editor = self._focus_hosted_editor(OBJECT_PROPERTIES_EDITOR_ID)
        if editor is None:
            return
        self._selection_service.set_selected_object_id(object_id)
        refresh = getattr(editor, "refresh_scene", None)
        if callable(refresh):
            try:
                refresh()
            except Exception:
                _logger.exception("Failed to refresh Object Properties editor")

    def _assigned_material_id(self, object_id: str) -> str | None:
        service = self._material_service
        if service is None:
            return None
        try:
            assignment = service.get_assignment(object_id)
        except Exception:
            _logger.exception("Failed to resolve material assignment for %s", object_id)
            return None
        material_id = assignment.material_id if assignment is not None else None
        if isinstance(material_id, str) and material_id:
            return material_id
        return None

    @staticmethod
    def _select_material_definition(material_editor: Editor, material_id: str) -> None:
        select_material = getattr(material_editor, "select_material", None)
        if select_material is None:
            return
        try:
            select_material(material_id)
        except Exception:
            _logger.exception("Failed to select material %s in Material Editor", material_id)

    def _focus_hosted_editor(self, editor_id: str) -> Editor | None:
        """Ensure an Editor is hosted, show its Area, and activate it."""
        result = self._ensure_editor_hosted(editor_id)
        if result is None:
            return None
        editor, area = result
        self.set_area_visible(area.placement, True)
        try:
            area.set_active_editor(editor.editor_id)
        except Exception:
            _logger.exception(
                "Failed to activate editor %r in area %r",
                editor.editor_id,
                area.area_id,
            )
            return None
        widget = self._layout_renderer.cached_area_widget(area.area_id)
        if widget is not None:
            self._sync_area_editor_layout(area, widget)
        else:
            try:
                editor.activate()
            except Exception:
                _logger.exception("Editor.activate() failed for %r", editor.editor_id)
        return editor

    def _ensure_editor_hosted(self, editor_id: str) -> tuple[Editor, Area] | None:
        build_result = self._build_result
        if build_result is None:
            return None
        for area in build_result.areas:
            editor = area.get_editor(editor_id)
            if editor is not None:
                return editor, area
        target_area = self._choose_area_for_editor(editor_id)
        controller = build_result.area_editor_controller
        if target_area is None or controller is None:
            _logger.warning("Cannot load editor %r: no compatible Area or controller", editor_id)
            return None
        editor_instance = self._load_editor_into_area(editor_id, target_area, controller)
        if editor_instance is None:
            return None
        return editor_instance, target_area

    def _load_editor_into_area(
        self,
        editor_id: str,
        target_area: Area,
        controller: AreaEditorController,
    ) -> Editor | None:
        try:
            descriptor = self._editor_catalog.descriptor(editor_id)
        except KeyError:
            _logger.warning("Editor %r is not registered", editor_id)
            return None
        editor_instance: Editor | None = None
        try:
            editor_instance = controller.attach_by_id(
                editor_id,
                target_area.area_id,
                title=descriptor.title,
            )
            editor_instance.initialize(self._editor_context_for(editor_instance.editor_id))
            self._connect_editor_signals(editor_instance)
        except Exception:
            _logger.exception(
                "Failed to load Editor %r into Area %r",
                editor_id,
                target_area.area_id,
            )
            if editor_instance is not None:
                removed = controller.detach(editor_instance.editor_id, target_area.area_id)
                if removed is not None:
                    removed.dispose()
            return None
        return editor_instance

    def _choose_area_for_editor(self, editor_id: str) -> Area | None:
        build_result = self._build_result
        if build_result is None:
            return None
        preferred = {
            Placement.RIGHT: 0,
            Placement.BOTTOM: 1,
            Placement.LEFT: 2,
            Placement.CENTRAL: 3,
        }
        candidates: list[Area] = []
        for area in build_result.areas:
            try:
                if not self._editor_catalog.is_compatible(editor_id, area):
                    continue
            except KeyError:
                return None
            candidates.append(area)
        if not candidates:
            return None
        candidates.sort(key=lambda area: preferred.get(area.placement, 99))
        return candidates[0]

    def _request_editor_for_area(
        self,
        area: Area,
        controller: AreaEditorController,
        widget: AreaWidget,
    ) -> None:
        """Open the Editor-selection dialog and apply a valid request."""
        notice: str | None = None
        while True:
            try:
                candidates = controller.candidates_for(area.area_id)
            except AreaEditorControllerError:
                _logger.warning("Cannot add an Editor to unknown Area %r", area.area_id)
                return

            dialog = AddEditorDialog(
                area,
                items=candidates,
                icon_provider=self._icon_provider,
                notice=notice,
                parent=widget,
            )
            if dialog.exec() != QDialog.DialogCode.Accepted:
                return

            request = dialog.request()
            if request is None:
                return

            try:
                current_candidates = controller.candidates_for(area.area_id)
            except AreaEditorControllerError:
                current_candidates = ()

            selected = next(
                (
                    candidate
                    for candidate in current_candidates
                    if candidate.editor_id == request.editor_id and candidate.enabled
                ),
                None,
            )
            if request.area_id != area.area_id or selected is None:
                notice = tr(_ADD_EDITOR_STALE_MESSAGE_KEY, _ADD_EDITOR_STALE_MESSAGE)
                QMessageBox.information(
                    widget,
                    tr(_ADD_EDITOR_STALE_TITLE_KEY, _ADD_EDITOR_STALE_TITLE),
                    notice,
                )
                continue

            editor: Editor | None = None
            try:
                editor = controller.attach_by_id(
                    selected.editor_id,
                    area.area_id,
                    title=selected.title,
                )
                editor.initialize(self._editor_context_for(editor.editor_id))
                self._connect_editor_signals(editor)
            except Exception:
                _logger.exception(
                    "Failed to add Editor %r to Area %r",
                    selected.editor_id,
                    area.area_id,
                )
                if editor is not None:
                    removed = controller.detach(editor.editor_id, area.area_id)
                    if removed is not None:
                        removed.dispose()
                QMessageBox.warning(
                    widget,
                    tr(_ADD_EDITOR_FAILED_TITLE_KEY, _ADD_EDITOR_FAILED_TITLE),
                    tr(_ADD_EDITOR_FAILED_MESSAGE_KEY, _ADD_EDITOR_FAILED_MESSAGE),
                )
                self._sync_area_editor_layout(area, widget)
                return

            self._sync_area_editor_layout(area, widget)
            return

    def _editor_context_for(self, editor_id: str) -> EditorContext:
        """Build the standard context for an Editor added after layout build."""
        return EditorContext(
            editor_id=editor_id,
            command_dispatcher=self._command_dispatcher,
            task_manager=self._task_manager,
            event_subscription=self._event_subscription,
            tool_registry=self._tool_registry,
            import_registry=self._import_registry,
            import_service=self._import_service,
            material_service=self._material_service,
            selection_service=self._selection_service,
            project_id=ImportProjectId(self._project_context.project_id.value),
            domain_object_store=self._domain_object_store,
            scene_query=self._scene_query,
            translation_service=self._translation_service,
            theme_service=self._theme_service,
            icon_provider=self._icon_provider,
            extras=dict(self._editor_context_extras),
            telemetry=self._telemetry,
        )

    def _on_attach_requested(
        self,
        area_id: str,
        controller: AreaEditorController,
        widget: AreaWidget,
    ) -> None:
        """Handle attach request from plus button."""
        available = controller.available_editors()
        if available:
            controller.attach(available[0], area_id)
            self._sync_area_editor_layout(widget.area(), widget)

    def _on_detach_requested(
        self,
        area_id: str,
        editor_id: str,
        controller: AreaEditorController,
        widget: AreaWidget,
    ) -> None:
        """Handle detach request from close button."""
        removed = controller.detach(editor_id, area_id)
        if removed is not None:
            available = tuple(
                editor
                for editor in controller.available_editors()
                if editor.editor_id != removed.editor_id
            )
            controller.set_available((removed, *available))
            self._sync_area_editor_layout(widget.area(), widget)

    def _schedule_layout_update(self) -> None:
        self._layout_update_timer.start()

    def _apply_default_splitter_sizes(self) -> None:
        if self._is_applying_sizes:
            return
        if self._maximized_stack is not None:
            self._position_maximized_editor()
            return
        if self._build_result is None or self._root_widget is None:
            return
        self._is_applying_sizes = True
        try:
            total_w = self._root_widget.width()
            total_h = self._root_widget.height()
            min_central = self._top_overlay.minimum_width()
            if total_w < min_central or total_h <= 0:
                self._layout_update_timer.start()
                return
            for splitter in self._layout_renderer._split_widgets.values():
                if splitter.orientation() == Qt.Orientation.Horizontal:
                    sizes = self._compute_horizontal_sizes(splitter, total_w, min_central)
                    if sizes is not None:
                        splitter.setSizes(sizes)
                        splitter.updateGeometry()
                else:
                    sizes = self._compute_vertical_sizes(splitter, total_h)
                    if sizes is not None:
                        splitter.setSizes(sizes)
                        splitter.updateGeometry()
            self._log_applied_layout_snapshot(total_w, total_h)
        finally:
            self._is_applying_sizes = False
        QTimer.singleShot(0, self._reposition_overlays)

    def _log_applied_layout_snapshot(self, total_w: int, total_h: int) -> None:
        """Record the layout structure after splitter sizes are applied."""
        if self._build_result is None:
            return

        self._layout_snapshot_sequence += 1
        layout_sequence = self._layout_snapshot_sequence
        areas = self._build_result.areas
        visible_count = sum(1 for area in areas if area.visible)
        snapshot_extra = {
            "area_snapshot": True,
            "layout_sequence": layout_sequence,
        }

        _logger.info(
            "Workspace layout applied: sequence=%d area_count=%d visible_areas=%d size=%dx%d",
            layout_sequence,
            len(areas),
            visible_count,
            total_w,
            total_h,
            extra=snapshot_extra,
        )
        for area in areas:
            widget = self._layout_renderer.cached_area_widget(area.area_id)
            width = widget.width() if widget is not None else 0
            height = widget.height() if widget is not None else 0
            layout_spec = area.editor_layout_spec
            layout_shape = type(layout_spec).__name__ if layout_spec is not None else "none"
            _logger.debug(
                "Area layout applied: sequence=%d area=%s placement=%s visible=%s "
                "size=%dx%d editor_count=%d layout_shape=%s",
                layout_sequence,
                area.area_id,
                area.placement.value,
                area.visible,
                width,
                height,
                area.editor_count(),
                layout_shape,
                extra=snapshot_extra,
            )

    def _compute_horizontal_sizes(
        self, splitter: QSplitter, total_w: int, min_central: int
    ) -> list[int] | None:
        count = splitter.count()
        if count == 0:
            return None
        base_w = splitter.width() if splitter.width() > 0 else total_w
        placements: list[str] = []
        visible_flags: list[bool] = []
        for i in range(count):
            child = splitter.widget(i)
            placement, visible = self._splitter_child_placement(child)
            placements.append(placement)
            visible_flags.append(visible)
        left_px = 0
        right_px = 0
        central_indices: list[int] = []
        for i, (p, v) in enumerate(zip(placements, visible_flags, strict=False)):
            if p == "left":
                left_px = int(base_w * self._LEFT_RATIO) if v else 0
            elif p == "right":
                right_px = int(base_w * self._RIGHT_RATIO) if v else 0
            elif p == "central":
                central_indices.append(i)
        handle_px = splitter.handleWidth() * max(0, count - 1)
        available_for_central = base_w - left_px - right_px - handle_px
        if available_for_central < min_central and (left_px + right_px) > 0:
            deficit = min_central - available_for_central
            total_lateral = left_px + right_px
            scale = max(0.0, (total_lateral - deficit) / total_lateral)
            left_px = int(left_px * scale)
            right_px = int(right_px * scale)
            available_for_central = base_w - left_px - right_px - handle_px
        sizes = [0] * count
        if "left" in placements:
            sizes[placements.index("left")] = left_px
        if "right" in placements:
            sizes[placements.index("right")] = right_px
        if central_indices:
            per_central = available_for_central // len(central_indices)
            for i in central_indices:
                sizes[i] = per_central
            sizes[central_indices[-1]] += available_for_central - per_central * len(central_indices)
        return sizes

    @staticmethod
    def _splitter_child_placement(child: QWidget | None) -> tuple[str, bool]:
        if isinstance(child, QSplitter):
            # The central subtree may contain the Bottom Area, so the
            # direct child is a splitter rather than an AreaWidget.
            return Placement.CENTRAL.value, True
        area = getattr(child, "area", lambda: None)() if child is not None else None
        return (area.placement.value if area else "", area.visible if area else False)

    def _compute_vertical_sizes(self, splitter: QSplitter, total_h: int) -> list[int] | None:
        count = splitter.count()
        if count == 0:
            return None
        base_h = splitter.height() if splitter.height() > 0 else total_h
        placements: list[str] = []
        visible_flags: list[bool] = []
        for i in range(count):
            child = splitter.widget(i)
            if isinstance(child, QSplitter):
                placements.append("central")
                visible_flags.append(True)
            else:
                area = getattr(child, "area", lambda: None)() if child is not None else None
                placements.append(area.placement.value if area else "")
                visible_flags.append(area.visible if area else False)
        bottom_px = 0
        for _i, (p, v) in enumerate(zip(placements, visible_flags, strict=False)):
            if p == "bottom" and v:
                bottom_px = int(base_h * self._BOTTOM_RATIO)
        handle_px = splitter.handleWidth() * max(0, count - 1)
        top_px = base_h - bottom_px - handle_px
        sizes = [0] * count
        if "bottom" in placements:
            sizes[placements.index("bottom")] = bottom_px
        sizes[0] = max(top_px, 0)
        _logger.debug(
            "Vertical splitter (count=%d, base_h=%d). placements=%s, visible=%s -> setSizes(%s)",
            count,
            base_h,
            placements,
            visible_flags,
            sizes,
        )
        return sizes

    def _hide_lateral_areas_by_default(self) -> None:
        if self._build_result is None:
            return
        for area in self._build_result.areas:
            if area.placement is Placement.CENTRAL:
                continue
            self._layout_state.set_visible(area.placement, False)
            area.hide()
            widget = self._layout_renderer.cached_area_widget(area.area_id)
            if widget is not None:
                widget.setVisible(False)
        self._schedule_layout_update()

    def _reposition_overlays(self) -> None:
        if self._build_result is None or self._root_widget is None:
            return
        if self._maximized_stack is not None:
            self._position_maximized_editor()
            return
        bounds_by_placement = self._layout_renderer.compute_region_bounds(self)
        if not bounds_by_placement:
            return
        valid_bounds: dict[Placement, Bounds] = {
            placement: bounds
            for placement, bounds in bounds_by_placement.items()
            if not bounds.is_placeholder() and bounds.width > 0 and bounds.height > 0
        }
        if not valid_bounds:
            return
        regions = self._regions_from_bounds(valid_bounds)
        if not regions:
            return
        self._overlay_manager.reposition_all(regions)
        top_overlay = self._top_overlay
        if top_overlay.is_visible() and not top_overlay.widget().geometry().isEmpty():
            top_overlay.widget().raise_()

    def _regions_from_bounds(
        self,
        bounds_by_placement: dict[Placement, Bounds],
    ) -> tuple[Region, ...]:
        manager = self.area_manager()
        if manager is None:
            return ()
        regions: list[Region] = []
        for placement, bounds in bounds_by_placement.items():
            areas = tuple(a for a in manager.areas() if a.placement is placement and a.visible)
            if not areas:
                continue
            regions.append(
                Region(
                    region_id=placement.value,
                    bounds=bounds,
                    areas=areas,
                    semantic_role=placement,
                )
            )
        return tuple(regions)

    def _sync_area_editor_layout(self, area: Area, widget: AreaWidget) -> None:
        """Refresh an Area, isolating its Editor when the model requires it."""
        self._dismiss_maximized_editor(reveal_root=False)
        widget.refresh()
        if area.maximized_editor_id is not None:
            self._show_maximized_editor(widget)
            return
        if self._root_widget is not None:
            self._root_widget.show()
        self._schedule_layout_update()
        self._reposition_overlays()

    def _split_area_editor(
        self,
        area: Area,
        widget: AreaWidget,
        editor_id: str,
        direction: SplitDirection,
    ) -> None:
        build_result = self._build_result
        if build_result is None:
            return
        controller = build_result.area_editor_controller
        source = area.get_editor(editor_id)
        if controller is None or source is None:
            return

        duplicate: Editor | None = None
        try:
            duplicate = self._duplicate_editor(source, build_result)
            controller.split_with_duplicate(area.area_id, editor_id, duplicate, direction)
        except Exception:
            if duplicate is not None:
                duplicate.dispose()
            _logger.exception(
                "Failed to split editor %r in area %r",
                editor_id,
                area.area_id,
            )
            return
        self._sync_area_editor_layout(area, widget)

    def _duplicate_editor(self, source: Editor, build_result: BuildResult) -> Editor:
        """Create an independent instance of the source Editor type."""
        type_id = source.editor_id
        if not self._editor_registry.contains(type_id):
            type_id = next(
                identifier
                for identifier in self._editor_registry.identifiers()
                if self._editor_registry.resolve(identifier) is type(source)
            )

        used_ids = {editor.editor_id for area in build_result.areas for editor in area.editors()}
        suffix = 2
        duplicate_id = f"{type_id}.{suffix}"
        while duplicate_id in used_ids:
            suffix += 1
            duplicate_id = f"{type_id}.{suffix}"

        duplicate = self._editor_registry.create(
            type_id,
            editor_id=duplicate_id,
            title=source.title,
        )
        try:
            duplicate.initialize(self._editor_context_for(duplicate_id))
        except Exception:
            duplicate.dispose()
            raise
        return duplicate

    def _show_maximized_editor(self, area_widget: AreaWidget) -> None:
        """Reparent the active Area's stack to a Workspace-level surface."""
        stack = area_widget.findChild(EditorStack)
        if stack is None:
            _logger.error(
                "Maximized Area %r has no EditorStack to isolate.",
                area_widget.area_id,
            )
            return

        stack.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        stack.setMinimumSize(0, 0)
        self._maximized_editor_layout.addWidget(stack)
        self._maximized_stack = stack

        if self._root_widget is not None:
            self._root_widget.hide()
        self._top_overlay.widget().hide()
        self._maximized_editor_overlay.show()
        self._position_maximized_editor()
        stack.show()
        stack.setFocus()
        self._reposition_overlays()

    def _dismiss_maximized_editor(self, *, reveal_root: bool = True) -> None:
        """Release the isolated stack and reveal the normal composition."""
        stack = self._maximized_stack
        if stack is None:
            return

        self._maximized_stack = None
        stack.detach_contents()
        self._maximized_editor_layout.removeWidget(stack)
        stack.setParent(None)
        stack.deleteLater()
        self._maximized_editor_overlay.hide()

        if self._top_overlay.is_visible():
            self._top_overlay.widget().show()
        if reveal_root and self._root_widget is not None:
            self._root_widget.show()

    def _position_maximized_editor(self) -> None:
        """Keep the isolated Editor exactly over the Workspace."""
        if self._maximized_stack is None:
            return
        self._maximized_editor_overlay.setGeometry(self.rect())
        self._maximized_editor_overlay.raise_()
        self._maximized_stack.raise_()
