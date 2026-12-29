"""Integration test: import a Volume through MainWindow (Slice 4B.3.4).

Replaces the legacy ``test_import_dicom.py`` (which exercised the
``ImportDicomSeriesCommand`` directly). This version drives the full
production path:

    Top Bar "Import files" → ImportObjectsDialog (mocked) →
    ImportApplicationService.submit(...) → VolumeImportHandler →
    ImportObjectCommand → ImportObjectHandler → DomainObjectStore + Scene

The per-project ``ImportApplicationService`` is built by
``MainWindow._build_import_service`` when a project opens and dropped
when it closes (see ``test_main_window_bootstrap_import.py`` for the
lifecycle assertions). This test only covers the import flow itself.
"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import numpy as np
import pytest

pytest.importorskip("pydicom")
pytest.importorskip("vtk")
pytest.importorskip("vtkmodules.qt")

from pydicom.dataset import Dataset, FileMetaDataset
from pydicom.uid import ExplicitVRLittleEndian, generate_uid
from PySide6.QtWidgets import QDialog

from cranioz.application.commands.executor import CommandExecutor
from cranioz.application.commands.in_memory_bus import InMemoryCommandBus
from cranioz.application.commands.stack import InMemoryCommandStack
from cranioz.application.commands.transaction import (
    InMemoryTransactionManager,
)
from cranioz.application.event_bus import EventBus
from cranioz.application.importing.contracts import (
    HandlerId,
    ImportContext,
    ImportOptions,
    ImportOrigin,
    ImportRequest,
    ImportSource,
    SourceStructure,
)
from cranioz.application.importing.contracts import (
    ProjectId as ImportProjectId,
)
from cranioz.application.importing.definitions.loader import load_categories
from cranioz.application.importing.handlers.volume import VolumeImportHandler
from cranioz.application.importing.registry import ImportRegistry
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
from cranioz.application.tasks.noop_task_manager import NoOpTaskManager
from cranioz.domain.imaging.volume import Volume
from cranioz.domain.patient.value_objects.patient_id import PatientId
from cranioz.domain.project.project_id import ProjectId
from cranioz.domain.scene.domain_object_store import DomainObjectStore
from cranioz.editors.builtin.tomography.editor import TomographyEditor
from cranioz.editors.core.editor.editor_catalog import EditorCatalog
from cranioz.editors.core.editor.editor_registry import EditorRegistry
from cranioz.ui.main_window import MainWindow
from cranioz.ui.theme.tokens import ThemeMode
from cranioz.ui.tools.builtin.log_tool import LogTool
from cranioz.ui.tools.builtin.toggle_tool import ToggleTool
from cranioz.ui.tools.registry.tool_registry import ToolRegistry
from cranioz.ui.widgets.advanced.task_progress_surface import TaskProgressSurface
from cranioz.ui.workspace.workspace_spec import (
    PLACEHOLDER_EDITOR_CLASS,
    PLACEHOLDER_EDITOR_ID,
)
from tests.conftest import make_icon_provider, make_theme_service


def _write_synthetic_dcm(
    path: Path,
    series_uid: str,
    instance_number: int,
    z_position: float,
    *,
    rows: int = 4,
    cols: int = 4,
    series_description: str | None = None,
) -> None:
    """Write a single synthetic axial DICOM slice with full geometry.

    Includes the geometry attributes required by ``DicomSorter``:
    ``ImagePositionPatient``, ``ImageOrientationPatient``, and
    ``PixelSpacing``. The default orientation is a standard axial
    stack (row = +X, col = +Y), which is enough for the reader to
    assemble a valid volume.
    """
    file_meta = FileMetaDataset()
    file_meta.MediaStorageSOPClassUID = generate_uid()
    file_meta.MediaStorageSOPInstanceUID = generate_uid()
    file_meta.TransferSyntaxUID = ExplicitVRLittleEndian
    file_meta.ImplementationClassUID = generate_uid()

    ds = Dataset()
    ds.file_meta = file_meta
    ds.Modality = "CT"
    ds.Rows = rows
    ds.Columns = cols
    ds.BitsAllocated = 16
    ds.BitsStored = 16
    ds.HighBit = 15
    ds.PixelRepresentation = 1
    ds.SamplesPerPixel = 1
    ds.PhotometricInterpretation = "MONOCHROME2"

    # geometry attributes (required by DicomSorter).
    ds.PixelSpacing = [0.5, 0.5]
    ds.SliceThickness = 1.0
    ds.ImagePositionPatient = [0.0, 0.0, z_position]
    ds.ImageOrientationPatient = [1.0, 0.0, 0.0, 0.0, 1.0, 0.0]

    # Rescale attributes (used by DicomCalibrator).
    ds.RescaleSlope = 1.0
    ds.RescaleIntercept = -1024.0

    # Identifiers.
    ds.SeriesInstanceUID = series_uid
    ds.StudyInstanceUID = "1.2.3.4"
    ds.SOPInstanceUID = file_meta.MediaStorageSOPInstanceUID
    ds.SOPClassUID = file_meta.MediaStorageSOPClassUID
    ds.InstanceNumber = instance_number
    if series_description is not None:
        ds.SeriesDescription = series_description

    # Pixel data.
    pixel_data = np.zeros((rows, cols), dtype=np.int16) + instance_number
    ds.PixelData = pixel_data.tobytes()
    ds.save_as(str(path), enforce_file_format=True)


@pytest.fixture
def window(qtbot) -> MainWindow:
    """Fresh MainWindow wired for the unified import service.

    The per-project ``ImportApplicationService`` is built by
    ``_on_project_open_requested`` (after ``_build_import_service``).
    ``NoOpTaskManager`` makes ``submit`` synchronous and deterministic
    for the test. The registry carries ``volume.dicom`` so the dialog
    would expose it.
    """
    repository = InMemoryProjectRepository()
    event_bus = EventBus()

    raw_index = InMemoryProjectIndex()
    synchronizer = ProjectIndexSynchronizer(raw_index, repository, event_bus)
    synchronizer.start()
    catalog = ProjectCatalog(SynchronizedProjectIndex(raw_index, synchronizer))

    manager = ProjectManager(
        repository=repository,
        event_bus=event_bus,
        access_policy=AllowAllProjectAccessPolicy(),
    )
    manager.create_project(
        "test-actor",
        project_id=ProjectId("p-001"),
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

    import_registry = ImportRegistry(
        categories=load_categories(),
        handlers={HandlerId("volume.dicom"): VolumeImportHandler()},
    )

    theme_service = make_theme_service(ThemeMode.DARK)
    icon_provider = make_icon_provider(theme_service)

    window = MainWindow(
        catalog=catalog,
        manager=manager,
        actor="test-actor",
        editor_registry=editor_registry,
        editor_catalog=EditorCatalog.empty(editor_registry),
        tool_registry=tool_registry,
        theme_service=theme_service,
        icon_provider=icon_provider,
        command_dispatcher=command_dispatcher,
        command_bus=command_bus,
        scene_provider=scene_provider,
        domain_object_store=domain_object_store,
        task_manager=NoOpTaskManager(),
        import_registry=import_registry,
    )
    qtbot.addWidget(window)
    return window


@pytest.mark.qt
@pytest.mark.integration
def test_import_files_commits_a_volume_via_the_service(
    qtbot,
    window: MainWindow,
    tmp_path: Path,
) -> None:
    """The 'Import files' action commits a Volume through the service.

    Covers the full production path with the real
    ``ImportApplicationService``, ``VolumeImportHandler``, and
    ``ImportObjectHandler``. The dialog is mocked at the boundary so
    the test focuses on the wiring between the MainWindow, the
    service, and the store + Scene.
    """
    # Arrange: open a project so the per-project service exists.
    window.home().refresh()
    window.home().project_open_requested.emit(ProjectId("p-001"), "orthognathic")
    qtbot.waitUntil(lambda: window.import_service() is not None)
    workspace = window.current_workspace()
    assert workspace is not None

    service = window.import_service()
    assert service is not None, "the per-project import service must be built"

    # Build a synthetic DICOM folder.
    series_uid = "1.2.3.4.5"
    for i in range(3):
        _write_synthetic_dcm(
            tmp_path / f"slice_{i:03d}.dcm",
            series_uid,
            i,
            float(i),
            series_description="Mandible CBCT",
        )

    # The request the dialog would produce.
    request = ImportRequest(
        context=ImportContext(
            project_id=ImportProjectId("p-001"),
            category="volume",
            subcategory="dicom",
        ),
        source=ImportSource(
            origin=ImportOrigin.FROM_FILE,
            structure=SourceStructure.DIRECTORY,
            paths=(tmp_path,),
        ),
        options=ImportOptions(),
    )

    # Mock the dialog to return our request on Accepted.
    fake_dialog = MagicMock()
    fake_dialog.exec.return_value = QDialog.DialogCode.Accepted
    fake_dialog.request.return_value = request

    # Collect any error surfaced by the import so the test fails with
    # the real cause instead of a bare ``assert 0 == 1``.
    errors: list[BaseException] = []

    with (
        patch(
            "cranioz.ui.main_window.ImportObjectsDialog",
            return_value=fake_dialog,
        ),
        patch(
            "cranioz.ui.main_window.TaskProgressSurface.on_error",
            side_effect=errors.append,
        ),
    ):
        window._on_import_files_clicked()  # noqa: SLF001

    assert errors == [], f"import failed: {errors}"

    # NoOpTaskManager is synchronous: the commit already happened.
    scene = window._scene_provider.get_scene()  # noqa: SLF001
    ids = scene.list_objects()
    assert len(ids) == 1
    object_id = ids[0]

    store = window._domain_object_store  # noqa: SLF001
    assert store is not None
    assert store.contains(object_id)
    stored = store.get(object_id)
    assert isinstance(stored, Volume)
    assert stored.metadata.series_instance_uid == series_uid

    record = store.get_record(object_id)
    assert record.classification.category == "volume"
    assert record.classification.subcategory == "dicom"
    assert record.display_name == "Mandible CBCT"
    progress_surfaces = window.findChildren(TaskProgressSurface)
    assert all(not surface.isVisible() for surface in progress_surfaces)


@pytest.mark.qt
@pytest.mark.integration
def test_import_files_with_no_open_project_is_a_noop(
    qtbot,
    window: MainWindow,
) -> None:
    """Without an open project, the action does not raise or import."""
    # No project opened, so the per-project service is None.
    assert window.import_service() is None

    # Opening the dialog would require a ProjectId, so the handler
    # must short-circuit before constructing it.
    window._on_import_files_clicked()  # noqa: SLF001

    scene = window._scene_provider.get_scene()  # noqa: SLF001
    assert scene.list_objects() == ()
