"""Unit tests for the shared scans.mesh handler (Slice 4B.3.3)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from cranioz.application.importing.contracts import (
    GeometricType,
    ImportContext,
    ImportOptions,
    ImportOrigin,
    ImportRequest,
    ImportSource,
    SourceStructure,
)
from cranioz.application.importing.errors import (
    ImportGeometryError,
    ImportSourceError,
)
from cranioz.application.importing.handler import PreparedImportObject
from cranioz.application.importing.handlers.mesh import MeshImportHandler
from cranioz.application.tasks.noop_task_manager import NoOpTaskManager
from cranioz.domain.geometry.mesh import Mesh


class _RunTask:
    """Wrap a single handler call as a Task for NoOpTaskManager."""

    def __init__(self, handler: MeshImportHandler, request: ImportRequest) -> None:
        self._handler = handler
        self._request = request

    def run(self, progress: Any, cancel_token: Any) -> tuple[PreparedImportObject, ...]:
        return self._handler.process(self._request, progress, cancel_token)


def _request(path: Path) -> ImportRequest:
    return ImportRequest(
        context=ImportContext(project_id="p1", category="scans", subcategory="arches"),
        source=ImportSource(
            origin=ImportOrigin.FROM_FILE,
            structure=SourceStructure.FILE,
            paths=(path,),
        ),
        options=ImportOptions(),
    )


def _run(handler: MeshImportHandler, request: ImportRequest) -> PreparedImportObject:
    """Run the handler through the NoOpTaskManager to get a real CancelToken."""
    captured: list[tuple[PreparedImportObject, ...]] = []
    NoOpTaskManager().dispatch(_RunTask(handler, request), on_result=captured.append)
    assert len(captured) == 1
    assert len(captured[0]) == 1
    return captured[0][0]


@pytest.fixture
def stl_file(tmp_path: Path) -> Path:
    path = tmp_path / "arch.stl"
    path.write_text(
        "solid arch\n"
        "  facet normal 0 0 1\n"
        "    outer loop\n"
        "      vertex 0 0 0\n"
        "      vertex 1 0 0\n"
        "      vertex 0 1 0\n"
        "    endloop\n"
        "  endfacet\n"
        "endsolid arch\n"
    )
    return path


def test_mesh_handler_returns_mesh_and_metadata(stl_file: Path) -> None:
    prepared = _run(MeshImportHandler(), _request(stl_file))

    assert prepared.geometric_type is GeometricType.MESH
    assert isinstance(prepared.payload, Mesh)
    assert prepared.metadata.source_name == "arch.stl"
    assert prepared.metadata.source_format == "stl"
    assert prepared.metadata.units == "mm"
    assert prepared.warnings == ()


def test_mesh_handler_default_tags_are_empty(stl_file: Path) -> None:
    prepared = _run(MeshImportHandler(), _request(stl_file))
    assert prepared.tags == ()


def test_mesh_handler_rejects_missing_source(tmp_path: Path) -> None:
    handler = MeshImportHandler()
    with pytest.raises(ImportSourceError):
        _run(handler, _request(tmp_path / "missing.stl"))


def test_mesh_handler_translates_stl_error(tmp_path: Path) -> None:
    bad = tmp_path / "bad.stl"
    bad.write_text("not an stl\n")
    handler = MeshImportHandler()
    with pytest.raises(ImportGeometryError):
        _run(handler, _request(bad))
