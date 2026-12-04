import vtkmodules.qt

from cranioz.infrastructure.rendering.qt_opengl_config import configure_vtk_qt_backend


def test_vtk_qt_backend_uses_composable_qopenglwidget(monkeypatch):
    monkeypatch.setattr(vtkmodules.qt, "QVTKRWIBase", "QWidget")

    configure_vtk_qt_backend()

    assert vtkmodules.qt.QVTKRWIBase == "QOpenGLWidget"
