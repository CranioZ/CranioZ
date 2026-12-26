"""Declarative presentation menu for material preview widgets."""

from __future__ import annotations

from enum import StrEnum
from typing import Protocol, runtime_checkable

from cranioz.ui.menus.actions import (
    MenuActionNotFoundError,
    MenuActionState,
)
from cranioz.ui.menus.definition import MenuDef, MenuItemDef, MenuItemKind

PREVIEW_MATERIAL_MENU_ID = "material_editor.preview"
PREVIEW_MATERIAL_OBJECTS_SUBMENU_ID = "material_editor.preview.objects"
PREVIEW_MATERIAL_BACKGROUND_SUBMENU_ID = "material_editor.preview.background"
PREVIEW_MATERIAL_SHAPE_GROUP = "material_editor.preview.shape.group"
PREVIEW_MATERIAL_BACKGROUND_GROUP = "material_editor.preview.background.group"


class PreviewShape(StrEnum):
    """Geometry used by the material preview sample."""

    CUBE = "cube"
    SPHERE = "sphere"
    CYLINDER = "cylinder"


class PreviewBackground(StrEnum):
    """Backdrop used by the material preview sample."""

    WHITE = "white"
    BLACK = "black"
    GRAY = "gray"
    CHECKERBOARD = "checkerboard"
    CHECKERBOARD_BLACK = "checkerboard_black"


PREVIEW_SHAPE_ACTION_IDS: dict[PreviewShape, str] = {
    shape: f"material_editor.preview.shape.{shape.value}" for shape in PreviewShape
}
PREVIEW_BACKGROUND_ACTION_IDS: dict[PreviewBackground, str] = {
    background: f"material_editor.preview.background.{background.value}"
    for background in PreviewBackground
}

_SHAPE_ACTION_VALUES: dict[str, PreviewShape] = {
    action_id: shape for shape, action_id in PREVIEW_SHAPE_ACTION_IDS.items()
}
_BACKGROUND_ACTION_VALUES: dict[str, PreviewBackground] = {
    action_id: background for background, action_id in PREVIEW_BACKGROUND_ACTION_IDS.items()
}


def _radio_item(
    *,
    item_id: str,
    label_key: str,
    label_source: str,
    action_id: str,
    radio_group: str,
    order: int,
) -> MenuItemDef:
    return MenuItemDef(
        id=item_id,
        kind=MenuItemKind.RADIO,
        label_key=label_key,
        label_source=label_source,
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
                    action_id=PREVIEW_SHAPE_ACTION_IDS[PreviewShape.CUBE],
                    radio_group=PREVIEW_MATERIAL_SHAPE_GROUP,
                    order=10,
                ),
                _radio_item(
                    item_id=PREVIEW_SHAPE_ACTION_IDS[PreviewShape.SPHERE],
                    label_key="material_editor.preview.menu.sphere",
                    label_source="Sphere",
                    action_id=PREVIEW_SHAPE_ACTION_IDS[PreviewShape.SPHERE],
                    radio_group=PREVIEW_MATERIAL_SHAPE_GROUP,
                    order=20,
                ),
                _radio_item(
                    item_id=PREVIEW_SHAPE_ACTION_IDS[PreviewShape.CYLINDER],
                    label_key="material_editor.preview.menu.cylinder",
                    label_source="Cylinder",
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
                    item_id=(PREVIEW_BACKGROUND_ACTION_IDS[PreviewBackground.CHECKERBOARD]),
                    label_key="material_editor.preview.menu.checkerboard",
                    label_source="Checkerboard",
                    action_id=(PREVIEW_BACKGROUND_ACTION_IDS[PreviewBackground.CHECKERBOARD]),
                    radio_group=PREVIEW_MATERIAL_BACKGROUND_GROUP,
                    order=40,
                ),
                _radio_item(
                    item_id=(PREVIEW_BACKGROUND_ACTION_IDS[PreviewBackground.CHECKERBOARD_BLACK]),
                    label_key="material_editor.preview.menu.checkerboard_black",
                    label_source="Checkerboard Black",
                    action_id=(PREVIEW_BACKGROUND_ACTION_IDS[PreviewBackground.CHECKERBOARD_BLACK]),
                    radio_group=PREVIEW_MATERIAL_BACKGROUND_GROUP,
                    order=50,
                ),
            ),
        ),
    ),
)


@runtime_checkable
class PreviewMaterialMenuHost(Protocol):
    """Presentation state consumed by the preview menu action provider."""

    def preview_shape(self) -> PreviewShape: ...

    def set_preview_shape(self, shape: PreviewShape) -> None: ...

    def preview_background(self) -> PreviewBackground: ...

    def set_preview_background(self, background: PreviewBackground) -> None: ...


class PreviewMaterialMenuActionProvider:
    """Expose preview presentation options to the shared menu presentation."""

    def __init__(self, host: PreviewMaterialMenuHost) -> None:
        self._host = host

    def state(self, action_id: str) -> MenuActionState:
        shape = _SHAPE_ACTION_VALUES.get(action_id)
        if shape is not None:
            return MenuActionState(checked=self._host.preview_shape() is shape)
        background = _BACKGROUND_ACTION_VALUES.get(action_id)
        if background is not None:
            return MenuActionState(checked=self._host.preview_background() is background)
        raise MenuActionNotFoundError(action_id)

    def invoke(self, action_id: str) -> None:
        shape = _SHAPE_ACTION_VALUES.get(action_id)
        if shape is not None:
            self._host.set_preview_shape(shape)
            return
        background = _BACKGROUND_ACTION_VALUES.get(action_id)
        if background is not None:
            self._host.set_preview_background(background)
            return
        raise MenuActionNotFoundError(action_id)


__all__ = [
    "PREVIEW_BACKGROUND_ACTION_IDS",
    "PREVIEW_MATERIAL_BACKGROUND_GROUP",
    "PREVIEW_MATERIAL_BACKGROUND_SUBMENU_ID",
    "PREVIEW_MATERIAL_MENU",
    "PREVIEW_MATERIAL_MENU_ID",
    "PREVIEW_MATERIAL_OBJECTS_SUBMENU_ID",
    "PREVIEW_MATERIAL_SHAPE_GROUP",
    "PREVIEW_SHAPE_ACTION_IDS",
    "PreviewBackground",
    "PreviewMaterialMenuActionProvider",
    "PreviewMaterialMenuHost",
    "PreviewShape",
]
