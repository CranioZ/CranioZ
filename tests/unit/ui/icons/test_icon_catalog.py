"""Contract: the UnicodeIconProvider catalog matches the spec."""

from cranioz.ui.icons.catalog import SVG_ICON_ASSETS
from cranioz.ui.icons.unicode import _DEFAULT_GLYPHS


def test_catalog_contains_required_names() -> None:
    required = {
        "home",
        "menu",
        "close",
        "settings",
        "help",
        "start",
        "forward",
        "community",
        "library",
        "news",
        "feedback",
        "contribute",
        "toggle_left",
        "toggle_right",
        "toggle_bottom",
        "new",
        "eye-open",
        "eye-closed",
        "clear",
        "drag",
        "professional_profile",
        "document_templates",
        "budget",
        "schedule",
        "procedures",
        "more_options",
        "professional_settings",
        "window_fullscreen",
        "cranioz",
        "logs",
    }
    assert required.issubset(_DEFAULT_GLYPHS.keys())


def test_catalog_has_expected_count() -> None:
    # 60 canonical + 6 Professional + 9 shell + 5 window + 1 toggle
    # + 4 L.0.2 additions + 4 Home Page project/flow actions
    # + 5 Area Editor Tab Bar actions + 4 object-list sort actions
    # + 4 object-list property actions
    # + 11 object-list context actions + 4 import-object actions
    assert len(_DEFAULT_GLYPHS) == 123


def test_svg_catalog_names_have_unicode_fallbacks() -> None:
    assert set(SVG_ICON_ASSETS).issubset(_DEFAULT_GLYPHS)


def test_split_icon_assets_match_the_split_direction() -> None:
    assert SVG_ICON_ASSETS["split_horizontal"] == ("workspace/areas/view_column.svg")
    assert SVG_ICON_ASSETS["split_vertical"] == ("workspace/areas/horizontal_view.svg")


def test_drag_icon_uses_button_asset() -> None:
    assert SVG_ICON_ASSETS["drag"] == "buttons/drag.svg"


def test_logs_icon_uses_logs_asset() -> None:
    assert SVG_ICON_ASSETS["logs"] == "home_page/top_bar/logs.svg"


def test_professional_icons_use_editor_assets() -> None:
    professional_icons = {
        "professional_profile",
        "document_templates",
        "budget",
        "schedule",
        "procedures",
        "professional_settings",
    }

    assert all(
        SVG_ICON_ASSETS[name].startswith("editors/central/professional/")
        for name in professional_icons
    )


def test_object_list_sort_icons_use_editor_assets() -> None:
    sort_icons = {
        "object_list_sort": "sort.svg",
        "object_list_sort_alpha": "sort_by_alpha.svg",
        "object_list_sort_newest": "timer_arrow_down.svg",
        "object_list_sort_oldest": "timer_arrow_up_.svg",
    }

    assert {
        name: SVG_ICON_ASSETS[name].removeprefix("editors/left/objects/") for name in sort_icons
    } == sort_icons


def test_object_list_property_icons_use_editor_assets() -> None:
    property_icons = {
        "object_list_lock": "lock.svg",
        "object_list_unlock": "lock_open.svg",
        "object_list_visibility_off": "visibility_off.svg",
        "object_list_visibility_on": "visibility_on.svg",
    }

    assert {
        name: SVG_ICON_ASSETS[name].removeprefix("editors/left/objects/") for name in property_icons
    } == property_icons


def test_object_list_context_icons_use_menu_assets() -> None:
    context_icons = {
        "object_list_copy": "file_copy.svg",
        "object_list_paste": "file_paste.svg",
        "object_list_duplicate": "duplicate.svg",
        "object_list_rename": "rename.svg",
        "object_list_delete": "delete.svg",
        "object_list_group": "group.svg",
        "object_list_export": "file_export.svg",
        "object_list_explorer": "explorer.svg",
        "object_list_show_hide": "show_hide.svg",
        "object_list_lock_unlock": "lock_unlock.svg",
        "object_list_boolean": "boolean.svg",
    }

    assert {
        name: SVG_ICON_ASSETS[name].removeprefix("editors/left/objects/menu/")
        for name in context_icons
    } == context_icons


def test_import_object_icons_use_dialog_assets() -> None:
    import_object_icons = {
        "import_object_collapse_all": "collapse_all.svg",
        "import_object_expand_all": "expand_all.svg",
        "import_object_more": "more_vert.svg",
        "import_object_search": "search.svg",
    }

    assert {
        name: SVG_ICON_ASSETS[name].removeprefix("import_object/") for name in import_object_icons
    } == import_object_icons
