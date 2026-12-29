"""Shared pytest fixtures for CranioZ tests."""

# Standard Library
import contextlib
import logging
import os
from collections.abc import Callable, Iterator
from typing import Any

# Third-Party Libraries
import pytest
from PySide6.QtCore import Qt
from PySide6.QtGui import QSurfaceFormat
from PySide6.QtWidgets import QApplication
from pytestqt.qtbot import QtBot

# VTK 9 reports every failed wglMakeCurrent as an error. During tests,
# VTK render windows are created and destroyed rapidly, which triggers
# these spurious reports. They do not affect test outcomes; silence them.
# Keep the variable settable from the shell for debugging.
os.environ.setdefault("VTK_REPORT_OPENGL_ERRORS", "0")

try:
    import vtkmodules.qt

    vtkmodules.qt.QVTKRWIBase = "QOpenGLWidget"
    from vtkmodules.qt.QVTKRenderWindowInteractor import (
        QVTKRenderWindowInteractor,
    )

    _HAS_VTK = True
except ImportError:  # pragma: no cover - VTK is optional
    QVTKRenderWindowInteractor = None  # type: ignore[assignment,misc]
    _HAS_VTK = False

try:
    import shiboken6
except ImportError:  # pragma: no cover
    shiboken6 = None

# =====================================================================
# Local Imports (cranioz.*)
# =====================================================================

# --- Application Layer (Commands, Events, Flows, and Projects) ---
from cranioz.application.commands.executor import CommandExecutor
from cranioz.application.commands.in_memory_bus import InMemoryCommandBus
from cranioz.application.commands.stack import InMemoryCommandStack
from cranioz.application.commands.transaction import (
    InMemoryTransactionManager,
)
from cranioz.application.configuration import (
    ConfigurationContext,
    ConfigurationManager,
)
from cranioz.application.event_bus import EventBus
from cranioz.application.project.access_policy import (
    AllowAllProjectAccessPolicy,
)
from cranioz.application.project.catalog import ProjectCatalog
from cranioz.application.project.in_memory_index import InMemoryProjectIndex
from cranioz.application.project.in_memory_repository import (
    InMemoryProjectRepository,
)
from cranioz.application.project.index_synchronizer import (
    ProjectIndexSynchronizer,
    SynchronizedProjectIndex,
)
from cranioz.application.project.manager import ProjectManager
from cranioz.application.scene.scene_provider import InMemorySceneProvider

# --- Domain Layer ---
from cranioz.config.schema import SettingDefinition
from cranioz.domain.patient.value_objects.patient_id import PatientId
from cranioz.domain.project.project_id import ProjectId
from cranioz.domain.scene.domain_object_store import DomainObjectStore
from cranioz.editors.builtin.tomography.editor import TomographyEditor
from cranioz.editors.core.editor.editor_catalog import EditorCatalog
from cranioz.editors.core.editor.editor_registry import EditorRegistry

# --- Infrastructure & Configuration (Settings, Workspace, Themes, etc.) ---
from cranioz.infrastructure.configuration import InMemoryConfigurationStoreProvider
from cranioz.settings.preferences import builtin_setting_definitions

# --- User Interface: Icons ---
from cranioz.ui.icons.provider import IconProvider
from cranioz.ui.icons.svg import SvgIconProvider, default_svg_icons_root
from cranioz.ui.icons.unicode import UnicodeIconProvider

# --- User Interface: Main Window ---
from cranioz.ui.main_window import MainWindow

# --- User Interface: Themes ---
from cranioz.ui.theme.service import ThemeService
from cranioz.ui.theme.tokens import ThemeMode

# --- User Interface: Tools & Toolbars ---
from cranioz.ui.toolbars.specification import (
    ToolbarOrientation,
    ToolbarSpec,
    ToolbarVisibilityMode,
)
from cranioz.ui.tools.builtin.log_tool import LogTool
from cranioz.ui.tools.builtin.toggle_tool import ToggleTool
from cranioz.ui.tools.registry.tool_registry import ToolRegistry

# --- User Interface: Workspace ---
from cranioz.ui.workspace.workspace_spec import (
    PLACEHOLDER_EDITOR_CLASS,
    PLACEHOLDER_EDITOR_ID,
)

# --- User Interface: Editors ---
from tests.fixtures.editors.test_editor import DummyEditor

_logger = logging.getLogger(__name__)


# =====================================================================
# Fake VTK actors and renderer (used only by _patch_viewport_3d_view)
# =====================================================================


