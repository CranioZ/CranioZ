"""Tests for the configurable material preview presentation."""

from __future__ import annotations

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QAction, QImage, QPainter, QRegion
from PySide6.QtWidgets import (
    QApplication,
    QLabel,
    QMenu,
    QWidget,
    QWidgetAction,
)
from tests.conftest import make_icon_provider, make_theme_service

from cranioz.domain.material.definition import VisualProperties
from cranioz.editors.builtin.material.editor import MaterialEditor
from cranioz.editors.builtin.material.manager_dialog import MaterialLibraryManager
from cranioz.editors.builtin.material.preview import MaterialPreviewWidget
from cranioz.editors.builtin.material.widget import MaterialEditorWidget
from cranioz.editors.core.editor.editor_context import EditorContext
from cranioz.editors.core.editor.editor_metadata import MATERIAL_EDITOR_ID
from cranioz.infrastructure.i18n.translation_service import IdentityTranslationService
from cranioz.ui.menus.preview_material.definition import (
    PREVIEW_BACKGROUND_ACTION_IDS,
    PREVIEW_SHAPE_ACTION_IDS,
)
from cranioz.ui.menus.preview_material.types import (
    PreviewBackground,
    PreviewShape,
)


def _themed_preview() -> MaterialPreviewWidget:
    theme = make_theme_service()
    return MaterialPreviewWidget(
        translation_service=IdentityTranslationService(),
        icon_provider=make_icon_provider(theme),
        theme_service=theme,
    )


def _fallback_preview() -> MaterialPreviewWidget:
    return MaterialPreviewWidget(
        translation_service=IdentityTranslationService(),
    )


def _action_by_name(menu: QMenu, object_name: str) -> QAction:
    for action in menu.actions():
        if action.objectName() == object_name:
            return action
    raise AssertionError(f"menu action not found: {object_name}")


def _indicator_text(action: QWidgetAction, item_id: str) -> str:
    row = action.defaultWidget()
    assert row is not None
    indicator = row.findChild(QLabel, f"menu.item.{item_id}.indicator")
    assert indicator is not None
    return indicator.text()


