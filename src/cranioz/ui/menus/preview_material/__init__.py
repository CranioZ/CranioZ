"""Declarative material preview menu."""

from cranioz.ui.menus.preview_material.actions import (
    PreviewMaterialMenuActionProvider,
)
from cranioz.ui.menus.preview_material.definition import (
    PREVIEW_BACKGROUND_ACTION_IDS,
    PREVIEW_MATERIAL_BACKGROUND_GROUP,
    PREVIEW_MATERIAL_BACKGROUND_SUBMENU_ID,
    PREVIEW_MATERIAL_MENU,
    PREVIEW_MATERIAL_MENU_ID,
    PREVIEW_MATERIAL_OBJECTS_SUBMENU_ID,
    PREVIEW_MATERIAL_SHAPE_GROUP,
    PREVIEW_SHAPE_ACTION_IDS,
)
from cranioz.ui.menus.preview_material.types import (
    PreviewBackground,
    PreviewMaterialMenuHost,
    PreviewShape,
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
    "PreviewBackground",
    "PreviewMaterialMenuActionProvider",
    "PreviewMaterialMenuHost",
    "PreviewShape",
]