class _FakeProperty:
    """Mimics the subset of ``vtkProperty`` used by ``Viewport3DView``."""

    def __init__(self) -> None:
        self._color: tuple[float, float, float] = (1.0, 1.0, 1.0)
        self._opacity = 1.0

    def SetColor(self, r: float, g: float, b: float) -> None:  # noqa: N802 - VTK naming
        self._color = (r, g, b)

    def GetColor(self) -> tuple[float, float, float]:  # noqa: N802 - VTK naming
        return self._color

    def SetOpacity(self, value: float) -> None:  # noqa: N802 - VTK naming
        self._opacity = value

    def GetOpacity(self) -> float:  # noqa: N802 - VTK naming
        return self._opacity

    def SetEdgeVisibility(self, _value: bool) -> None:  # noqa: N802 - VTK naming
        pass

    def SetLineWidth(self, _value: float) -> None:  # noqa: N802 - VTK naming
        pass


class _FakeActor:
    """Mimics the subset of ``vtkActor`` used by ``Viewport3DView``."""

    def __init__(self) -> None:
        self._property = _FakeProperty()
        self._user_transform: object | None = None

    def GetProperty(self) -> _FakeProperty:  # noqa: N802 - VTK naming
        return self._property

    def GetBounds(self) -> tuple[float, ...]:  # noqa: N802 - VTK naming
        return (0.0, 1.0, 0.0, 1.0, 0.0, 1.0)

    def SetUserTransform(self, transform: object) -> None:  # noqa: N802 - VTK naming
        self._user_transform = transform


class _FakeViewPropsCollection:
    """Mimics the subset of ``vtkViewProps`` the tests touch.

    ``test_set_mesh_adds_actor`` calls ``GetNumberOfItems()`` and
    ``test_viewport_3d_set_volume_marks_has_volume`` may call
    ``GetLastItem()``. The real ``set_meshes`` also calls
    ``GetActors().GetNumberOfItems()`` when logging.
    """

    def __init__(self, props: list[object]) -> None:
        self._props = props

    def GetNumberOfItems(self) -> int:  # noqa: N802 - VTK naming
        return len(self._props)

    def GetLastItem(self) -> object | None:  # noqa: N802 - VTK naming
        return self._props[-1] if self._props else None


class _FakeRenderer:
    """Minimal stand-in for ``vtkRenderer`` used only in tests.

    The real ``Viewport3DView`` calls this slice of the ``vtkRenderer``
    API from methods that are **not** patched by
    ``_patch_viewport_3d_view``:

    * ``set_mesh`` / ``set_meshes`` -> ``RemoveActor``, ``AddActor``,
      ``GetActors``
    * ``set_volume`` (patched, but mirrors) -> ``AddVolume``
    * ``dispose``        -> ``RemoveAllViewProps``
    * test ``test_set_mesh_adds_actor`` -> ``GetViewProps``

    Any new method the production code starts using will surface as an
    ``AttributeError`` in a test; add it here (with a VTK-style name)
    to unblock the test.
    """

    def __init__(self) -> None:
        self._view_props: list[object] = []

    # ----- View prop management -------------------------------------

    def RemoveAllViewProps(self) -> None:  # noqa: N802 - VTK naming
        self._view_props.clear()

    def AddActor(self, actor: object) -> None:  # noqa: N802 - VTK naming
        self._view_props.append(actor)

    def RemoveActor(self, actor: object) -> None:  # noqa: N802 - VTK naming
        # VTK silently ignores unknown actors; mirror that.
        with contextlib.suppress(ValueError):
            self._view_props.remove(actor)

    def AddVolume(self, volume: object) -> None:  # noqa: N802 - VTK naming
        self._view_props.append(volume)

    def RemoveVolume(self, volume: object) -> None:  # noqa: N802 - VTK naming
        with contextlib.suppress(ValueError):
            self._view_props.remove(volume)

    def AddViewProp(self, prop: object) -> None:  # noqa: N802 - VTK naming
        self._view_props.append(prop)

    def GetViewProps(self) -> _FakeViewPropsCollection:  # noqa: N802
        return _FakeViewPropsCollection(self._view_props)

    def GetActors(self) -> _FakeViewPropsCollection:  # noqa: N802 - VTK naming
        return _FakeViewPropsCollection(
            [prop for prop in self._view_props if isinstance(prop, _FakeActor)]
        )

    # ----- Camera / lifecycle no-ops --------------------------------

    def ResetCamera(self) -> None:  # noqa: N802 - VTK naming
        pass

    def ResetCameraClippingRange(self) -> None:  # noqa: N802 - VTK naming
        pass


# =====================================================================
# VTK-free Viewport3DView (class-level patch)
# =====================================================================


