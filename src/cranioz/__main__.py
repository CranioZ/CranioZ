"""CranioZ main_window entry point.

Boot sequence:
1. Load configuration.
2. Configure logging.
3. Configure QSurfaceFormat (VTK needs compatibility profile).
4. Create the QApplication.
5. Initialize main_window paths.
6. Initialize shared services (EventBus, CommandBus, CommandStack,
   CommandExecutor, TaskManager, TelemetrySink, ModuleRegistry).
7. Initialize the project subsystem.
8. Build the configuration subsystem and migrate legacy user settings.
9. Initialize the UI registries (editors, tools_properties) and the theme service.
10. Compile and apply the theme (QSS) before the first window.
11. Create and show the MainWindow.
12. Start the Qt event loop.
"""

from __future__ import annotations

# Standard Library
import getpass
import logging
import logging.config
import os
from pathlib import Path
from typing import cast

# Third-Party Libraries
import vtk
import yaml
from PySide6.QtCore import Qt
from PySide6.QtGui import QSurfaceFormat
from PySide6.QtWidgets import QApplication, QMessageBox

# ----- VTK / OpenGL configuration (CRITICAL: Must run before QApplication) -----
# VTK 9 + PySide6 on Windows requires OpenGL 2.1 Compatibility Profile to avoid
# white screens or crashes. Do not move below QApplication creation.

vtk.vtkObject.GlobalWarningDisplayOff()
os.environ.setdefault("VTK_DEFAULT_OPENGL_WINDOW", "vtkWin32OpenGLRenderWindow")

QApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)

_fmt = QSurfaceFormat()
_fmt.setDepthBufferSize(24)
_fmt.setStencilBufferSize(8)
_fmt.setVersion(2, 1)
_fmt.setProfile(QSurfaceFormat.OpenGLContextProfile.CompatibilityProfile)
QSurfaceFormat.setDefaultFormat(_fmt)

# =====================================================================
# Local Imports (cranioz.*)
# =====================================================================
# The E402 suppression comments are required: these imports intentionally
# appear after the QSurfaceFormat configuration above, which must run
# before any Qt object is created. Do not move them above that block.

# --- Application Layer (Commands, Events, Flows, Projects, Scene) ---
from cranioz import __version__  # noqa: E402
from cranioz.application.commands.executor import CommandExecutor  # noqa: E402
from cranioz.application.commands.in_memory_bus import InMemoryCommandBus  # noqa: E402
from cranioz.application.commands.stack import InMemoryCommandStack  # noqa: E402
from cranioz.application.commands.transaction import (  # noqa: E402
    InMemoryTransactionManager,
)
from cranioz.application.configuration import (  # noqa: E402
    ConfigurationCommitted,
    ConfigurationContext,
    ConfigurationManager,
)
from cranioz.application.event_bus import EventBus  # noqa: E402
from cranioz.application.events import EventBusAdapter  # noqa: E402
from cranioz.application.flows.catalog import FlowCatalog  # noqa: E402

# --- Importing ---
from cranioz.application.importing.contracts import HandlerId  # noqa: E402
from cranioz.application.importing.definitions.loader import load_categories  # noqa: E402
from cranioz.application.importing.handlers.document import DocumentImportHandler  # noqa: E402
from cranioz.application.importing.handlers.image_2d import Image2DImportHandler  # noqa: E402
from cranioz.application.importing.handlers.mesh import MeshImportHandler  # noqa: E402
from cranioz.application.importing.handlers.other import OtherVolumeImportHandler  # noqa: E402
from cranioz.application.importing.handlers.volume import VolumeImportHandler  # noqa: E402
from cranioz.application.importing.handlers.vti import VtiImportHandler  # noqa: E402
from cranioz.application.importing.registry import ImportRegistry  # noqa: E402
from cranioz.application.professional import (  # noqa: E402
    ProfessionalService,
    UpdateProfessionalProfileCommand,
    UpdateProfessionalProfileHandler,
)
from cranioz.application.project.access_policy import (  # noqa: E402
    AllowAllProjectAccessPolicy,
)
from cranioz.application.project.catalog import ProjectCatalog  # noqa: E402
from cranioz.application.project.in_memory_index import InMemoryProjectIndex  # noqa: E402
from cranioz.application.project.index_synchronizer import (  # noqa: E402
    ProjectIndexSynchronizer,
    SynchronizedProjectIndex,
)
from cranioz.application.project.manager import ProjectManager  # noqa: E402
from cranioz.config.loader import ConfigurationLoader  # noqa: E402
from cranioz.config.schema import Config  # noqa: E402