def _render_preview(preview: MaterialPreviewWidget) -> QImage:
    preview.resize(320, 168)
    image = QImage(preview.size(), QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    try:
        preview.render(
            painter,
            QPoint(),
            QRegion(),
            QWidget.RenderFlag.DrawChildren,
        )
    finally:
        painter.end()
    return image


def _image_bytes(image: QImage) -> bytes:
    return bytes(image.constBits())


def test_preview_menu_uses_shared_presenter_with_theme_services(
    qapp: QApplication,
) -> None:
    del qapp
    preview = _themed_preview()
    menu = preview.context_menu

    assert menu.objectName() == "menu.material_editor.preview"
    objects_action = _action_by_name(
        menu,
        "menu.item.material_editor.preview.objects",
    )
    assert isinstance(objects_action, QWidgetAction)
    objects_menu = objects_action.menu()
    assert objects_menu is not None

    sphere_id = PREVIEW_SHAPE_ACTION_IDS[PreviewShape.SPHERE]
    cube_id = PREVIEW_SHAPE_ACTION_IDS[PreviewShape.CUBE]
    cylinder_id = PREVIEW_SHAPE_ACTION_IDS[PreviewShape.CYLINDER]
    sphere = _action_by_name(objects_menu, f"menu.item.{sphere_id}")
    cube = _action_by_name(objects_menu, f"menu.item.{cube_id}")
    cylinder = _action_by_name(objects_menu, f"menu.item.{cylinder_id}")
    assert isinstance(sphere, QWidgetAction)
    assert isinstance(cube, QWidgetAction)
    assert isinstance(cylinder, QWidgetAction)
    assert _indicator_text(sphere, sphere_id) == "\u25cf"
    assert _indicator_text(cube, cube_id) == ""

    cube.trigger()
    assert preview.preview_shape() is PreviewShape.CUBE

    preview.set_preview_shape(PreviewShape.CYLINDER)
    objects_menu.aboutToShow.emit()
    assert _indicator_text(cylinder, cylinder_id) == "\u25cf"
    assert _indicator_text(cube, cube_id) == ""

    background_action = _action_by_name(
        menu,
        "menu.item.material_editor.preview.background",
    )
    assert isinstance(background_action, QWidgetAction)
    background_menu = background_action.menu()
    assert background_menu is not None
    white_id = PREVIEW_BACKGROUND_ACTION_IDS[PreviewBackground.WHITE]
    white = _action_by_name(background_menu, f"menu.item.{white_id}")
    assert isinstance(white, QWidgetAction)
    white.trigger()
    assert preview.preview_background() is PreviewBackground.WHITE


def test_preview_menu_falls_back_to_native_menu_without_theme_services(
    qapp: QApplication,
) -> None:
    del qapp
    preview = _fallback_preview()
    menu = preview.context_menu

    objects_action = _action_by_name(
        menu,
        "menu.item.material_editor.preview.objects",
    )
    assert not isinstance(objects_action, QWidgetAction)
    assert objects_action.text() == "Objects"
    objects_menu = objects_action.menu()
    assert objects_menu is not None

    sphere_id = PREVIEW_SHAPE_ACTION_IDS[PreviewShape.SPHERE]
    cube_id = PREVIEW_SHAPE_ACTION_IDS[PreviewShape.CUBE]
    sphere = _action_by_name(objects_menu, f"menu.item.{sphere_id}")
    cube = _action_by_name(objects_menu, f"menu.item.{cube_id}")
    assert not isinstance(sphere, QWidgetAction)
    assert sphere.isCheckable()
    assert sphere.isChecked()
    assert not cube.isChecked()

    cube.trigger()
    assert preview.preview_shape() is PreviewShape.CUBE
    assert cube.isChecked()
    assert not sphere.isChecked()

    background_action = _action_by_name(
        menu,
        "menu.item.material_editor.preview.background",
    )
    background_menu = background_action.menu()
    assert background_menu is not None
    checkerboard_id = PREVIEW_BACKGROUND_ACTION_IDS[PreviewBackground.CHECKERBOARD]
    checkerboard = _action_by_name(
        background_menu,
        f"menu.item.{checkerboard_id}",
    )
    checkerboard.trigger()
    assert preview.preview_background() is PreviewBackground.CHECKERBOARD


def test_preview_context_menu_opens_at_the_requested_position(
    qapp: QApplication,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    del qapp
    preview = _fallback_preview()
    popup_positions: list[QPoint] = []
    monkeypatch.setattr(
        preview.context_menu,
        "popup",
        popup_positions.append,
    )

    assert preview.contextMenuPolicy() is Qt.ContextMenuPolicy.CustomContextMenu
    assert preview.toolTip()
    preview.customContextMenuRequested.emit(QPoint(12, 18))

    assert popup_positions == [preview.mapToGlobal(QPoint(12, 18))]


def test_shape_and_background_are_independent_from_material_properties(
    qapp: QApplication,
) -> None:
    del qapp
    preview = _fallback_preview()
    properties = VisualProperties(
        base_color=(0.2, 0.4, 0.6),
        opacity=0.5,
        roughness=0.25,
        metallic=0.75,
    )
    preview.set_properties(properties)
    preview.set_preview_shape(PreviewShape.CUBE)
    preview.set_preview_background(PreviewBackground.WHITE)

    assert preview.properties is properties
    assert properties == VisualProperties(
        base_color=(0.2, 0.4, 0.6),
        opacity=0.5,
        roughness=0.25,
        metallic=0.75,
    )

    preview.set_properties(
        VisualProperties(
            base_color=(0.9, 0.1, 0.2),
            opacity=1.0,
            roughness=0.8,
            metallic=0.1,
        )
    )
    assert preview.preview_shape() is PreviewShape.CUBE
    assert preview.preview_background() is PreviewBackground.WHITE

    preview.set_properties(None)
    assert preview.preview_shape() is PreviewShape.CUBE
    assert preview.preview_background() is PreviewBackground.WHITE


def test_preview_renders_distinct_shapes_and_backgrounds(
    qapp: QApplication,
) -> None:
    del qapp
    preview = _fallback_preview()
    preview.set_properties(
        VisualProperties(
            base_color=(0.25, 0.5, 0.75),
            opacity=1.0,
            roughness=0.35,
            metallic=0.5,
        )
    )

    shape_images: set[bytes] = set()
    for shape in PreviewShape:
        preview.set_preview_shape(shape)
        shape_images.add(_image_bytes(_render_preview(preview)))
    assert len(shape_images) == len(PreviewShape)

    background_images: set[bytes] = set()
    preview.set_preview_shape(PreviewShape.SPHERE)
    for background in PreviewBackground:
        preview.set_preview_background(background)
        image = _render_preview(preview)
        background_images.add(_image_bytes(image))
        assert image.pixelColor(0, 0).alpha() == 0
    assert len(background_images) == len(PreviewBackground)


def test_opacity_zero_leaves_only_background_and_frame_for_every_shape(
    qapp: QApplication,
) -> None:
    del qapp
    preview = _fallback_preview()
    preview.set_placeholder("")
    preview.set_preview_background(PreviewBackground.CHECKERBOARD)
    baseline = _image_bytes(_render_preview(preview))

    opaque_properties = VisualProperties(
        base_color=(0.9, 0.1, 0.1),
        opacity=1.0,
        roughness=0.0,
        metallic=1.0,
    )
    transparent_properties = VisualProperties(
        base_color=(0.9, 0.1, 0.1),
        opacity=0.0,
        roughness=0.0,
        metallic=1.0,
    )
    for shape in PreviewShape:
        preview.set_preview_shape(shape)
        preview.set_properties(opaque_properties)
        assert _image_bytes(_render_preview(preview)) != baseline

        preview.set_properties(transparent_properties)
        assert _image_bytes(_render_preview(preview)) == baseline


def test_material_editor_passes_theme_services_to_the_preview(
    qapp: QApplication,
) -> None:
    del qapp
    theme = make_theme_service()
    editor = MaterialEditor()
    editor.initialize(
        EditorContext(
            editor_id=MATERIAL_EDITOR_ID,
            translation_service=IdentityTranslationService(),
            icon_provider=make_icon_provider(theme),
            theme_service=theme,
        )
    )
    widget = editor.content_widget()
    assert isinstance(widget, MaterialEditorWidget)
    assert isinstance(
        widget.preview.context_menu.actions()[0],
        QWidgetAction,
    )
    editor.dispose()


class _EmptyMaterialService:
    def list_built_in_definitions(self) -> tuple[()]:
        return ()

    def list_definitions(self) -> tuple[()]:
        return ()

    def list_referencing_object_ids(self, material_id: str) -> tuple[()]:
        del material_id
        return ()


def test_material_library_manager_passes_theme_services_to_the_preview(
    qapp: QApplication,
) -> None:
    del qapp
    theme = make_theme_service()
    manager = MaterialLibraryManager(
        _EmptyMaterialService(),  # type: ignore[arg-type]
        translation_service=IdentityTranslationService(),
        icon_provider=make_icon_provider(theme),
        theme_service=theme,
    )

    assert manager.preview.objectName() == "material_editor.dialog.preview"
    assert isinstance(
        manager.preview.context_menu.actions()[0],
        QWidgetAction,
    )
    manager.dialog.close()