@pytest.fixture(autouse=True)
def _patch_viewport_3d_view(monkeypatch: pytest.MonkeyPatch) -> None:
    """Disable VTK initialization for every test.

    The real ``Viewport3DView`` initializes VTK/OpenGL in its
    ``_ensure_pipeline`` method, which hangs in headless CI. This
    fixture patches only the VTK-dependent seams of the class, so the
    production logic keeps running in tests:

    * ``_ensure_pipeline`` creates a ``_FakeRenderer`` (the real one
      creates a ``vtkRenderer``).
    * ``_build_mesh_actor`` returns a ``_FakeActor`` (the real one
      builds a ``vtkPolyData`` and a ``vtkActor``). ``set_mesh`` and
      ``set_meshes`` are NOT patched: the real reconciliation, colors,
      opacity and logging run against the fake renderer, so tests can
      never diverge from production.
    * ``set_volume`` populates ``_volume``, ``_volume_set``,
      ``_volume_actor`` and ``_preset`` and adds the volume to the
      fake renderer (the real one needs a VTK image and a mapper).

    The ``_FakeRenderer`` exposes the slice of the ``vtkRenderer`` API
    that the real ``dispose``, ``set_mesh`` and ``set_meshes`` call.
    """
    # Imported here, not at module level: ``view.py`` imports VTK at
    # the top of the module. Importing it during conftest collection
    # would initialize VTK before QApplication, which on Windows
    # produces a wrong QSurfaceFormat and breaks the boot sequence.
    # The fixture runs after ``qapp`` thanks to pytest-qt's autouse
    # ordering.
    from cranioz.editors.views.viewport_3d.presets import get_preset  # noqa: PLC0415
    from cranioz.editors.views.viewport_3d.view import Viewport3DView  # noqa: PLC0415

    def _fake_ensure_pipeline(self) -> None:
        """Simulate the real _ensure_pipeline without VTK.

        The real implementation creates a ``vtkRenderer`` and stores it
        as ``self._renderer``. ``content_widget()`` calls this method
        eagerly (Block 4), so tests that do
        ``qtbot.addWidget(view.content_widget())`` then assert
        ``view.renderer is not None``. The fake must therefore create
        ``_renderer`` the first time it is called.

        A real ``vtkRenderer`` is replaced by ``_FakeRenderer``, which
        exposes the minimal API used by ``dispose``, ``set_mesh`` and
        ``set_volume``.
        """
        if getattr(self, "_renderer", None) is None:
            self._renderer = _FakeRenderer()

    def _fake_set_volume(self, volume: Any, transform: Any = None) -> None:
        """Simulate ``set_volume`` without VTK.

        The optional ``transform`` parameter (Slice 4B.4.4) is accepted
        but not applied in the fake: the fake does not build a real
        vtkVolume actor, so there is nothing to set a user transform on.
        """
        del transform  # unused in the fake; real implementation applies it
        self._volume = volume
        self._volume_set = True
        if getattr(volume, "is_hu_calibrated", False):
            self._preset = get_preset("bone")
        else:
            self._preset = get_preset("cbct")
        if getattr(self, "_volume_actor", None) is None:
            self._volume_actor = object()
        # The real set_volume ensures the pipeline exists before adding
        # the actor; mirror that so ``view.renderer`` is not None.
        self._ensure_pipeline()
        self._renderer.AddVolume(self._volume_actor)
        self._volume_attached = True

    def _fake_build_mesh_actor(
        mesh: Any,  # noqa: ARG001 - mirrors the real signature
        *,
        color: tuple[float, float, float],
    ) -> _FakeActor:
        """Build a fake actor instead of a ``vtkPolyData``/``vtkActor``."""
        actor = _FakeActor()
        actor.GetProperty().SetColor(*color)
        return actor

    monkeypatch.setattr(Viewport3DView, "_ensure_pipeline", _fake_ensure_pipeline)
    monkeypatch.setattr(Viewport3DView, "set_volume", _fake_set_volume)
    monkeypatch.setattr(
        Viewport3DView,
        "_build_mesh_actor",
        staticmethod(_fake_build_mesh_actor),
    )

    # Replace the properties so that reads match what the fake writes,
    # regardless of how the original class implements them.
    monkeypatch.setattr(
        Viewport3DView,
        "volume_actor",
        property(lambda self: getattr(self, "_volume_actor", None)),
    )
    monkeypatch.setattr(
        Viewport3DView,
        "has_volume",
        property(lambda self: getattr(self, "_volume_set", False)),
    )
    monkeypatch.setattr(
        Viewport3DView,
        "preset",
        property(lambda self: getattr(self, "_preset", None)),
    )
    monkeypatch.setattr(
        Viewport3DView,
        "has_mesh",
        property(lambda self: bool(getattr(self, "_mesh_actors", {}))),
    )
    monkeypatch.setattr(
        Viewport3DView,
        "renderer",
        property(lambda self: getattr(self, "_renderer", None)),
    )