# --- Domain Layer ---
from cranioz.domain.scene.domain_object_store import DomainObjectStore  # noqa: E402

# --- Editors ---
from cranioz.editors.builtin.material import MaterialEditor  # noqa: E402
from cranioz.editors.builtin.object_list import ObjectListEditor  # noqa: E402
from cranioz.editors.builtin.object_properties import ObjectPropertiesEditor  # noqa: E402
from cranioz.editors.builtin.professional import (  # noqa: E402
    PROFESSIONAL_QUERIES_EXTRA,
    PROFESSIONAL_SETTINGS_EXTRA,
    ProfessionalEditor,
    ProfessionalEditorSettings,
)
from cranioz.editors.builtin.settings import (  # noqa: E402
    CONFIGURATION_CONTEXT_EXTRA,
    CONFIGURATION_MANAGER_EXTRA,
    MODULE_REGISTRY_EXTRA,
    SETTINGS_EDITOR_ID,
    SettingsEditor,
)
from cranioz.editors.builtin.tomography.editor import TomographyEditor  # noqa: E402
from cranioz.editors.builtin.viewport_3d import Viewport3DEditor  # noqa: E402
from cranioz.editors.core.editor.editor_catalog import EditorCatalog  # noqa: E402
from cranioz.editors.core.editor.editor_metadata import (  # noqa: E402
    EDITOR_CATEGORIES,
    EDITOR_COMPATIBILITY,
    EDITOR_DESCRIPTIONS,
    EDITOR_TAGS,
    EDITOR_TITLES,
    MATERIAL_EDITOR_ID,
    OBJECT_PROPERTIES_EDITOR_ID,
    VIEWPORT_3D_EDITOR_ID,
)
from cranioz.editors.core.editor.editor_registry import EditorRegistry  # noqa: E402

# --- Infrastructure: Application paths, settings, flows, i18n ---
from cranioz.infrastructure.app.app_path_resolver import (  # noqa: E402
    AppPathInaccessible,
    AppPathResolver,
)
from cranioz.infrastructure.configuration import (  # noqa: E402
    FilesystemConfigurationStoreProvider,
)
from cranioz.infrastructure.flows.filesystem_flow_repository import (  # noqa: E402
    FilesystemFlowRepository,
)
from cranioz.infrastructure.i18n.catalog_loader import CatalogLoader  # noqa: E402
from cranioz.infrastructure.i18n.catalog_registry import (  # noqa: E402
    TranslationCatalogRegistry,
)
from cranioz.infrastructure.i18n.instance import (  # noqa: E402
    configure as configure_translation,
)
from cranioz.infrastructure.i18n.translation_service import (  # noqa: E402
    CatalogTranslationService,
)
from cranioz.infrastructure.material.filesystem_persistence import (  # noqa: E402
    FilesystemMaterialPersistence,
)
from cranioz.infrastructure.professional import (  # noqa: E402
    ProfessionalDatabase,
    SqliteProfessionalRepository,
)
from cranioz.infrastructure.project.filesystem_project_repository import (  # noqa: E402
    FilesystemProjectRepository,
)
from cranioz.infrastructure.scene.filesystem_scene_provider import (  # noqa: E402
    FilesystemSceneProvider,
)
from cranioz.infrastructure.settings.legacy_migration import (  # noqa: E402
    migrate_legacy_settings,
)
from cranioz.infrastructure.tasks.qt_task_manager import QtTaskManager  # noqa: E402
from cranioz.infrastructure.telemetry.logging_sink import (  # noqa: E402
    LoggingTelemetrySink,
)

# --- Modules ---
from cranioz.modules.builtin import BUILTIN_MANIFESTS  # noqa: E402
from cranioz.modules.core.registry import (  # noqa: E402
    InMemoryModuleRegistry,
)
from cranioz.settings.preferences import builtin_setting_definitions  # noqa: E402

