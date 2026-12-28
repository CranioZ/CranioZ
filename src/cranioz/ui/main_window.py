"""MainWindow — the main_window shell."""

from __future__ import annotations

import contextlib
import logging
import os
import uuid
from collections.abc import Callable, Mapping
from typing import TYPE_CHECKING, Any

from PySide6.QtCore import QEvent, QObject, QPoint, Qt, QTimer
from PySide6.QtGui import QCloseEvent, QHideEvent, QIcon, QMouseEvent, QShowEvent, QWindow
from PySide6.QtWidgets import (
    QDialog,
    QFileDialog,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from cranioz.application.commands.base import Command, CommandHandler
from cranioz.application.configuration.context import ConfigurationContext
from cranioz.application.configuration.manager import ConfigurationManager
from cranioz.application.flows.catalog import FlowCatalog
from cranioz.application.flows.definition import FlowDefinition
from cranioz.application.importing.contracts import (
    ImportedObject,
    ImportResult,
)
from cranioz.application.importing.contracts import (
    ProjectId as ImportProjectId,
)
from cranioz.application.importing.registry import ImportRegistry
from cranioz.application.importing.service import ImportApplicationService
from cranioz.application.material.session import ProjectMaterialSession
from cranioz.application.project.catalog import ProjectCatalog
from cranioz.application.project.context import ProjectContext
from cranioz.application.project.errors import ProjectError
from cranioz.application.project.manager import ProjectManager
from cranioz.application.scene.commands.scene_commands import (
    ClearParentCommand,
    CreateGroupCommand,
    DeleteObjectCommand,
    DuplicateObjectCommand,
    ImportObjectCommand,
    RenameObjectCommand,
    RestoreObjectCommand,
    SetObjectColorCommand,
    SetObjectLockCommand,
    SetObjectOpacityCommand,
    SetObjectTagsCommand,
    SetObjectVisibilityCommand,
    SetParentCommand,
    TransformObjectCommand,
)
from cranioz.application.scene.handlers.scene_handlers import (
    ClearParentHandler,
    CreateGroupHandler,
    DeleteObjectHandler,
    DuplicateObjectHandler,
    ImportObjectHandler,
    RenameObjectHandler,
    RestoreObjectHandler,
    SetObjectColorHandler,
    SetObjectLockHandler,
    SetObjectOpacityHandler,
    SetObjectTagsHandler,
    SetObjectVisibilityHandler,
    SetParentHandler,
    TransformObjectHandler,
)
from cranioz.application.selection.contracts import SelectionServicePort
from cranioz.application.selection.service import WorkspaceSelectionService
from cranioz.application.tasks.base import CancelToken
from cranioz.domain.project.project_id import ProjectId
from cranioz.domain.scene.scene import Scene
from cranioz.editors.core.editor.editor_catalog import EditorCatalog
from cranioz.editors.core.editor.editor_metadata import (
    MATERIAL_EDITOR_ID,
    OBJECT_PROPERTIES_EDITOR_ID,
    VIEWPORT_3D_EDITOR_ID,
)
from cranioz.editors.core.editor.editor_registry import EditorRegistry
from cranioz.infrastructure.i18n.translation_service import TranslationService
from cranioz.infrastructure.scene.scene_query_adapter import SceneQueryAdapter
from cranioz.ui.diagnostics.logs_dialog import LogsDialog
from cranioz.ui.dialogs.import_objects.import_objects_dialog import ImportObjectsDialog
from cranioz.ui.dialogs.settings import SettingsDialog
from cranioz.ui.home.home_page import HomePage
from cranioz.ui.home.project_management_page import ProjectManagementPage
from cranioz.ui.icons.provider import IconProvider
from cranioz.ui.icons.svg import app_icon
from cranioz.ui.theme.service import ThemeService
from cranioz.ui.tools.registry.tool_registry import ToolRegistry
from cranioz.ui.widgets.advanced.task_progress_surface import TaskProgressSurface
from cranioz.ui.workspace.areas.placement import Placement
from cranioz.ui.workspace.module_controller import (
    WorkspaceModule,
    WorkspaceModuleController,
    workspace_modules_from_flow,
)
from cranioz.ui.workspace.specs.module_ui_spec import ModuleUISpec
from cranioz.ui.workspace.specs.professional import PROFESSIONAL_UI_SPEC
from cranioz.ui.workspace.structure import (
    ExtrasSegment,
    HomeSegment,
    ModulesSegment,
)
from cranioz.ui.workspace.workspace import Workspace
from cranioz.ui.workspace.workspace_spec import (
    DEBUG_MESH as WORKSPACE_SPEC_DEBUG_MESH,
)
from cranioz.ui.workspace.workspace_spec import (
    DEFAULT as WORKSPACE_SPEC_DEFAULT,
)
from cranioz.ui.workspace.workspace_spec import (
    NO_MODULE,
    PLACEHOLDER_EDITOR_CLASS,
    PLACEHOLDER_EDITOR_ID,
)
from cranioz.ui.workspace.workspace_spec import (
    SETTINGS as WORKSPACE_SPEC_SETTINGS,
)

if TYPE_CHECKING:
    from cranioz.application.commands.bus import CommandBus
    from cranioz.application.commands.dispatcher import CommandDispatcher
    from cranioz.application.material.persistence import MaterialPersistence
    from cranioz.application.scene.scene_persistence import ScenePersistence
    from cranioz.application.scene.scene_provider import SceneProvider
    from cranioz.application.tasks.base import TaskManager
    from cranioz.application.telemetry.base import TelemetrySink
    from cranioz.domain.scene.domain_object_store import DomainObjectStore
    from cranioz.ui.diagnostics.qt_log_handler import QtLogHandler

_logger = logging.getLogger(__name__)

BORDER_WIDTH = 4
CONTAINER_MARGIN = 2
AUTOSAVE_INTERVAL_MS = 5_000


def _resolve_workspace_module_specs(
    workspace_module_specs: Mapping[str, ModuleUISpec] | None,
) -> dict[str, ModuleUISpec]:
    if workspace_module_specs is not None:
        return dict(workspace_module_specs)
    return {
        "professional": PROFESSIONAL_UI_SPEC,
        "tomography": WORKSPACE_SPEC_DEFAULT,
    }


class WindowDragFilter(QObject):
    """Filtro que permite arrastar a janela clicando nos widgets filhos."""

    def __init__(self, window: QMainWindow) -> None:
        super().__init__(window)
        self._window = window
        self._drag_pos: QPoint | None = None

    def eventFilter(self, obj: QObject, event: QEvent) -> bool:  # noqa: N802
        if isinstance(obj, QPushButton):
            return super().eventFilter(obj, event)

        if event.type() == QEvent.Type.MouseButtonPress:
            if event.button() == Qt.MouseButton.LeftButton:  # type: ignore[attr-defined]
                self._drag_pos = (
                    event.globalPosition().toPoint()  # type: ignore[attr-defined]
                    - self._window.frameGeometry().topLeft()
                )
                return False
        elif event.type() == QEvent.Type.MouseMove:
            if self._drag_pos is not None and event.buttons() == Qt.MouseButton.LeftButton:  # type: ignore[attr-defined]
                self._window.move(
                    event.globalPosition().toPoint() - self._drag_pos  # type: ignore[attr-defined]
                )
                return True
        elif event.type() == QEvent.Type.MouseButtonRelease:
            self._drag_pos = None

        return super().eventFilter(obj, event)


class WindowMaximizeDoubleClickFilter(QObject):
    """Toggle window maximization on a non-button Top Bar double-click."""

    def __init__(
        self,
        toggle: Callable[[], None],
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self._toggle = toggle

    def eventFilter(self, obj: QObject, event: QEvent) -> bool:  # noqa: N802
        if event.type() == QEvent.Type.MouseButtonDblClick and not isinstance(obj, QPushButton):
            self._toggle()
            event.accept()
            return True
        return super().eventFilter(obj, event)


class AreaDoubleClickFilter(QObject):
    """Toggle an Area's visibility on a double-click anywhere inside it."""

    def __init__(
        self,
        toggle: Callable[[], None],
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self._toggle = toggle

    def eventFilter(self, obj: QObject, event: QEvent) -> bool:  # noqa: N802
        if event.type() == QEvent.Type.MouseButtonDblClick:
            self._toggle()
            event.accept()
            return True
        return super().eventFilter(obj, event)


class WindowResizeCursorFilter(QObject):
    """Keep the resize cursor in sync with the pointer across child widgets."""

    def __init__(self, window: MainWindow) -> None:
        super().__init__(window)
        self._window = window

    def eventFilter(self, obj: QObject, event: QEvent) -> bool:  # noqa: N802
        if event.type() in (QEvent.Type.Enter, QEvent.Type.MouseMove):
            if isinstance(event, QMouseEvent):
                self._window._update_resize_cursor(event.position().toPoint())
        elif event.type() == QEvent.Type.Leave:
            self._window._clear_resize_cursor()
        return super().eventFilter(obj, event)


class MainWindow(QMainWindow):
    """Application shell: hosts HomePage and Workspace."""

    _current_project_id: ProjectId | None
    _workspace: Workspace | None
    _workspace_module_controller: WorkspaceModuleController | None
    _management_return_widget: QWidget | None
    _logs_dialog: LogsDialog | None

    def __init__(
        self,
        *,
        catalog: ProjectCatalog,
        manager: ProjectManager,
        actor: str,
        editor_registry: EditorRegistry,
        editor_catalog: EditorCatalog,
        tool_registry: ToolRegistry,
        theme_service: ThemeService,
        icon_provider: IconProvider,
        translation_service: TranslationService | None = None,
        qt_log_handler: QtLogHandler | None = None,
        task_manager: TaskManager | None = None,
        telemetry: TelemetrySink | None = None,
        command_dispatcher: CommandDispatcher | None = None,
        command_bus: CommandBus | None = None,
        flow_catalog: FlowCatalog | None = None,
        scene_provider: SceneProvider | None = None,
        scene_persistence: ScenePersistence | None = None,
        material_persistence: MaterialPersistence | None = None,
        domain_object_store: DomainObjectStore | None = None,
        editor_context_extras: dict[str, Any] | None = None,
        workspace_module_specs: Mapping[str, ModuleUISpec] | None = None,
        import_registry: ImportRegistry | None = None,
        configuration_manager: ConfigurationManager | None = None,
        configuration_context: ConfigurationContext | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._init_dependencies_and_state(
            catalog=catalog,
            manager=manager,
            actor=actor,
            editor_registry=editor_registry,
            editor_catalog=editor_catalog,
            tool_registry=tool_registry,
            theme_service=theme_service,
            icon_provider=icon_provider,
            translation_service=translation_service,
            qt_log_handler=qt_log_handler,
            task_manager=task_manager,
            telemetry=telemetry,
            command_dispatcher=command_dispatcher,
            command_bus=command_bus,
            flow_catalog=flow_catalog,
            scene_provider=scene_provider,
            scene_persistence=scene_persistence,
            material_persistence=material_persistence,
            domain_object_store=domain_object_store,
            editor_context_extras=editor_context_extras,
            workspace_module_specs=workspace_module_specs,
            import_registry=import_registry,
            configuration_manager=configuration_manager,
            configuration_context=configuration_context,
        )
        self._init_window_chrome()
        self._ensure_builtin_tools()
        self._editor_registry.register(PLACEHOLDER_EDITOR_ID, PLACEHOLDER_EDITOR_CLASS)
        self._init_central_pages()
        self._connect_home_signals()
        self._connect_project_management_signals()
        self._dispatch_flow_loading()
        self._configure_initial_window_state()

    def _init_dependencies_and_state(
        self,
        *,
        catalog: ProjectCatalog,
        manager: ProjectManager,
        actor: str,
        editor_registry: EditorRegistry,
        editor_catalog: EditorCatalog,
        tool_registry: ToolRegistry,
        theme_service: ThemeService,
        icon_provider: IconProvider,
        translation_service: TranslationService | None,
        qt_log_handler: QtLogHandler | None,
        task_manager: TaskManager | None,
        telemetry: TelemetrySink | None,
        command_dispatcher: CommandDispatcher | None,
        command_bus: CommandBus | None,
        flow_catalog: FlowCatalog | None,
        scene_provider: SceneProvider | None,
        scene_persistence: ScenePersistence | None,
        material_persistence: MaterialPersistence | None,
        domain_object_store: DomainObjectStore | None,
        editor_context_extras: dict[str, Any] | None,
        workspace_module_specs: Mapping[str, ModuleUISpec] | None,
        import_registry: ImportRegistry | None,
        configuration_manager: ConfigurationManager | None,
        configuration_context: ConfigurationContext | None,
    ) -> None:
        self._catalog = catalog
        self._manager = manager
        self._actor = actor
        self._editor_registry = editor_registry
        self._editor_catalog = editor_catalog
        self._tool_registry = tool_registry
        self._theme_service = theme_service
        self._icon_provider = icon_provider
        self._translation_service = translation_service
        self._qt_log_handler = qt_log_handler
        self._task_manager = task_manager
        self._telemetry = telemetry
        self._command_dispatcher = command_dispatcher
        self._command_bus = command_bus
        self._flow_catalog = flow_catalog
        self._import_registry = import_registry
        self._configuration_manager = configuration_manager
        self._configuration_context = configuration_context
        self._import_service: ImportApplicationService | None = None
        self._selection_service: SelectionServicePort | None = None
        self._configure_scene_services(
            scene_provider,
            scene_persistence,
            domain_object_store,
        )
        self._configure_material_services(material_persistence)
        self._editor_context_extras = dict(editor_context_extras or {})
        self._workspace_module_specs = _resolve_workspace_module_specs(workspace_module_specs)

        self._current_project_id = self._workspace = self._workspace_module_controller = None
        self._management_return_widget = None
        self._logs_dialog = None
        self._debug_mesh = os.environ.get("CRANIOZ_DEBUG_MESH") == "1"
        self._resize_cursor_filter = WindowResizeCursorFilter(self)
        self._resize_cursor_window: QWindow | None = None
        self._resize_cursor_active = False

    def _init_window_chrome(self) -> None:
        self.setWindowFlags(
            Qt.WindowType.Window
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowMinimizeButtonHint
            | Qt.WindowType.WindowMaximizeButtonHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, False)
        self.setMouseTracking(True)

        self._drag_filter = WindowDragFilter(self)
        self._top_bar_double_click_filter = WindowMaximizeDoubleClickFilter(
            self._toggle_window_maximized,
            self,
        )

    def _init_central_pages(self) -> None:
        self._home = HomePage(
            catalog=self._catalog,
            parent=self,
            translation_service=self._translation_service,
            icon_provider=self._icon_provider,
        )
        self._project_management = ProjectManagementPage(
            self._catalog,
            icon_provider=self._icon_provider,
            parent=self,
        )
        self._stack = QStackedWidget(self)
        self._stack.addWidget(self._home)
        self._stack.addWidget(self._project_management)

        self._central_container = QWidget(self)
        container_layout = QVBoxLayout(self._central_container)
        container_layout.setContentsMargins(
            CONTAINER_MARGIN, CONTAINER_MARGIN, CONTAINER_MARGIN, CONTAINER_MARGIN
        )
        container_layout.setSpacing(0)
        container_layout.addWidget(self._stack)

        self.setCentralWidget(self._central_container)

        # Important: apply mouse tracking to the central container as well,
        # so that mouse events reach the MainWindow
        self._central_container.setMouseTracking(True)

        self._install_top_bar_drag_filter(self._home._top_bar_widget())
        self._install_top_bar_drag_filter(self._project_management.top_bar())

    def _configure_scene_services(
        self,
        scene_provider: SceneProvider | None,
        scene_persistence: ScenePersistence | None,
        domain_object_store: DomainObjectStore | None,
    ) -> None:
        self._scene_provider = scene_provider
        self._scene_persistence = scene_persistence
        self._domain_object_store = domain_object_store
        self._last_saved_revision: int | None = None
        self._autosave_timer: QTimer | None = None
        if scene_persistence is not None:
            self._autosave_timer = QTimer(self)
            self._autosave_timer.setInterval(AUTOSAVE_INTERVAL_MS)
            self._autosave_timer.timeout.connect(self._on_autosave_tick)

    def _configure_material_services(
        self,
        material_persistence: MaterialPersistence | None,
    ) -> None:
        self._material_session: ProjectMaterialSession | None = None
        if (
            material_persistence is None
            or self._domain_object_store is None
            or self._command_dispatcher is None
        ):
            return
        self._material_session = ProjectMaterialSession(
            object_store=self._domain_object_store,
            dispatcher=self._command_dispatcher,
            persistence=material_persistence,
            command_bus=self._command_bus,
        )
        if self._autosave_timer is None:
            self._autosave_timer = QTimer(self)
            self._autosave_timer.setInterval(AUTOSAVE_INTERVAL_MS)
            self._autosave_timer.timeout.connect(self._on_autosave_tick)

    def _configure_initial_window_state(self) -> None:
        self.setWindowIcon(app_icon())
        self.setWindowTitle(self._tr("core.app.name", "CranioZ"))
        self.resize(1100, 650)
        self.setWindowState(Qt.WindowState.WindowMaximized)
        self._update_window_control_state()

    # ----- Native Resizing (Qt 6) ---------------------------

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        self._update_resize_cursor(event.position().toPoint())
        super().mouseMoveEvent(event)

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            edges = self._resize_edges_at(event.position().toPoint())
            if edges:
                self.windowHandle().startSystemResize(edges)
                event.accept()
                return

        super().mousePressEvent(event)

    def _update_resize_cursor(self, pos: QPoint) -> None:
        edges = self._resize_edges_at(pos)
        if edges:
            self.setCursor(self._cursor_for_edges(edges))
            self._resize_cursor_active = True
        else:
            self._clear_resize_cursor()

    def _clear_resize_cursor(self) -> None:
        if not self._resize_cursor_active:
            return
        self.unsetCursor()
        self._resize_cursor_active = False

    def _resize_edges_at(self, pos: QPoint) -> Qt.Edge:
        if (
            self.isMaximized()
            or self.isFullScreen()
            or not self.isActiveWindow()
            or not self.rect().contains(pos)
        ):
            return Qt.Edge(0)

        edges = Qt.Edge(0)

        if pos.x() < BORDER_WIDTH:
            edges |= Qt.Edge.LeftEdge
        elif pos.x() > self.width() - BORDER_WIDTH:
            edges |= Qt.Edge.RightEdge

        if pos.y() < BORDER_WIDTH:
            edges |= Qt.Edge.TopEdge
        elif pos.y() > self.height() - BORDER_WIDTH:
            edges |= Qt.Edge.BottomEdge

        return edges

    def _cursor_for_edges(self, edges: Qt.Edge) -> Qt.CursorShape:
        has_left = bool(edges & Qt.Edge.LeftEdge)
        has_right = bool(edges & Qt.Edge.RightEdge)
        has_top = bool(edges & Qt.Edge.TopEdge)
        has_bottom = bool(edges & Qt.Edge.BottomEdge)

        if (has_left and has_top) or (has_right and has_bottom):
            return Qt.CursorShape.SizeFDiagCursor
        if (has_right and has_top) or (has_left and has_bottom):
            return Qt.CursorShape.SizeBDiagCursor
        if has_left or has_right:
            return Qt.CursorShape.SizeHorCursor
        if has_top or has_bottom:
            return Qt.CursorShape.SizeVerCursor
        return Qt.CursorShape.ArrowCursor

    # ----- Built-in registration -------------------------------------

    def _ensure_builtin_tools(self) -> None:
        from cranioz.ui.tools.builtin.log_tool import LogTool  # noqa: PLC0415
        from cranioz.ui.tools.builtin.toggle_tool import ToggleTool  # noqa: PLC0415

        builtin_tools = (
            ("tool.log", LogTool),
            ("tool.toggle", ToggleTool),
        )
        for tool_id, factory in builtin_tools:
            if not self._tool_registry.contains(tool_id):
                self._tool_registry.register(tool_id, factory)

        from cranioz.editors.builtin.material import MaterialEditor  # noqa: PLC0415
        from cranioz.editors.builtin.object_list import ObjectListEditor  # noqa: PLC0415
        from cranioz.editors.builtin.object_properties import ObjectPropertiesEditor  # noqa: PLC0415
        from cranioz.editors.builtin.professional import ProfessionalEditor  # noqa: PLC0415
        from cranioz.editors.builtin.tomography.editor import TomographyEditor  # noqa: PLC0415
        from cranioz.editors.builtin.viewport_3d import Viewport3DEditor  # noqa: PLC0415

        self._editor_registry.register("editor.tomography", TomographyEditor)
        self._editor_registry.register("editor.professional", ProfessionalEditor)
        self._editor_registry.register("editor.object_list", ObjectListEditor)
        self._editor_registry.register(OBJECT_PROPERTIES_EDITOR_ID, ObjectPropertiesEditor)
        self._editor_registry.register(MATERIAL_EDITOR_ID, MaterialEditor)
        self._editor_registry.register(VIEWPORT_3D_EDITOR_ID, Viewport3DEditor)
        _logger.debug(
            "MainWindow registered editor.tomography -> %s",
            TomographyEditor.__module__,
        )

    # ----- HomePage signal wiring ------------------------------------

    def _connect_home_signals(self) -> None:
        home = self._home
        home.project_open_requested.connect(self._on_project_open_requested)
        home.new_project_requested.connect(self._on_new_project_requested)
        home.manage_projects_requested.connect(self._on_manage_projects_requested)
        home.manage_flows_requested.connect(self._on_manage_flows_requested)
        home.settings_requested.connect(self._on_settings_requested)
        home.help_requested.connect(self._on_help_requested)
        home.logs_requested.connect(self._on_logs_requested)
        home.community_requested.connect(self._on_community_requested)
        home.library_requested.connect(self._on_library_requested)
        home.news_requested.connect(self._on_news_requested)
        home.feedback_requested.connect(self._on_feedback_requested)
        home.contribute_requested.connect(self._on_contribute_requested)
        home.minimize_requested.connect(self.showMinimized)
        home.maximize_requested.connect(self._on_window_maximize_requested)
        home.toggle_maximized_requested.connect(self._toggle_window_maximized)
        home.close_requested.connect(self.close)

    def _connect_project_management_signals(self) -> None:
        page = self._project_management
        page.back_requested.connect(self._on_project_management_back_requested)
        page.new_project_requested.connect(self._on_new_project_requested)
        page.remove_projects_requested.connect(self._on_remove_projects_requested)
        page.export_projects_requested.connect(self._on_export_projects_requested)
        page.import_projects_requested.connect(self._on_import_projects_requested)
        page.logs_requested.connect(self._on_logs_requested)
        page.help_requested.connect(self._on_help_requested)
        page.settings_requested.connect(self._on_settings_requested)
        page.minimize_requested.connect(self.showMinimized)
        page.maximize_requested.connect(self._on_window_maximize_requested)
        page.toggle_maximized_requested.connect(self._toggle_window_maximized)
        page.close_requested.connect(self.close)

    # ----- Async flow loading (Sprint K) -----------------------------

    def _dispatch_flow_loading(self) -> None:
        flow_catalog = self._flow_catalog
        if flow_catalog is None:
            return

        if self._task_manager is None:
            self._load_flows_sync(flow_catalog)
            return

        self._home.flows_loading_started.emit()
        self._task_manager.dispatch(
            task=_LoadFlowsTask(flow_catalog),
            on_result=self._on_flows_loaded,
            on_error=self._on_flows_failed,
        )

    def _load_flows_sync(self, flow_catalog: FlowCatalog) -> None:
        try:
            definitions = tuple(flow_catalog.list_definitions())
        except Exception:
            _logger.exception("cannot load flows into the Home Page")
            self._home.flows_loading_failed.emit("cannot load flows")
            return
        self._home._flow_list_widget().set_flows(definitions)
        self._home.flows_loading_finished.emit()

    def _on_flows_loaded(self, definitions: tuple[FlowDefinition, ...]) -> None:
        """Task succeeded: install the flows on the GUI thread."""
        self._home._flow_list_widget().set_flows(definitions)
        self._home.flows_loading_finished.emit()

    def _on_flows_failed(self, exc: BaseException) -> None:
        """Task failed: log and notify. The placeholder stays visible."""
        _logger.exception("flow loading failed", exc_info=exc)
        self._home.flows_loading_failed.emit(str(exc))

    # ----- Project navigation ----------------------------------------

    def _on_project_open_requested(
        self,
        project_id: ProjectId,
        flow_id: str,
    ) -> None:
        """Open project with rollback on Workspace creation failure.

        Project opening is synchronous (fast, in-memory index).
        Workspace creation is synchronous on GUI thread (Qt requirement).
        If Workspace creation fails, we roll back by closing the project.
        """
        if self._current_project_id is not None:
            self._close_active_project()

        try:
            context = self._manager.open_project(
                self._actor,
                project_id,
                workflow_id=flow_id,
                workflow_config={},
            )
        except ProjectError as exc:
            QMessageBox.critical(
                self,
                self._tr("workspace.dialog.cannot_open_project", "Cannot open project"),
                str(exc),
            )
            return

        try:
            if self._scene_persistence is not None:
                self._scene_persistence.set_project(project_id)
            if self._scene_provider is not None:
                self._last_saved_revision = self._scene_provider.get_scene().revision
            if self._material_session is not None:
                self._material_session.open(project_id)
            # Build the per-project import service before the Workspace so
            # the Workspace can inject it into every EditorContext.
            self._build_import_service()
            # Create the per-workspace selection service before the Workspace
            # so the Workspace can inject it into every EditorContext.
            self._selection_service = WorkspaceSelectionService()
            workspace = self._create_workspace(context, self._selection_service)
        except Exception as exc:
            _logger.exception("Workspace creation failed for project %s; rolling back", project_id)
            QMessageBox.critical(
                self,
                self._tr("workspace.dialog.cannot_open_project", "Cannot open project"),
                self._tr(
                    "workspace.dialog.workspace_creation_failed",
                    "Failed to create workspace: {detail}",
                    detail=str(exc),
                ),
            )
            if self._scene_persistence is not None:
                self._scene_persistence.clear()
            if self._material_session is not None:
                self._material_session.close()
            self._import_service = None
            self._last_saved_revision = None
            self._manager.close_project(self._actor, project_id)
            return

        self._stack.addWidget(workspace)
        self._stack.setCurrentWidget(workspace)
        self._workspace = workspace
        self._current_project_id = project_id
        self._start_autosave_timer()
        self._update_window_control_state()
        _logger.info(
            "Workspace project session opened: project_id=%s flow_id=%s",
            project_id.value,
            flow_id,
        )

    def _create_workspace(
        self, context: ProjectContext, selection_service: SelectionServicePort
    ) -> Workspace:
        scene_query = None
        if self._scene_provider is not None:
            scene = self._scene_provider.get_scene()
            scene_query = SceneQueryAdapter(scene)
        material_service = (
            self._material_session.service
            if self._material_session is not None and self._material_session.is_open
            else None
        )

        workspace = Workspace(
            editor_registry=self._editor_registry,
            editor_catalog=self._editor_catalog,
            tool_registry=self._tool_registry,
            theme_service=self._theme_service,
            icon_provider=self._icon_provider,
            project_context=context,
            task_manager=self._task_manager,
            telemetry=self._telemetry,
            command_dispatcher=self._command_dispatcher,
            scene_query=scene_query,
            domain_object_store=self._domain_object_store,
            translation_service=self._translation_service,
            editor_context_extras=self._editor_context_extras,
            import_registry=self._import_registry,
            import_service=self._import_service,
            material_service=material_service,
            selection_service=selection_service,
        )

        home_segment = HomeSegment(self._icon_provider)
        modules_segment = ModulesSegment(self._icon_provider)
        extras_segment = ExtrasSegment(self._icon_provider)

        modules_segment.modules_changed.connect(self._on_top_bar_content_changed)

        home_segment.set_project_open(True)

        self._wire_top_bar_segments(workspace, home_segment, modules_segment, extras_segment)

        workspace.top_overlay().set_left_content(home_segment)
        workspace.top_overlay().set_center_content(modules_segment)
        workspace.top_overlay().set_right_content(extras_segment)

        workspace.top_overlay().widget().installEventFilter(self._drag_filter)
        self._install_top_bar_double_click_filter(workspace)

        if self._debug_mesh:
            modules_segment.set_modules(
                (
                    (
                        "tomography",
                        self._tr("workspace.modules.tomography", "Tomography"),
                    ),
                )
            )
            workspace.load_spec(WORKSPACE_SPEC_DEBUG_MESH)
        else:
            flow = self._resolve_workspace_flow(context)
            modules: tuple[WorkspaceModule, ...]
            if flow is None:
                modules = (
                    WorkspaceModule(
                        module_id="tomography",
                        label=self._tr("workspace.modules.tomography", "Tomography"),
                        ui_spec=WORKSPACE_SPEC_DEFAULT,
                    ),
                )
            else:
                modules = workspace_modules_from_flow(
                    flow,
                    self._workspace_module_specs,
                    translate=self._tr,
                )

            controller = WorkspaceModuleController(
                workspace=workspace,
                segment=modules_segment,
                modules=modules,
                fallback_spec=NO_MODULE,
            )
            controller.bind_initial()
            self._workspace_module_controller = controller

        self._install_area_right_double_click(workspace)

        return workspace

    def _resolve_workspace_flow(self, context: ProjectContext) -> FlowDefinition | None:
        flow_id = context.workflow_id
        if flow_id is None or self._flow_catalog is None:
            return None
        try:
            return self._flow_catalog.get_flow(flow_id)
        except Exception:
            _logger.exception("cannot resolve workspace flow %r", flow_id)
            return None

    def _wire_top_bar_segments(
        self,
        workspace: Workspace,
        home: HomeSegment,
        modules: ModulesSegment,
        extras: ExtrasSegment,
    ) -> None:
        home.toggle_area_left_requested.connect(
            lambda: self._toggle_area(workspace, Placement.LEFT)
        )
        home.close_workspace_requested.connect(self._on_home_clicked)
        home.new_project_requested.connect(self._on_new_project_requested)
        home.open_project_requested.connect(self._on_manage_projects_requested)
        home.close_project_requested.connect(self._on_home_clicked)
        home.import_files_requested.connect(self._on_import_files_clicked)
        home.import_stl_debug_requested.connect(self._on_import_stl_debug_clicked)

        modules.add_module_requested.connect(self._on_manage_flows_requested)

        extras.settings_requested.connect(self._on_settings_requested)
        extras.themes_requested.connect(self._on_settings_requested)
        extras.help_requested.connect(self._on_help_requested)
        extras.updates_requested.connect(self._on_help_requested)
        extras.about_requested.connect(self._on_help_requested)
        extras.toggle_area_bottom_requested.connect(
            lambda: self._toggle_area(workspace, Placement.BOTTOM)
        )
        extras.toggle_area_right_requested.connect(
            lambda: self._toggle_area(workspace, Placement.RIGHT)
        )
        extras.minimize_requested.connect(self.showMinimized)
        extras.maximize_requested.connect(self._on_window_maximize_requested)
        extras.close_requested.connect(self.close)

    def _on_window_maximize_requested(self) -> None:
        if self.isFullScreen():
            self.showNormal()
        elif self.isMaximized():
            self.showFullScreen()
        else:
            self.showMaximized()
        self._update_window_control_state()

    def _toggle_window_maximized(self) -> None:
        """Toggle only maximized/restored for the Top Bar double-click."""
        if self.isFullScreen() or self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()
        self._update_window_control_state()

    def _install_top_bar_double_click_filter(self, workspace: Workspace) -> None:
        """Install the maximize gesture on the Workspace Top Bar tree."""
        top_widget = workspace.top_overlay().widget()
        for widget in (top_widget, *top_widget.findChildren(QWidget)):
            widget.installEventFilter(self._top_bar_double_click_filter)

    def _install_top_bar_drag_filter(self, top_bar: QWidget) -> None:
        """Install the window drag gesture on a Home-style top bar."""
        top_bar.installEventFilter(self._drag_filter)
        title = getattr(top_bar, "_title", None)
        if isinstance(title, QWidget):
            title.installEventFilter(self._drag_filter)

    def _update_window_control_state(self) -> None:
        if self.isFullScreen():
            icon_name = "window_restore"
            tooltip = self._tr("workspace.window.restore", "Restore")
        elif self.isMaximized():
            icon_name = "window_fullscreen"
            tooltip = self._tr("workspace.window.full_screen", "Full screen")
        else:
            icon_name = "window_maximize"
            tooltip = self._tr("workspace.window.maximize", "Maximize")

        icon = self._icon_provider.icon(icon_name)

        home = getattr(self, "_home", None)
        if home is not None:
            tb = home._top_bar_widget()
            if hasattr(tb, "_maximize_button"):
                self._set_window_control(tb._maximize_button, icon, tooltip)

        management = getattr(self, "_project_management", None)
        if management is not None:
            tb = management.top_bar()
            if hasattr(tb, "_maximize_button"):
                self._set_window_control(tb._maximize_button, icon, tooltip)

        if self._workspace is not None:
            right_segment = self._workspace.top_overlay().right_segment()
            extras = right_segment.findChild(ExtrasSegment)
            if extras and hasattr(extras, "_maximize_button"):
                self._set_window_control(extras._maximize_button, icon, tooltip)

    @staticmethod
    def _set_window_control(button: QPushButton, icon: QIcon, tooltip: str) -> None:
        button.setIcon(icon)
        button.setToolTip(tooltip)
        button.setAccessibleName(tooltip)

    def changeEvent(self, event: QEvent) -> None:  # noqa: N802
        super().changeEvent(event)
        if event.type() == QEvent.Type.WindowStateChange:
            self._update_window_control_state()
        if event.type() in (QEvent.Type.ActivationChange, QEvent.Type.WindowStateChange):
            self._clear_resize_cursor()

    def showEvent(self, event: QShowEvent) -> None:  # noqa: N802
        super().showEvent(event)
        self._ensure_resize_cursor_filter()

    def hideEvent(self, event: QHideEvent) -> None:  # noqa: N802
        self._clear_resize_cursor()
        super().hideEvent(event)

    def leaveEvent(self, event: QEvent) -> None:  # noqa: N802
        self._clear_resize_cursor()
        super().leaveEvent(event)

    def _ensure_resize_cursor_filter(self) -> None:
        window_handle = self.windowHandle()
        if window_handle is self._resize_cursor_window:
            return
        self._detach_resize_cursor_filter()
        with contextlib.suppress(RuntimeError):
            window_handle.installEventFilter(self._resize_cursor_filter)
            self._resize_cursor_window = window_handle

    def _detach_resize_cursor_filter(self) -> None:
        window = self._resize_cursor_window
        self._resize_cursor_window = None
        if window is None:
            return
        with contextlib.suppress(RuntimeError):
            window.removeEventFilter(self._resize_cursor_filter)

    @property
    def _scene_dirty(self) -> bool:
        """Whether the active Scene changed since the last successful save."""
        if (
            self._scene_provider is None
            or self._current_project_id is None
            or self._last_saved_revision is None
        ):
            return False
        return self._scene_provider.get_scene().revision != self._last_saved_revision

    def _start_autosave_timer(self) -> None:
        if self._autosave_timer is not None and (
            self._scene_provider is not None or self._material_session is not None
        ):
            self._autosave_timer.start()

    def _stop_autosave_timer(self) -> None:
        if self._autosave_timer is not None:
            self._autosave_timer.stop()

    def _on_autosave_tick(self) -> None:
        self._save_scene_if_dirty("autosave")
        if self._material_session is not None:
            try:
                self._material_session.save_if_dirty()
            except Exception:
                _logger.exception("Material autosave failed")

    def _save_scene_if_dirty(self, reason: str) -> bool:
        if (
            self._scene_provider is None
            or self._scene_persistence is None
            or self._current_project_id is None
            or self._last_saved_revision is None
        ):
            return False

        try:
            scene = self._scene_provider.get_scene()
            revision = scene.revision
            if revision == self._last_saved_revision:
                return False
            self._scene_persistence.save(scene)
        except Exception:
            _logger.exception(
                "Scene save failed for project %s during %s",
                self._current_project_id,
                reason,
            )
            return False

        self._last_saved_revision = revision
        _logger.debug(
            "Saved Scene revision %d for project %s during %s",
            revision,
            self._current_project_id,
            reason,
        )
        return True

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802
        self._clear_resize_cursor()
        self._detach_resize_cursor_filter()
        self._close_active_project()
        event.accept()

    def _on_top_bar_content_changed(self) -> None:
        if self._workspace is not None:
            self._workspace._schedule_layout_update()

    def _toggle_area(self, workspace: Workspace, placement: Placement) -> None:
        current = workspace.layout_state().is_visible(placement)
        workspace.set_area_visible(placement, not current)

    def _install_area_right_double_click(self, workspace: Workspace) -> None:
        """Install a double-click toggle on the Area Right widget.

        Double-clicking anywhere inside the Area Right (including over
        its hosted editors and tabs) toggles the area's visibility,
        offering a quick way to hide/show a docked editor such as the
        Material Editor without using the Top Bar toggle button.
        """
        widget = workspace.area_widget("area.right")
        if widget is None:
            return
        filter_ = AreaDoubleClickFilter(
            lambda: self._toggle_area(workspace, Placement.RIGHT),
            widget,
        )
        for target in (widget, *widget.findChildren(QWidget)):
            target.installEventFilter(filter_)

    def _on_home_clicked(self) -> None:
        self._close_active_project()
        self._stack.setCurrentWidget(self._home)
        self._home.refresh()

    def _close_active_project(self) -> None:
        if self._current_project_id is None or self._workspace is None:
            return

        self._stop_autosave_timer()
        self._save_scene_if_dirty("project close")
        if self._material_session is not None:
            try:
                self._material_session.close()
            except Exception:
                _logger.exception("Material session close failed")
        self._manager.close_project(self._actor, self._current_project_id)
        # Object handlers hold references to the project's Scene and
        # DomainObjectStore; unregister them before the project is
        # discarded so no stale dispatch can reach them.
        self._unregister_object_handlers()
        self._import_service = None
        self._selection_service = None
        if self._workspace_module_controller is not None:
            self._workspace_module_controller.dispose()
            self._workspace_module_controller = None
        self._stack.removeWidget(self._workspace)
        self._workspace.setParent(None)
        self._workspace.deleteLater()
        self._workspace = None
        self._current_project_id = None
        if self._scene_persistence is not None:
            self._scene_persistence.clear()
        self._last_saved_revision = None
        _logger.info("Workspace project session closed")

    def _build_import_service(self) -> None:
        if self._import_registry is None:
            return
        if self._scene_provider is None or self._command_dispatcher is None:
            return
        if self._task_manager is None:
            return
        scene = self._scene_provider.get_scene()
        if self._command_bus is not None and self._domain_object_store is not None:
            self._register_object_handlers(scene)
        self._import_service = ImportApplicationService(
            registry=self._import_registry,
            task_manager=self._task_manager,
            dispatch_command=self._command_dispatcher,
            scene_id=scene.scene_id,
        )
        _logger.info("Import service ready: scene_id=%s", scene.scene_id)

    def _register_object_handlers(self, scene: Scene) -> None:
        """Register Scene/DomainObjectStore mutation handlers on the bus.

        Kept independent of the import service so object mutations are
        available whenever a project is open, regardless of import setup.
        Handlers are unregistered on project close.
        """
        if self._command_bus is None or self._domain_object_store is None:
            return
        handlers: list[tuple[type[Command], CommandHandler[Any, Any]]] = [
            (
                ImportObjectCommand,
                ImportObjectHandler(scene=scene, store=self._domain_object_store),
            ),
            (RenameObjectCommand, RenameObjectHandler(store=self._domain_object_store)),
            (
                SetObjectVisibilityCommand,
                SetObjectVisibilityHandler(store=self._domain_object_store),
            ),
            (SetObjectLockCommand, SetObjectLockHandler(store=self._domain_object_store)),
            (
                SetObjectOpacityCommand,
                SetObjectOpacityHandler(store=self._domain_object_store),
            ),
            (SetObjectColorCommand, SetObjectColorHandler(store=self._domain_object_store)),
            (SetObjectTagsCommand, SetObjectTagsHandler(store=self._domain_object_store)),
            (
                DeleteObjectCommand,
                DeleteObjectHandler(scene=scene, store=self._domain_object_store),
            ),
            (
                RestoreObjectCommand,
                RestoreObjectHandler(scene=scene, store=self._domain_object_store),
            ),
            (ClearParentCommand, ClearParentHandler(scene=scene)),
            (SetParentCommand, SetParentHandler(scene=scene)),
            (
                CreateGroupCommand,
                CreateGroupHandler(scene=scene, store=self._domain_object_store),
            ),
            (
                DuplicateObjectCommand,
                DuplicateObjectHandler(scene=scene, store=self._domain_object_store),
            ),
            (
                TransformObjectCommand,
                TransformObjectHandler(scene=scene, store=self._domain_object_store),
            ),
        ]
        for command_type, handler in handlers:
            self._command_bus.register(command_type, handler)
        _logger.info("Object handlers registered: count=%d", len(handlers))

    def _unregister_object_handlers(self) -> None:
        """Unregister all object mutation handlers from the bus."""
        if self._command_bus is None:
            return
        for command_type in (
            ImportObjectCommand,
            RenameObjectCommand,
            SetObjectVisibilityCommand,
            SetObjectLockCommand,
            SetObjectOpacityCommand,
            SetObjectColorCommand,
            SetObjectTagsCommand,
            DeleteObjectCommand,
            RestoreObjectCommand,
            ClearParentCommand,
            SetParentCommand,
            CreateGroupCommand,
            DuplicateObjectCommand,
            TransformObjectCommand,
        ):
            self._command_bus.unregister(command_type)
        _logger.info("Object handlers unregistered")

    def _on_import_files_clicked(self) -> None:
        """Open the Unified Import Window and submit via the import service."""
        service = self._import_service
        registry = self._import_registry
        if service is None or registry is None:
            QMessageBox.information(
                self,
                self._tr("workspace.dialog.import_unavailable", "Import unavailable"),
                self._tr(
                    "workspace.dialog.import_unavailable_detail",
                    "Open a project before importing files.",
                ),
            )
            return
        project_id = self._current_project_id
        if project_id is None:
            return
        application_project_id = ImportProjectId(project_id.value)

        dialog = ImportObjectsDialog(
            project_id=application_project_id,
            registry=registry,
            translation_service=self._translation_service,
            icon_provider=self._icon_provider,
            parent=self,
        )
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        request = dialog.request()
        if request is None:
            return

        surface = TaskProgressSurface(parent=self)
        surface.reset()
        surface.show()

        def _handle_result(result: ImportResult) -> None:
            surface.on_result(result)
            self._on_import_result(result)

        handle = service.submit(
            request,
            on_progress=surface.on_progress,
            on_result=_handle_result,
            on_error=surface.on_error,
            on_cancel=surface.on_cancel,
        )
        surface.bind(handle)

    def _on_import_result(self, result: ImportResult) -> None:
        """Refresh every Scene-driven Editor after a successful import.

        Also performs auto-grouping: when multiple objects of the same
        subcategory are imported, creates an ObjectGroup to contain them.
        """
        if self._workspace is not None:
            self._workspace.refresh_scene_editors()
        object_ids = ", ".join(str(o.object_id) for o in result.imported_objects)
        _logger.info(
            "Import completed via MainWindow: object_ids=%s",
            object_ids,
        )

        # Auto-grouping: create ObjectGroup for multiple objects of same subcategory
        self._auto_group_imported_objects(result)

    def _auto_group_imported_objects(self, result: ImportResult) -> None:
        """Create ObjectGroup for imported objects sharing the same category.

        When multiple objects are imported with the same category (e.g.,
        "photographs"), they are grouped under a single ObjectGroup named
        after the category label (e.g., "Photographs").
        """
        if not result.imported_objects:
            return

        # Group imported objects by category
        objects_by_category: dict[str, list[ImportedObject]] = {}
        for imported_obj in result.imported_objects:
            category = imported_obj.classification.category
            objects_by_category.setdefault(category, []).append(imported_obj)

        # For each category with multiple objects, create a group
        for category, objects in objects_by_category.items():
            if len(objects) < 2:
                continue  # Only group when there are multiple objects

            # Get scene_id from the scene provider
            scene_id = self._get_active_scene_id()
            if not scene_id:
                _logger.warning("Cannot auto-group: no active scene")
                continue

            dispatcher = self._command_dispatcher
            if dispatcher is None:
                _logger.warning("Cannot auto-group: command dispatcher not available")
                continue

            # Generate group display name from category
            group_name = self._category_to_group_name(category)
            group_id = str(uuid.uuid4())

            # Create the group
            dispatcher.dispatch(
                CreateGroupCommand(
                    scene_id=scene_id,
                    group_id=group_id,
                    display_name=group_name,
                )
            )

            # Parent each imported object to the group
            for imported_obj in objects:
                dispatcher.dispatch(
                    SetParentCommand(
                        scene_id=scene_id,
                        child_id=str(imported_obj.object_id),
                        parent_id=group_id,
                    )
                )

            _logger.info(
                "Auto-created group: group_id=%s name=%s children=%d",
                group_id,
                group_name,
                len(objects),
            )

    def _get_active_scene_id(self) -> str | None:
        """Get the active scene ID from the scene provider."""
        if self._scene_provider is None:
            return None
        scene = self._scene_provider.get_scene()
        return scene.scene_id

    def _category_to_group_name(self, category: str) -> str:
        """Convert category identifier to a user-friendly group name.

        Uses translation service if available, otherwise uses known
        mappings or capitalizes.
        """
        # Map category to translation key (matches row_provider.py group_map)
        translation_key = f"object_list.group.{category}"
        fallback = category.capitalize()

        if self._translation_service is not None:
            try:
                return self._translation_service.tr(translation_key, fallback)
            except Exception:
                _logger.debug(
                    "Translation failed for key %s, using fallback",
                    translation_key,
                )
        return fallback

    def _on_import_stl_debug_clicked(self) -> None:
        from cranioz.domain.geometry.coordinate_frame import (  # noqa: PLC0415
            CoordinateFrame,
        )
        from cranioz.infrastructure.geometry.io.stl import (  # noqa: PLC0415
            StlReadError,
            read_stl,
        )

        workspace = self._workspace
        if workspace is None:
            return

        viewport = workspace.find_viewport_3d()
        if viewport is None:
            QMessageBox.warning(
                self,
                self._tr("workspace.dialog.stl_import_failed", "Failed to import_objets STL"),
                self._tr(
                    "workspace.dialog.no_viewport_3d",
                    "No 3D viewport in the scene. Run the main_window with "
                    "CRANIOZ_DEBUG_MESH=1 to open the 3D viewport editor, "
                    "or open a project with the TomographyEditor.",
                ),
            )
            return

        scene_provider = self._scene_provider
        object_store = self._domain_object_store
        if scene_provider is None or object_store is None:
            QMessageBox.critical(
                self,
                self._tr("workspace.dialog.stl_import_failed", "Failed to import_objets STL"),
                self._tr(
                    "workspace.dialog.scene_unavailable",
                    "The Scene or the DomainObjectStore is not available. "
                    "Open a project before importing files.",
                ),
            )
            return

        path, _ = QFileDialog.getOpenFileName(
            self,
            self._tr("workspace.dialog.select_stl_file", "Select STL file"),
            "",
            self._tr("workspace.dialog.stl_filter", "STL (*.stl);;;All files (*)"),
        )
        if not path:
            return

        try:
            mesh = read_stl(
                path,
                unit_scale=1.0,
                coordinate_frame=CoordinateFrame.identity(),
            )
        except StlReadError as exc:
            QMessageBox.critical(
                self,
                self._tr("workspace.dialog.stl_import_failed", "Failed to import_objets STL"),
                str(exc),
            )
            return

        object_id = f"mesh-{uuid.uuid4().hex[:8]}"
        scene = scene_provider.get_scene()
        object_store.add(object_id, mesh)
        scene.add_object(object_id)

        workspace.refresh_scene_editors()
        _logger.info(
            "Loaded debug STL %s as %s: Mesh(vertices=%d, faces=%d)",
            path,
            object_id,
            mesh.vertex_count,
            mesh.face_count,
        )

    # ----- HomePage action handlers (placeholders) -------------------

    def _on_new_project_requested(self) -> None:
        self._show_future_feature(
            "workspace.placeholder.new_project",
            "New project",
            "Bloco 8 (Patient Module)",
        )

    def _on_manage_projects_requested(self) -> None:
        self._management_return_widget = self._stack.currentWidget()
        self._project_management.refresh()
        self._stack.setCurrentWidget(self._project_management)
        _logger.info("Project management page opened")

    def _on_project_management_back_requested(self) -> None:
        target = self._management_return_widget
        if target is None or target is self._project_management:
            target = self._home
        self._stack.setCurrentWidget(target)
        self._management_return_widget = None

    def _on_remove_projects_requested(self, project_ids: object) -> None:
        if not isinstance(project_ids, tuple) or not project_ids:
            return

        count = len(project_ids)
        _logger.info("Project removal requested: count=%d", count)
        reply = QMessageBox.question(
            self,
            self._tr(
                "homepage.project_management.confirm_remove_title",
                "Remove projects?",
            ),
            self._tr(
                "homepage.project_management.confirm_remove_body",
                "Remove {count} selected project(s)? This action cannot be undone.",
                count=count,
            ),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        failures: list[str] = []
        for project_id in project_ids:
            if not isinstance(project_id, ProjectId):
                continue
            try:
                self._manager.delete_project(self._actor, project_id)
            except ProjectError as exc:
                failures.append(f"{project_id.value}: {exc}")

        self._home.refresh()
        self._project_management.refresh()

        if failures:
            QMessageBox.critical(
                self,
                self._tr(
                    "homepage.project_management.remove_failed_title",
                    "Could not remove projects",
                ),
                "\n".join(failures),
            )
        else:
            _logger.info("Projects removed: count=%d", count)

    def _on_export_projects_requested(self, _project_ids: object) -> None:
        self._show_future_feature(
            "homepage.project_management.export_projects",
            "Export project",
            "Phase 8",
        )

    def _on_import_projects_requested(self) -> None:
        self._show_future_feature(
            "homepage.project_management.import_projects",
            "Import project",
            "Phase 8",
        )

    def _on_manage_flows_requested(self) -> None:
        self._show_future_feature(
            "workspace.placeholder.manage_flows",
            "Manage flows",
            "Bloco 9 (Flow Catalog)",
        )

    def _on_settings_requested(self) -> None:
        if self._configuration_manager is None or self._configuration_context is None:
            _logger.warning("Settings requested but the configuration subsystem is unavailable")
            return
        if self._workspace is not None and self._current_project_id is not None:
            try:
                self._workspace.load_spec(WORKSPACE_SPEC_SETTINGS)
                self._workspace.set_area_visible(Placement.RIGHT, True)
            except Exception:
                _logger.exception("Failed to open the Workspace Settings Editor")
            return
        dialog = SettingsDialog(
            icon_provider=self._icon_provider,
            configuration_manager=self._configuration_manager,
            configuration_context=self._configuration_context,
            parent=self,
        )
        view = dialog.configuration_view
        view.state_changed.connect(self._theme_service.sync_from_configuration)
        try:
            dialog.exec()
        finally:
            with contextlib.suppress(RuntimeError, TypeError):
                view.state_changed.disconnect(self._theme_service.sync_from_configuration)
            self._theme_service.sync_from_configuration()

    def _on_help_requested(self) -> None:
        self._show_future_feature(
            "workspace.placeholder.help",
            "Help",
            "piece 7.6d (Documentation)",
        )

    def _on_logs_requested(self) -> None:
        handler = self._qt_log_handler
        if handler is None:
            return

        if self._logs_dialog is None:
            self._logs_dialog = LogsDialog(
                handler,
                translation_service=self._translation_service,
                icon_provider=self._icon_provider,
                parent=self,
            )

        self._logs_dialog.show()
        self._logs_dialog.raise_()
        self._logs_dialog.activateWindow()

    def _on_community_requested(self) -> None:
        self._show_future_feature(
            "workspace.placeholder.community",
            "Community",
            "a future piece",
        )

    def _on_library_requested(self) -> None:
        self._show_future_feature(
            "workspace.placeholder.library",
            "Object library",
            "a future piece",
        )

    def _on_news_requested(self) -> None:
        self._show_future_feature(
            "workspace.placeholder.news",
            "News",
            "a future piece",
        )

    def _on_feedback_requested(self) -> None:
        self._show_future_feature(
            "workspace.placeholder.feedback",
            "Suggest improvements",
            "a future piece",
        )

    def _on_contribute_requested(self) -> None:
        self._show_future_feature(
            "workspace.placeholder.contribute",
            "Contribute",
            "a future piece",
        )

    # ----- i18n ------------------------------------------------------

    def _tr(self, key: str, source: str, **params: object) -> str:
        if self._translation_service is None:
            try:
                return source.format(**params) if params else source
            except (KeyError, IndexError, ValueError):
                return source
        return self._translation_service.tr(key, source, **params)

    def _show_future_feature(
        self,
        title_key: str,
        title_source: str,
        piece: str,
    ) -> None:
        QMessageBox.information(
            self,
            self._tr(title_key, title_source),
            self._tr(
                "workspace.placeholder.available_after_piece",
                "Available after {piece}.",
                piece=piece,
            ),
        )

    # ----- Convenience for tests -------------------------------------

    def home(self) -> HomePage:
        return self._home

    def project_management(self) -> ProjectManagementPage:
        return self._project_management

    def current_workspace(self) -> Workspace | None:
        return self._workspace

    def current_project_id(self) -> ProjectId | None:
        return self._current_project_id

    def import_registry(self) -> ImportRegistry | None:
        return self._import_registry

    def import_service(self) -> ImportApplicationService | None:
        return self._import_service


# ----- Task definition (module-level for picklability) --------------


class _LoadFlowsTask:
    def __init__(self, flow_catalog: FlowCatalog) -> None:
        self._flow_catalog = flow_catalog

    def run(
        self,
        progress: Callable[[float], None],
        cancel_token: CancelToken,
    ) -> tuple[FlowDefinition, ...]:
        progress(0.0)
        cancel_token.raise_if_cancelled()
        definitions = tuple(self._flow_catalog.list_definitions())
        cancel_token.raise_if_cancelled()
        progress(1.0)
        return definitions
