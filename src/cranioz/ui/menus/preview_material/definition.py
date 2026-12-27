"""Declarative definition of the material preview menu."""

from __future__ import annotations

from cranioz.ui.menus.base.definition import MenuDef, MenuItemDef, MenuItemKind
from cranioz.ui.menus.preview_material.types import (
    PreviewBackground,
    PreviewShape,
)

PREVIEW_MATERIAL_MENU_ID = "material_editor.preview"
PREVIEW_MATERIAL_OBJECTS_SUBMENU_ID = "material_editor.preview.objects"
PREVIEW_MATERIAL_BACKGROUND_SUBMENU_ID = "material_editor.preview.background"
PREVIEW_MATERIAL_SHAPE_GROUP = "material_editor.preview.shape.group"
PREVIEW_MATERIAL_BACKGROUND_GROUP = "material_editor.preview.background.group"

PREVIEW_SHAPE_ACTION_IDS: dict[PreviewShape, str] = {
    shape: f"material_editor.preview.shape.{shape.value}" for shape in PreviewShape
}
PREVIEW_BACKGROUND_ACTION_IDS: dict[PreviewBackground, str] = {
    background: f"material_editor.preview.background.{background.value}"
    for background in PreviewBackground
}


def _radio_item(
    *,
    item_id: str,
    label_key: str,
    label_source: str,
    action_id: str,
    radio_group: str,
    order: int,
    icon_id: str | None = None,
) -> MenuItemDef:
    return MenuItemDef(
        id=item_id,
        kind=MenuItemKind.RADIO,
        label_key=label_key,
        label_source=label_source,
        icon_id=icon_id,
        action_id=action_id,
        radio_group=radio_group,
        order=order,
    )


PREVIEW_MATERIAL_MENU = MenuDef(
    id=PREVIEW_MATERIAL_MENU_ID,
    items=(
        MenuItemDef(
            id=PREVIEW_MATERIAL_OBJECTS_SUBMENU_ID,
            kind=MenuItemKind.SUBMENU,
            label_key="material_editor.preview.menu.objects",
            label_source="Objects",
            order=10,
            children=(
                _radio_item(
                    item_id=PREVIEW_SHAPE_ACTION_IDS[PreviewShape.CUBE],
                    label_key="material_editor.preview.menu.cube",
                    label_source="Cube",
                    icon_id="material.preview.cube",
                    action_id=PREVIEW_SHAPE_ACTION_IDS[PreviewShape.CUBE],
                    radio_group=PREVIEW_MATERIAL_SHAPE_GROUP,
                    order=10,
                ),
                _radio_item(
                    item_id=PREVIEW_SHAPE_ACTION_IDS[PreviewShape.SPHERE],
                    label_key="material_editor.preview.menu.sphere",
                    label_source="Sphere",
                    icon_id="material.preview.sphere",
                    action_id=PREVIEW_SHAPE_ACTION_IDS[PreviewShape.SPHERE],
                    radio_group=PREVIEW_MATERIAL_SHAPE_GROUP,
                    order=20,
                ),
                _radio_item(
                    item_id=PREVIEW_SHAPE_ACTION_IDS[PreviewShape.CYLINDER],
                    label_key="material_editor.preview.menu.cylinder",
                    label_source="Cylinder",
                    icon_id="material.preview.cylinder",
                    action_id=PREVIEW_SHAPE_ACTION_IDS[PreviewShape.CYLINDER],
                    radio_group=PREVIEW_MATERIAL_SHAPE_GROUP,
                    order=30,
                ),
            ),
        ),
        MenuItemDef(
            id=PREVIEW_MATERIAL_BACKGROUND_SUBMENU_ID,
            kind=MenuItemKind.SUBMENU,
            label_key="material_editor.preview.menu.background",
            label_source="Background",
            order=20,
            children=(
                _radio_item(
                    item_id=PREVIEW_BACKGROUND_ACTION_IDS[PreviewBackground.WHITE],
                    label_key="material_editor.preview.menu.white",
                    label_source="White",
                    action_id=PREVIEW_BACKGROUND_ACTION_IDS[PreviewBackground.WHITE],
                    radio_group=PREVIEW_MATERIAL_BACKGROUND_GROUP,
                    order=10,
                ),
                _radio_item(
                    item_id=PREVIEW_BACKGROUND_ACTION_IDS[PreviewBackground.BLACK],
                    label_key="material_editor.preview.menu.black",
                    label_source="Black",
                    action_id=PREVIEW_BACKGROUND_ACTION_IDS[PreviewBackground.BLACK],
                    radio_group=PREVIEW_MATERIAL_BACKGROUND_GROUP,
                    order=20,
                ),
                _radio_item(
                    item_id=PREVIEW_BACKGROUND_ACTION_IDS[PreviewBackground.GRAY],
                    label_key="material_editor.preview.menu.gray",
                    label_source="Gray",
                    action_id=PREVIEW_BACKGROUND_ACTION_IDS[PreviewBackground.GRAY],
                    radio_group=PREVIEW_MATERIAL_BACKGROUND_GROUP,
                    order=30,
                ),
                _radio_item(
                    item_id=PREVIEW_BACKGROUND_ACTION_IDS[PreviewBackground.CHECKERBOARD],
                    label_key="material_editor.preview.menu.checkerboard",
                    label_source="Checkerboard",
                    action_id=PREVIEW_BACKGROUND_ACTION_IDS[PreviewBackground.CHECKERBOARD],
                    radio_group=PREVIEW_MATERIAL_BACKGROUND_GROUP,
                    order=40,
                ),
                _radio_item(
                    item_id=PREVIEW_BACKGROUND_ACTION_IDS[PreviewBackground.CHECKERBOARD_BLACK],
                    label_key="material_editor.preview.menu.checkerboard_black",
                    label_source="Checkerboard Black",
                    action_id=PREVIEW_BACKGROUND_ACTION_IDS[PreviewBackground.CHECKERBOARD_BLACK],
                    radio_group=PREVIEW_MATERIAL_BACKGROUND_GROUP,
                    order=50,
                ),
            ),
        ),
    ),
)

__all__ = [
    "PREVIEW_BACKGROUND_ACTION_IDS",
    "PREVIEW_MATERIAL_BACKGROUND_GROUP",
    "PREVIEW_MATERIAL_BACKGROUND_SUBMENU_ID",
    "PREVIEW_MATERIAL_MENU",
    "PREVIEW_MATERIAL_MENU_ID",
    "PREVIEW_MATERIAL_OBJECTS_SUBMENU_ID",
    "PREVIEW_MATERIAL_SHAPE_GROUP",
    "PREVIEW_SHAPE_ACTION_IDS",
]