# --- UI: Icons, Main Window, Theme, Tools ---
from cranioz.ui.diagnostics import QtLogHandler  # noqa: E402
from cranioz.ui.icons import (  # noqa: E402
    SvgIconProvider,
    UnicodeIconProvider,
    app_icon,
    default_svg_icons_root,
)
from cranioz.ui.main_window import MainWindow  # noqa: E402
from cranioz.ui.theme import ThemeMode, ThemeService  # noqa: E402
from cranioz.ui.tools.builtin.log_tool import LogTool  # noqa: E402
from cranioz.ui.tools.builtin.toggle_tool import ToggleTool  # noqa: E402
from cranioz.ui.tools.registry.tool_registry import ToolRegistry  # noqa: E402

_logger = logging.getLogger(__name__)

_APPLICATION_CONFIGURATION_ID = "cranioz"
_DEFAULT_LOGGING_CONFIG = Path(__file__).parent / "config" / "defaults" / "logging.yaml"


# ----- Helpers -------------------------------------------------------


def _configure_logging(config: Config) -> None:
    if _DEFAULT_LOGGING_CONFIG.exists():
        with _DEFAULT_LOGGING_CONFIG.open("r", encoding="utf-8") as fh:
            logging.config.dictConfig(yaml.safe_load(fh))
    logging.getLogger().setLevel(config.logging.level)


def _resolve_actor() -> str:
    try:
        return getpass.getuser()
    except Exception:
        return "local-user"


def _build_shared_services(
    event_bus: EventBus,
) -> tuple[
    InMemoryCommandBus,
    CommandExecutor,
    QtTaskManager,
    LoggingTelemetrySink,
    EventBusAdapter,
    InMemoryModuleRegistry,
]:
    """Build the shared main_window services (bus, stack, tasks, ...)."""
    command_bus = InMemoryCommandBus()
    _logger.debug("Command bus initialized: %r", command_bus)

    command_stack = InMemoryCommandStack()
    transaction_manager = InMemoryTransactionManager()
    command_dispatcher = CommandExecutor(
        command_bus=command_bus,
        command_stack=command_stack,
        event_bus=event_bus,
        transaction_manager=transaction_manager,
    )
    _logger.debug("CommandDispatcher initialized: %r", command_dispatcher)

    task_manager = QtTaskManager()
    telemetry = LoggingTelemetrySink()
    _logger.debug(
        "TaskManager initialized (QtTaskManager); TelemetrySink initialized (LoggingTelemetrySink)"
    )

    event_bus_adapter = EventBusAdapter(event_bus)
    _logger.debug("EventBusAdapter initialized: %r", event_bus_adapter)

    module_registry = InMemoryModuleRegistry()
    for manifest in BUILTIN_MANIFESTS:
        module_registry.register(manifest)
    _logger.debug("ModuleRegistry initialized: %r", module_registry)

    return (
        command_bus,
        command_dispatcher,
        task_manager,
        telemetry,
        event_bus_adapter,
        module_registry,
    )


def _build_import_registry() -> ImportRegistry:
    """Load packaged import definitions and register the shared handlers.

    Handlers are explicit (import_objects.md §6.1). ``scans.mesh`` and
    ``volume.dicom`` are operational with real readers; the remaining
    categories are enabled with minimal placeholder handlers so they
    appear in the import tree and can be committed as placeholder
    objects until real readers exist.
    """
    return ImportRegistry(
        categories=load_categories(),
        handlers={
            HandlerId("scans.mesh"): MeshImportHandler(),
            HandlerId("volume.dicom"): VolumeImportHandler(),
            HandlerId("volume.vti"): VtiImportHandler(),
            HandlerId("volume.other"): OtherVolumeImportHandler(),
            HandlerId("meshes.mesh"): MeshImportHandler(),
            HandlerId("teeth.mesh"): MeshImportHandler(),
            HandlerId("facial_implants.mesh"): MeshImportHandler(),
            HandlerId("dental_implants.implants"): MeshImportHandler(),
            HandlerId("articulators.mesh"): MeshImportHandler(),
            HandlerId("radiographs.image_2d"): Image2DImportHandler(
                accepted_formats=("png", "jpg")
            ),
            HandlerId("photographs.image_2d"): Image2DImportHandler(
                accepted_formats=("png", "jpg")
            ),
            HandlerId("graphics.document"): DocumentImportHandler(accepted_formats=("pdf",)),
        },
    )


