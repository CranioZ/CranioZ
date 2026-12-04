"""Tests for MPRView.

The MPRView uses a manual VTK pipeline (vtkImageReslice +
vtkImageMapToWindowLevelColors + vtkImageActor) instead of
vtkResliceImageViewer. This is because vtkResliceImageViewer
causes `wglMakeCurrent` failures on some Windows drivers.

These tests validate:
- Construction with the three supported orientations.
- content_widget() returns a QWidget container.
- set_volume() accepts a Volume and marks has_volume=True.
- The View retains a strong reference to the Volume (buffer lifetime).
- dispose() clears the state and releases the Volume reference.
- Slice navigation methods (set_slice, get_slice, get_max_slice).

VTK is a hard requirement; the tests skip when VTK is missing.
"""

from __future__ import annotations

from datetime import UTC, datetime

import numpy as np
import pytest
from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QLabel, QSlider, QWidget

pytest.importorskip("vtk")
pytest.importorskip("vtkmodules.qt")

from cranioz.domain.imaging.image_metadata import ImageMetadata
from cranioz.domain.imaging.volume import IntensityScale, Volume
from cranioz.domain.imaging.volume_geometry import VolumeGeometry
from cranioz.domain.imaging.volume_provenance import VolumeProvenance
from cranioz.editors.views.mpr_viewer.view import MPRView
from cranioz.ui.widgets.sliders import SliceControl


def _make_volume() -> Volume:
    """Build a tiny synthetic ``Volume`` (4x4x4, int16)."""
    return _make_volume_with_shape((4, 4, 4))


def _make_volume_with_shape(shape: tuple[int, int, int]) -> Volume:
    """Build a synthetic ``Volume`` with the given (nz, ny, nx) shape."""
    nz, ny, nx = shape
    data = np.zeros(shape, dtype=np.int16)
    geometry = VolumeGeometry.identity(
        dimensions=(nx, ny, nz),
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
        volume_id="volume-test",
    )


@pytest.mark.qt
def test_mpr_view_rejects_unknown_type(qtbot) -> None:
    with pytest.raises(ValueError, match="must be one of"):
        MPRView(view_id="view.x", view_type="unknown")


@pytest.mark.qt
@pytest.mark.parametrize("view_type", ["axial", "coronal", "sagittal"])
def test_mpr_view_accepts_known_types(qtbot, view_type: str) -> None:
    view = MPRView(view_id=f"view.{view_type}", view_type=view_type)
    widget = view.content_widget()
    qtbot.addWidget(widget)
    assert widget is not None
    assert not view.has_volume


@pytest.mark.qt
def test_mpr_view_set_volume_marks_has_volume(qtbot) -> None:
    volume = _make_volume()
    view = MPRView(view_id="view.axial", view_type="axial")
    qtbot.addWidget(view.content_widget())

    view.set_volume(volume)

    assert view.has_volume is True


@pytest.mark.qt
def test_mpr_view_set_volume_is_idempotent(qtbot) -> None:
    """Calling set_volume twice must not recreate the pipeline."""
    volume = _make_volume()
    view = MPRView(view_id="view.axial", view_type="axial")
    qtbot.addWidget(view.content_widget())

    view.set_volume(volume)
    first_slice = view.get_slice()

    view.set_volume(volume)
    second_slice = view.get_slice()

    # The slice index is reset to the middle on each set_volume.
    assert first_slice == second_slice
    assert view.has_volume is True


@pytest.mark.qt
def test_mpr_view_retains_volume_reference(qtbot) -> None:
    """The View must retain a strong reference to the Volume.

    The VtkImageAdapter shares the NumPy buffer (deep=0), so the
    Volume must not be garbage-collected while the VTK pipeline
    still points to it (§8.1).
    """
    volume = _make_volume()
    view = MPRView(view_id="view.axial", view_type="axial")
    qtbot.addWidget(view.content_widget())

    view.set_volume(volume)
    assert view._volume is volume  # noqa: SLF001

    view.dispose()
    assert view._volume is None  # noqa: SLF001


@pytest.mark.qt
def test_mpr_view_dispose_clears_state(qtbot) -> None:
    volume = _make_volume()
    view = MPRView(view_id="view.axial", view_type="axial")
    qtbot.addWidget(view.content_widget())
    view.set_volume(volume)
    assert view.has_volume

    view.dispose()

    assert view.has_volume is False


