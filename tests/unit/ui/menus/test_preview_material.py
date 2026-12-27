"""Contract tests for the material preview presentation menu."""

from __future__ import annotations

from pathlib import Path

import pytest

from cranioz.infrastructure.i18n.catalog_loader import CatalogLoader
from cranioz.infrastructure.i18n.catalog_registry import TranslationCatalogRegistry
from cranioz.infrastructure.i18n.translation_service import CatalogTranslationService
from cranioz.ui.menus.base.actions import (
    MenuActionNotFoundError,
    MenuActionProvider,
)
from cranioz.ui.menus.base.definition import MenuItemDef, MenuItemKind
from cranioz.ui.menus.preview_material import (
    PREVIEW_BACKGROUND_ACTION_IDS,
    PREVIEW_MATERIAL_BACKGROUND_GROUP,
    PREVIEW_MATERIAL_BACKGROUND_SUBMENU_ID,
    PREVIEW_MATERIAL_MENU,
    PREVIEW_MATERIAL_MENU_ID,
    PREVIEW_MATERIAL_OBJECTS_SUBMENU_ID,
    PREVIEW_MATERIAL_SHAPE_GROUP,
    PREVIEW_SHAPE_ACTION_IDS,
    PreviewBackground,
    PreviewMaterialMenuActionProvider,
    PreviewShape,
)


class _Host:
    def __init__(self) -> None:
        self._shape = PreviewShape.SPHERE
        self._background = PreviewBackground.GRAY

    def preview_shape(self) -> PreviewShape:
        return self._shape

    def set_preview_shape(self, shape: PreviewShape) -> None:
        self._shape = shape

    def preview_background(self) -> PreviewBackground:
        return self._background

    def set_preview_background(self, background: PreviewBackground) -> None:
        self._background = background


def test_preview_menu_declares_objects_and_background_radio_submenus() -> None:
    assert PREVIEW_MATERIAL_MENU.id == PREVIEW_MATERIAL_MENU_ID
    objects, background = PREVIEW_MATERIAL_MENU.items

    assert objects.id == PREVIEW_MATERIAL_OBJECTS_SUBMENU_ID
    assert objects.kind is MenuItemKind.SUBMENU
    assert objects.label_source == "Objects"
    assert tuple(item.kind for item in objects.children) == (
        MenuItemKind.RADIO,
        MenuItemKind.RADIO,
        MenuItemKind.RADIO,
    )
    assert [item.action_id for item in objects.children] == [
        PREVIEW_SHAPE_ACTION_IDS[PreviewShape.CUBE],
        PREVIEW_SHAPE_ACTION_IDS[PreviewShape.SPHERE],
        PREVIEW_SHAPE_ACTION_IDS[PreviewShape.CYLINDER],
    ]
    assert [item.icon_id for item in objects.children] == [
        "material.preview.cube",
        "material.preview.sphere",
        "material.preview.cylinder",
    ]
    assert {item.radio_group for item in objects.children} == {PREVIEW_MATERIAL_SHAPE_GROUP}

    assert background.id == PREVIEW_MATERIAL_BACKGROUND_SUBMENU_ID
    assert background.kind is MenuItemKind.SUBMENU
    assert background.label_source == "Background"
    assert tuple(item.kind for item in background.children) == (
        MenuItemKind.RADIO,
        MenuItemKind.RADIO,
        MenuItemKind.RADIO,
        MenuItemKind.RADIO,
        MenuItemKind.RADIO,
    )
    assert [item.action_id for item in background.children] == [
        PREVIEW_BACKGROUND_ACTION_IDS[PreviewBackground.WHITE],
        PREVIEW_BACKGROUND_ACTION_IDS[PreviewBackground.BLACK],
        PREVIEW_BACKGROUND_ACTION_IDS[PreviewBackground.GRAY],
        PREVIEW_BACKGROUND_ACTION_IDS[PreviewBackground.CHECKERBOARD],
        PREVIEW_BACKGROUND_ACTION_IDS[PreviewBackground.CHECKERBOARD_BLACK],
    ]
    assert {item.radio_group for item in background.children} == {PREVIEW_MATERIAL_BACKGROUND_GROUP}


def test_preview_menu_actions_are_unique() -> None:
    items = [child for submenu in PREVIEW_MATERIAL_MENU.items for child in submenu.children]
    assert len({item.id for item in items}) == len(items)
    assert len({item.action_id for item in items}) == len(items)


def test_preview_menu_provider_reads_and_updates_host_state() -> None:
    host = _Host()
    provider = PreviewMaterialMenuActionProvider(host)
    assert isinstance(provider, MenuActionProvider)

    assert provider.state(PREVIEW_SHAPE_ACTION_IDS[PreviewShape.SPHERE]).checked
    assert not provider.state(PREVIEW_SHAPE_ACTION_IDS[PreviewShape.CUBE]).checked
    assert provider.state(PREVIEW_BACKGROUND_ACTION_IDS[PreviewBackground.GRAY]).checked

    provider.invoke(PREVIEW_SHAPE_ACTION_IDS[PreviewShape.CYLINDER])
    provider.invoke(PREVIEW_BACKGROUND_ACTION_IDS[PreviewBackground.CHECKERBOARD])

    assert host.preview_shape() is PreviewShape.CYLINDER
    assert host.preview_background() is PreviewBackground.CHECKERBOARD
    assert provider.state(PREVIEW_SHAPE_ACTION_IDS[PreviewShape.CYLINDER]).checked

    with pytest.raises(MenuActionNotFoundError):
        provider.state("material_editor.preview.unknown")
    with pytest.raises(MenuActionNotFoundError):
        provider.invoke("material_editor.preview.unknown")


def _all_items() -> tuple[MenuItemDef, ...]:
    return tuple(item for submenu in PREVIEW_MATERIAL_MENU.items for item in submenu.children)


def test_preview_menu_labels_resolve_in_portuguese() -> None:
    root = Path(__file__).resolve().parents[4]
    loader = CatalogLoader(root / "src" / "cranioz" / "translations")
    service = CatalogTranslationService(
        TranslationCatalogRegistry(loader),
        language="pt-BR",
    )
    expected = {
        "Cube": "Cubo",
        "Sphere": "Esfera",
        "Cylinder": "Cilindro",
        "White": "Branco",
        "Black": "Preto",
        "Gray": "Cinza",
        "Checkerboard": "Xadrez",
        "Checkerboard Black": "Xadrez Preto",
    }

    for item in _all_items():
        assert service.tr(item.label_key, item.label_source) == expected[item.label_source]

    assert (
        service.tr(
            "material_editor.preview.menu.objects",
            "Objects",
        )
        == "Objetos"
    )
    assert (
        service.tr(
            "material_editor.preview.menu.background",
            "Background",
        )
        == "Fundo"
    )