def _build_project_subsystem(
    app_paths: AppPathResolver,
    event_bus: EventBus,
) -> tuple[ProjectCatalog, ProjectManager]:
    """Build the project subsystem (repository, index, catalog, manager).

    ADR-0016: the catalog reads via a synchronized index. The index
    is bootstrapped here, on the synchronous call stack, before the
    catalog (and therefore the Home Page) can query it.
    """
    repository = FilesystemProjectRepository(
        projects_root=app_paths.projects_root,
    )

    raw_index = InMemoryProjectIndex()
    synchronizer = ProjectIndexSynchronizer(raw_index, repository, event_bus)
    synchronizer.start()
    index = SynchronizedProjectIndex(raw_index, synchronizer)

    catalog = ProjectCatalog(index=index)
    manager = ProjectManager(
        repository=repository,
        event_bus=event_bus,
        access_policy=AllowAllProjectAccessPolicy(),
    )
    return catalog, manager


def _build_scene_subsystem(
    app_paths: AppPathResolver,
) -> tuple[FilesystemSceneProvider, DomainObjectStore]:
    """Build the Scene provider and the DomainObjectStore."""
    scene_provider = FilesystemSceneProvider(projects_root=app_paths.projects_root)
    domain_object_store = DomainObjectStore()
    _logger.debug("SceneProvider initialized: %r", scene_provider)
    _logger.debug("DomainObjectStore initialized: %r", domain_object_store)
    return scene_provider, domain_object_store


def _build_ui_registries() -> tuple[EditorRegistry, ToolRegistry]:
    """Build the UI registries (editors, tools_properties)."""
    editor_registry = EditorRegistry()
    editor_registry.register("editor.professional", ProfessionalEditor)
    editor_registry.register("editor.object_list", ObjectListEditor)
    editor_registry.register(OBJECT_PROPERTIES_EDITOR_ID, ObjectPropertiesEditor)
    editor_registry.register(MATERIAL_EDITOR_ID, MaterialEditor)
    editor_registry.register("editor.tomography", TomographyEditor)
    editor_registry.register(VIEWPORT_3D_EDITOR_ID, Viewport3DEditor)
    editor_registry.register(SETTINGS_EDITOR_ID, SettingsEditor)

    tool_registry = ToolRegistry()
    tool_registry.register("tool.log", LogTool)
    tool_registry.register("tool.toggle", ToggleTool)

    return editor_registry, tool_registry


def _build_editor_catalog(editor_registry: EditorRegistry) -> EditorCatalog:
    """Build the user-facing Editor catalog from the default metadata."""
    return EditorCatalog(
        editor_registry,
        compatibility=EDITOR_COMPATIBILITY,
        categories=EDITOR_CATEGORIES,
        titles=EDITOR_TITLES,
        descriptions=EDITOR_DESCRIPTIONS,
        tags=EDITOR_TAGS,
    )


def _build_professional_service(
    app_paths: AppPathResolver,
    command_bus: InMemoryCommandBus,
) -> ProfessionalService | None:
    """Build the Professional profile service without blocking app startup."""
    try:
        database = ProfessionalDatabase(app_paths.professional_database_path())
        service = ProfessionalService(SqliteProfessionalRepository(database))
        command_bus.register(
            UpdateProfessionalProfileCommand,
            UpdateProfessionalProfileHandler(service),
        )
    except Exception:
        _logger.exception("cannot initialize Professional profile storage")
        return None
    return service