@pytest.mark.qt
def test_mpr_view_set_slice(qtbot) -> None:
    volume = _make_volume()
    view = MPRView(view_id="view.axial", view_type="axial")
    qtbot.addWidget(view.content_widget())
    view.set_volume(volume)

    view.set_slice(0)
    assert view.get_slice() == 0

    view.set_slice(view.get_max_slice())
    assert view.get_slice() == view.get_max_slice()


@pytest.mark.qt
def test_mpr_view_set_slice_clamps_to_range(qtbot) -> None:
    volume = _make_volume()
    view = MPRView(view_id="view.axial", view_type="axial")
    qtbot.addWidget(view.content_widget())
    view.set_volume(volume)

    view.set_slice(-100)
    assert view.get_slice() == 0

    view.set_slice(10000)
    assert view.get_slice() == view.get_max_slice()


@pytest.mark.qt
def test_mpr_view_slice_control_floats_over_full_viewport(qtbot) -> None:
    view = MPRView(view_id="view.axial", view_type="axial")
    widget = view.content_widget()
    qtbot.addWidget(widget)
    widget.resize(640, 480)
    widget.show()
    qtbot.wait(10)

    image = widget.findChild(QLabel, "mpr.view.view.axial.image")
    control = widget.findChild(SliceControl)

    assert image is not None
    assert control is not None
    assert widget.findChild(QWidget, "mpr.view.view.axial.slider_row") is None
    assert image.geometry() == widget.rect()
    assert control.parentWidget() is widget
    assert abs(control.geometry().center().x() - widget.rect().center().x()) <= 1
    assert control.geometry().bottom() == widget.rect().bottom()


@pytest.mark.qt
def test_mpr_view_slider_and_slice_state_stay_in_sync(qtbot) -> None:
    volume = _make_volume()
    view = MPRView(view_id="view.axial", view_type="axial")
    widget = view.content_widget()
    qtbot.addWidget(widget)
    view.set_volume(volume)

    slider = widget.findChild(QSlider, "mpr.view.view.axial.slider")
    assert slider is not None
    assert slider.maximum() == view.get_max_slice()

    slider.setValue(1)
    assert view.get_slice() == 1

    view.set_slice(3)
    assert slider.value() == 3


@pytest.mark.qt
def test_mpr_view_click_reveals_slice_control(qtbot) -> None:
    view = MPRView(view_id="view.axial", view_type="axial")
    widget = view.content_widget()
    qtbot.addWidget(widget)
    widget.resize(640, 480)
    widget.show()
    qtbot.wait(10)

    image = widget.findChild(QLabel, "mpr.view.view.axial.image")
    control = widget.findChild(SliceControl)
    assert image is not None
    assert control is not None
    assert control.opacity == pytest.approx(0.32)

    QTest.mouseClick(
        image,
        Qt.MouseButton.LeftButton,
        pos=image.rect().center(),
    )

    qtbot.waitUntil(lambda: control.opacity > 0.99, timeout=500)


@pytest.mark.qt
def test_mpr_view_pointer_near_control_reveals_it(qtbot) -> None:
    view = MPRView(view_id="view.axial", view_type="axial")
    widget = view.content_widget()
    qtbot.addWidget(widget)
    widget.resize(640, 480)
    widget.show()
    qtbot.wait(10)

    image = widget.findChild(QLabel, "mpr.view.view.axial.image")
    control = widget.findChild(SliceControl)
    assert image is not None
    assert control is not None

    near_position = QPoint(
        control.geometry().right() + 10,
        control.geometry().center().y(),
    )
    QApplication.sendEvent(
        image,
        QMouseEvent(
            QEvent.Type.MouseMove,
            QPointF(near_position),
            QPointF(image.mapToGlobal(near_position)),
            Qt.MouseButton.NoButton,
            Qt.MouseButton.NoButton,
            Qt.KeyboardModifier.NoModifier,
        ),
    )

    qtbot.waitUntil(lambda: control.pointer_is_near, timeout=500)
    qtbot.waitUntil(lambda: control.opacity > 0.99, timeout=500)