# =====================================================================
# Factories
# =====================================================================


class _NullEventPublisher:
    def publish(self, event: object) -> None:
        del event


def make_configuration_manager(
    definitions: tuple[SettingDefinition, ...] | None = None,
) -> tuple[
    ConfigurationManager,
    ConfigurationContext,
    InMemoryConfigurationStoreProvider,
]:
    provider = InMemoryConfigurationStoreProvider()
    manager = ConfigurationManager(
        store_provider=provider,
        event_publisher=_NullEventPublisher(),
    )
    registered = definitions if definitions is not None else builtin_setting_definitions()
    for definition in registered:
        manager.register_definition(definition)
    return manager, ConfigurationContext(application_id="cranioz"), provider


def make_theme_service(mode: ThemeMode = ThemeMode.DARK) -> ThemeService:
    manager, context, _ = make_configuration_manager()
    return ThemeService(
        configuration_manager=manager,
        configuration_context=context,
        default_mode=mode,
    )


def make_icon_provider(
    theme_service: ThemeService | None = None,
) -> IconProvider:
    if theme_service is None:
        theme_service = make_theme_service(ThemeMode.DARK)
    return SvgIconProvider(
        theme_service=theme_service,
        icons_root=default_svg_icons_root(),
        fallback_provider=UnicodeIconProvider(theme_service=theme_service),
    )


# =====================================================================
# Qt main_window
# =====================================================================


@pytest.fixture(scope="session")
def qapp() -> QApplication:
    app = QApplication.instance()
    if isinstance(app, QApplication):
        return app

    QApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
    fmt = QSurfaceFormat()
    fmt.setDepthBufferSize(24)
    fmt.setStencilBufferSize(8)
    fmt.setVersion(3, 2)
    fmt.setProfile(QSurfaceFormat.OpenGLContextProfile.CoreProfile)
    QSurfaceFormat.setDefaultFormat(fmt)

    return QApplication([])


@pytest.fixture(autouse=True)
def _isolate_application_stylesheet(qapp: QApplication) -> Iterator[None]:
    """Keep widget geometry independent of stylesheets applied by other tests."""
    previous_stylesheet = qapp.styleSheet()
    qapp.setStyleSheet("")
    try:
        yield
    finally:
        qapp.setStyleSheet(previous_stylesheet)


# ----- VTK cleanup ---------------------------------------------------


@pytest.fixture(autouse=True)
def _finalize_vtk_interactors() -> Iterator[None]:
    yield
    if not _HAS_VTK:
        return
    if shiboken6 is None:
        return

    for widget in QApplication.allWidgets():
        if not isinstance(widget, QVTKRenderWindowInteractor):
            continue
        if not shiboken6.isValid(widget):
            continue
        try:
            widget.Finalize()
        except RuntimeError:
            _logger.debug("VTK Finalize failed for %r", widget, exc_info=True)


# ----- Theme ---------------------------------------------------------


@pytest.fixture
def theme_service() -> ThemeService:
    return make_theme_service(ThemeMode.DARK)


# ----- Icons ---------------------------------------------------------


@pytest.fixture
def icon_provider(theme_service: ThemeService) -> IconProvider:
    return make_icon_provider(theme_service)


# ----- Tools and Registry --------------------------------------------


@pytest.fixture
def tool_registry() -> ToolRegistry:
    registry = ToolRegistry()
    registry.register("tool.log", LogTool)
    registry.register("tool.toggle", ToggleTool)
    return registry


@pytest.fixture
def make_editor_catalog() -> Callable[[EditorRegistry], EditorCatalog]:
    def _factory(registry: EditorRegistry) -> EditorCatalog:
        return EditorCatalog.empty(registry)

    return _factory


@pytest.fixture
def make_test_editor() -> Callable[..., DummyEditor]:
    def _factory(
        editor_id: str = "editor.test",
        title: str = "Test Editor",
    ) -> DummyEditor:
        return DummyEditor(editor_id=editor_id, title=title)

    return _factory


# ----- Toolbar spec factory ------------------------------------------