def _build_configuration_subsystem(
    app_paths: AppPathResolver,
    event_bus_adapter: EventBusAdapter,
) -> tuple[ConfigurationManager, ConfigurationContext]:
    """Build the configuration manager, register definitions, and return context."""
    provider = FilesystemConfigurationStoreProvider(
        settings_root=app_paths.settings_root,
        projects_root=app_paths.projects_root,
    )
    configuration = ConfigurationManager(
        store_provider=provider,
        event_publisher=event_bus_adapter.create_publisher(),
    )
    for definition in builtin_setting_definitions():
        configuration.register_definition(definition)
    context = ConfigurationContext(application_id=_APPLICATION_CONFIGURATION_ID)
    _logger.debug(
        "ConfigurationManager initialized with %d definitions (context=%r)",
        len(configuration.list_definitions()),
        context,
    )
    return configuration, context


def _migrate_legacy_user_settings(
    app_paths: AppPathResolver,
    configuration: ConfigurationManager,
    context: ConfigurationContext,
) -> None:
    """Import legacy ``settings.json`` once without blocking startup on failure."""
    legacy_path = app_paths.user_settings_path()
    try:
        migrate_legacy_settings(
            legacy_path=legacy_path,
            manager=configuration,
            context=context,
        )
    except Exception:
        _logger.exception(
            "legacy settings migration failed for %s; leaving it untouched",
            legacy_path,
        )


def _build_theme_service(
    config: Config,
    configuration_manager: ConfigurationManager,
    configuration_context: ConfigurationContext,
    event_bus: EventBus,
) -> ThemeService:
    """Build the theme service and subscribe it to committed configuration events.

    ``config.app.theme`` is the *initial default* used when
    ``appearance.theme_mode`` is absent from the user configuration. Once
    the user chooses a theme, the persisted value wins.
    """
    try:
        default_mode = ThemeMode(config.app.theme.lower())
    except ValueError:
        default_mode = ThemeMode.DARK
        _logger.warning(
            "unknown theme %r in app.json; falling back to %s",
            config.app.theme,
            default_mode.value,
        )
    service = ThemeService(
        configuration_manager=configuration_manager,
        configuration_context=configuration_context,
        default_mode=default_mode,
    )
    event_bus.subscribe(
        ConfigurationCommitted,
        service.on_configuration_committed,
    )
    return service


def _build_flow_catalog(app_paths: AppPathResolver) -> FlowCatalog:
    """Build the flow catalog from the filesystem."""
    flow_repository = FilesystemFlowRepository(
        flows_root=app_paths.flows_root,
    )
    flow_catalog = FlowCatalog(repository=flow_repository)
    _logger.debug("FlowCatalog initialized: %r", flow_catalog)
    return flow_catalog


def _build_translation_service(config: Config) -> CatalogTranslationService:
    translations_root = Path(__file__).parent / "translations"
    loader = CatalogLoader(translations_root)
    registry = TranslationCatalogRegistry(loader)
    service = CatalogTranslationService(registry, language=config.app.language)
    configure_translation(service)
    return service


def _shutdown_qt_log_handler(
    handler: QtLogHandler,
    task_manager: QtTaskManager | None,
) -> None:
    """Detach the diagnostic handler before stopping the Qt task system."""
    logging.getLogger().removeHandler(handler)
    if task_manager is not None:
        task_manager.shutdown()
    handler.close()


# ----- Main ----------------------------------------------------------


