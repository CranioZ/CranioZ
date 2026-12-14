"""TomographyEditor reconciles a Volume from Scene state (Slice 4B.3.4).

The Editor no longer relies on ``reload_volume()`` being called after
an import: ``refresh_scene()`` resolves the active Volume and applies
it when it differs from the last applied one. This test drives the
Scene + store directly, then calls ``refresh_scene()`` (the same path
``Workspace.refresh_scene_editors`` uses after ``import_completed``).
"""

from __future__ import annotations

from datetime import UTC, datetime

import numpy as np
import pytest

pytest.importorskip("pydicom")
pytest.importorskip("vtk")
pytest.importorskip("vtkmodules.qt")

from tests.conftest import make_icon_provider, make_theme_service

from cranioz.application.scene.scene_query import InMemorySceneQuery
from cranioz.domain.imaging.image_metadata import ImageMetadata
from cranioz.domain.imaging.volume import IntensityScale, Volume
from cranioz.domain.imaging.volume_geometry import VolumeGeometry
from cranioz.domain.imaging.volume_provenance import VolumeProvenance
from cranioz.domain.scene.domain_object_store import DomainObjectStore
from cranioz.editors.builtin.tomography.editor import TomographyEditor
from cranioz.editors.core.editor.editor_context import EditorContext
from cranioz.ui.theme.tokens import ThemeMode
from cranioz.ui.tools.builtin.log_tool import LogTool
from cranioz.ui.tools.builtin.toggle_tool import ToggleTool
from cranioz.ui.tools.registry.tool_registry import ToolRegistry


def _make_volume(volume_id: str) -> Volume:
    data = np.zeros((4, 4, 4), dtype=np.int16)
    geometry = VolumeGeometry.identity(
        dimensions=(4, 4, 4),
        spacing=(1.0, 1.0, 1.0),
        origin=(0.0, 0.0, 0.0),
    )
    return Volume(
        data=data,
        geometry=geometry,
        metadata=ImageMetadata(),
        intensity_scale=IntensityScale.UNKNOWN,
        provenance=VolumeProvenance(
            import_timestamp=datetime(2026, 1, 1, 12, 0, tzinfo=UTC),
        ),
        volume_id=volume_id,
    )


def _build_editor() -> tuple[TomographyEditor, DomainObjectStore, InMemorySceneQuery]:
    store = DomainObjectStore()
    scene_query = InMemorySceneQuery()
    registry = ToolRegistry()
    registry.register("tool.log", LogTool)
    registry.register("tool.toggle", ToggleTool)
    theme_service = make_theme_service(ThemeMode.DARK)
    icon_provider = make_icon_provider(theme_service)

    editor = TomographyEditor()
    editor.initialize(
        EditorContext(
            editor_id="editor.tomography",
            scene_query=scene_query,
            domain_object_store=store,
            tool_registry=registry,
            theme_service=theme_service,
            icon_provider=icon_provider,
        )
    )
    return editor, store, scene_query


@pytest.mark.qt
def test_refresh_scene_picks_up_new_volume_without_reload(qtbot) -> None:
    """``refresh_scene()`` alone applies a new Volume (no ``reload_volume()``)."""
    editor, store, scene_query = _build_editor()
    qtbot.addWidget(editor.content_widget())

    for view in editor.views():
        if hasattr(view, "has_volume"):
            assert not view.has_volume

    volume = _make_volume("volume-A")
    store.add("volume-1", volume)
    scene_query._add("volume-1", object())

    editor.refresh_scene()

    for view in editor.views():
        if hasattr(view, "has_volume"):
            assert view.has_volume, f"{view.view_id} has no volume"


@pytest.mark.qt
def test_refresh_scene_swaps_to_a_newer_volume(qtbot) -> None:
    """A second Volume replaces the first on ``refresh_scene()``."""
    editor, store, scene_query = _build_editor()
    qtbot.addWidget(editor.content_widget())

    first = _make_volume("volume-A")
    store.add("volume-1", first)
    scene_query._add("volume-1", object())
    editor.refresh_scene()

    second = _make_volume("volume-B")
    store.add("volume-2", second)
    scene_query._add("volume-2", object())
    editor.refresh_scene()

    assert editor._last_applied_volume_id == "volume-B"  # noqa: SLF001


@pytest.mark.qt
def test_refresh_scene_is_idempotent_for_the_same_volume(qtbot, monkeypatch) -> None:
    """Repeating ``refresh_scene()`` does not re-apply the same Volume."""
    editor, store, scene_query = _build_editor()
    qtbot.addWidget(editor.content_widget())

    volume = _make_volume("volume-A")
    store.add("volume-1", volume)
    scene_query._add("volume-1", object())
    editor.refresh_scene()

    calls: list[int] = []
    original = editor._viewport.set_volume  # noqa: SLF001

    def _recording_set_volume(value):
        calls.append(1)
        return original(value)

    monkeypatch.setattr(editor._viewport, "set_volume", _recording_set_volume)  # noqa: SLF001

    editor.refresh_scene()
    editor.refresh_scene()

    assert calls == []