@pytest.fixture
def make_toolbar_spec() -> Callable[..., ToolbarSpec]:
    def _factory(
        toolbar_id: str = "tb.test",
        title: str = "Test Toolbar",
        orientation: ToolbarOrientation = ToolbarOrientation.HORIZONTAL,
        tool_ids: tuple[str, ...] = (),
        visibility_mode: ToolbarVisibilityMode = ToolbarVisibilityMode.ALWAYS,
    ) -> ToolbarSpec:
        return ToolbarSpec(
            toolbar_id=toolbar_id,
            title=title,
            orientation=orientation,
            tool_ids=tool_ids,
            visibility_mode=visibility_mode,
        )

    return _factory


# ----- MainWindow with an open project ------------------------------


def _close_main_window(window: MainWindow) -> None:
    """Close the active project on ``window`` using the public API.

    Prefers ``MainWindow.close_current_project()`` when it exists; falls
    back to the legacy private ``_on_home_clicked`` so this fixture
    keeps working during the transition period without test churn.

    If neither method exists, logs a warning instead of raising: a
    leaked workspace is a nuisance for the next test, not a reason to
    fail this one during teardown.
    """
    if window.current_workspace() is None:
        return

    close = getattr(window, "close_current_project", None)
    if callable(close):
        close()
        return

    legacy = getattr(window, "_on_home_clicked", None)  # noqa: SLF001
    if callable(legacy):
        legacy()
        return

    _logger.warning(
        "MainWindow exposes neither close_current_project() nor "
        "_on_home_clicked(); workspace may leak between tests"
    )


@pytest.fixture
def main_window_with_open_project(
    qtbot: QtBot,
    make_editor_catalog: Callable[[EditorRegistry], EditorCatalog],
) -> Iterator[MainWindow]:
    """Build a MainWindow with an open project.

    The command bus is intentionally left without registered handlers:
    UI tests that use this fixture only assert layout, toggle and
    lifecycle behaviour. If a test needs command dispatch, register the
    handlers explicitly in that test.
    """
    repository = InMemoryProjectRepository()
    event_bus = EventBus()

    index = InMemoryProjectIndex()
    synchronizer = ProjectIndexSynchronizer(index, repository, event_bus)
    synchronizer.start()
    catalog = ProjectCatalog(SynchronizedProjectIndex(index, synchronizer))

    manager = ProjectManager(
        repository=repository,
        event_bus=event_bus,
        access_policy=AllowAllProjectAccessPolicy(),
    )
    project_id = ProjectId("p-001")
    manager.create_project(
        "test-actor",
        project_id=project_id,
        project_name="Case 001",
        patient_id=PatientId("pat-001"),
        patient_display_name="João Silva",
        clinical_procedure="orthognathic",
    )

    scene_provider = InMemorySceneProvider()
    domain_object_store = DomainObjectStore()

    editor_registry = EditorRegistry()
    editor_registry.register(PLACEHOLDER_EDITOR_ID, PLACEHOLDER_EDITOR_CLASS)
    editor_registry.register("editor.tomography", TomographyEditor)
    editor_catalog = make_editor_catalog(editor_registry)

    tool_registry = ToolRegistry()
    tool_registry.register("tool.log", LogTool)
    tool_registry.register("tool.toggle", ToggleTool)

    command_bus = InMemoryCommandBus()
    command_dispatcher = CommandExecutor(
        command_bus=command_bus,
        command_stack=InMemoryCommandStack(),
        event_bus=event_bus,
        transaction_manager=InMemoryTransactionManager(),
    )

    theme_service = make_theme_service(ThemeMode.DARK)
    icon_provider = make_icon_provider(theme_service)

    window = MainWindow(
        catalog=catalog,
        manager=manager,
        actor="test-actor",
        editor_registry=editor_registry,
        editor_catalog=editor_catalog,
        tool_registry=tool_registry,
        theme_service=theme_service,
        icon_provider=icon_provider,
        command_dispatcher=command_dispatcher,
        command_bus=command_bus,
        scene_provider=scene_provider,
        domain_object_store=domain_object_store,
    )
    qtbot.addWidget(window)

    # Block 5.5: give the MainWindow (and therefore the Workspace
    # inside it) a real geometry before opening the project. Without
    # this, workspace.width() is 0 and _apply_default_splitter_sizes
    # bails out via the ``total_w < min_central`` guard, leaving the
    # AreaWidgets at width 0 (the toggle tests then fail).
    window.resize(1000, 650)
    window.show()
    qtbot.wait(50)

    window.home().refresh()
    window.home().project_open_requested.emit(project_id, "orthognathic")
    # The Workspace's layout update is debounced (50 ms). Wait long
    # enough for the timer to fire and the splitter sizes to be
    # applied before the test inspects the geometry.
    qtbot.wait(100)

    yield window

    _close_main_window(window)