def main() -> int:
    config = ConfigurationLoader().load()
    translation_service = _build_translation_service(config)
    _configure_logging(config)
    qt_log_handler = QtLogHandler()
    logging.getLogger().addHandler(qt_log_handler)
    _logger.info("CranioZ %s starting", __version__)

    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    else:
        _logger.warning(
            "QApplication already exists; QSurfaceFormat and "
            "AA_ShareOpenGLContexts were not applied. VTK may fail "
            "to create an OpenGL context."
        )
    # ``QApplication.instance()`` is typed as ``QCoreApplication | None``
    # by the PySide6 stubs, but at runtime it always returns the concrete
    # ``QApplication`` created above (or None). Narrow the type so mypy
    # accepts ``setWindowIcon`` (a QGuiApplication/QApplication method,
    # not a QCoreApplication one).
    app = cast(QApplication, app)
    app.setWindowIcon(app_icon())

    # ----- Application paths -----------------------------------------
    app_paths = AppPathResolver()
    try:
        app_paths.initialize(config.paths)
    except AppPathInaccessible as exc:
        _logger.exception("cannot initialize main_window paths")
        QMessageBox.critical(
            None,
            translation_service.tr(
                "core.errors.startup_failed.title",
                "CranioZ cannot start",
            ),
            translation_service.tr(
                "core.errors.startup_failed.paths",
                "The main_window paths could not be initialized:\n\n{detail}",
                detail=exc,
            ),
        )
        _shutdown_qt_log_handler(qt_log_handler, None)
        return 1
    _logger.info("Projects root: %s", app_paths.projects_root)

    # ----- Shared services -------------------------------------------
    event_bus = EventBus()
    _logger.debug("Event bus initialized: %r", event_bus)

    (
        command_bus,
        command_dispatcher,
        task_manager,
        telemetry,
        event_bus_adapter,
        _module_registry,
    ) = _build_shared_services(event_bus)

    # ----- Import subsystem ------------------------------------------
    import_registry = _build_import_registry()
    _logger.debug("Import registry initialized: %r", import_registry)

    # ----- Project subsystem -----------------------------------------
    catalog, manager = _build_project_subsystem(app_paths, event_bus)

    # ----- Scene -----------------------------------------------------
    scene_provider, domain_object_store = _build_scene_subsystem(app_paths)
    material_persistence = FilesystemMaterialPersistence(
        projects_root=app_paths.projects_root,
    )

    # ----- User configuration (owner-scoped documents) ---------------
    configuration, configuration_context = _build_configuration_subsystem(
        app_paths,
        event_bus_adapter,
    )
    _migrate_legacy_user_settings(app_paths, configuration, configuration_context)

    # ----- Professional profile --------------------------------------
    professional_service = _build_professional_service(app_paths, command_bus)
    professional_settings = ProfessionalEditorSettings(
        configuration_manager=configuration,
        configuration_context=configuration_context,
    )
    editor_context_extras: dict[str, object] = {
        PROFESSIONAL_SETTINGS_EXTRA: professional_settings,
        CONFIGURATION_MANAGER_EXTRA: configuration,
        CONFIGURATION_CONTEXT_EXTRA: configuration_context,
        MODULE_REGISTRY_EXTRA: _module_registry,
    }
    if professional_service is not None:
        editor_context_extras[PROFESSIONAL_QUERIES_EXTRA] = professional_service

    # ----- UI services ------------------------------------------------
    editor_registry, tool_registry = _build_ui_registries()
    editor_catalog = _build_editor_catalog(editor_registry)
    theme_service = _build_theme_service(
        config,
        configuration,
        configuration_context,
        event_bus,
    )
    theme_service.compiler().apply(theme_service.compiled())
    icon_provider = SvgIconProvider(
        theme_service=theme_service,
        icons_root=default_svg_icons_root(),
        fallback_provider=UnicodeIconProvider(theme_service),
    )
    _logger.debug("ThemeService initialized and applied: %r", theme_service)
    actor = _resolve_actor()

    # ----- Flows ------------------------------------------------------
    flow_catalog = _build_flow_catalog(app_paths)

    # ----- Main window ------------------------------------------------
    window = MainWindow(
        catalog=catalog,
        manager=manager,
        actor=actor,
        editor_registry=editor_registry,
        editor_catalog=editor_catalog,
        tool_registry=tool_registry,
        theme_service=theme_service,
        icon_provider=icon_provider,
        task_manager=task_manager,
        telemetry=telemetry,
        flow_catalog=flow_catalog,
        command_dispatcher=command_dispatcher,
        command_bus=command_bus,
        scene_provider=scene_provider,
        scene_persistence=scene_provider,
        material_persistence=material_persistence,
        domain_object_store=domain_object_store,
        translation_service=translation_service,
        editor_context_extras=editor_context_extras,
        qt_log_handler=qt_log_handler,
        import_registry=import_registry,
        configuration_manager=configuration,
        configuration_context=configuration_context,
    )
    window.show()

    _logger.info("Boot complete; MainWindow shown (actor=%r)", actor)
    exit_code = app.exec()
    _logger.info("Qt event loop exited; shutting down TaskManager")
    _shutdown_qt_log_handler(qt_log_handler, task_manager)
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
