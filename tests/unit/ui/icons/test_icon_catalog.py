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
        "arrow_drop_down",
        "arrow_left",
        "arrow_right",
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
    # Baseline catalog plus file navigator, widget, dialog, and Material icons.
    assert len(_DEFAULT_GLYPHS) == 165


def test_svg_catalog_names_have_unicode_fallbacks() -> None:
    missing = sorted(set(SVG_ICON_ASSETS) - set(_DEFAULT_GLYPHS))
    assert not missing, f"Missing Unicode fallbacks in _DEFAULT_GLYPHS: {missing}"


def test_split_icon_assets_match_the_split_direction() -> None:
    assert SVG_ICON_ASSETS["split_horizontal"] == "common/view/view_column.svg"
    assert SVG_ICON_ASSETS["split_vertical"] == "common/view/horizontal_view.svg"


def test_editor_header_icons_use_widget_assets() -> None:
    editor_header_icons = {
        "editor_header_collapse_all": "common/widget/collapse_all.svg",
        "editor_header_expand_all": "common/widget/expand_all.svg",
        "editor_header_more": "common/widget/more_vert.svg",
    }

    assert {name: SVG_ICON_ASSETS[name] for name in editor_header_icons} == editor_header_icons


def test_widget_icons_use_common_assets() -> None:
    widget_icons = {
        "arrow_drop_down": "common/navigation/arrow_down.svg",
        "arrow_left": "common/navigation/arrow_left.svg",
        "arrow_right": "common/navigation/arrow_right.svg",
        "drag": "common/widget/drag_file.svg",
    }

    assert {name: SVG_ICON_ASSETS[name] for name in widget_icons} == widget_icons


def test_dialog_and_material_icons_use_expected_assets() -> None:
    expected = {
        "dialog.close": "common/window/close.svg",
        "dialog.expand": "common/window/expand.svg",
        "material.filter": "common/filter/filter.svg",
        "material.open_in_window": "common/window/expand.svg",
        "material.preview.cube": "editors/right/material/preview/cube.svg",
        "material.preview.cylinder": "editors/right/material/preview/cylinder.svg",
        "material.preview.sphere": "editors/right/material/preview/sphere.svg",
        "material.search": "common/actions/search.svg",
    }
    assert {name: SVG_ICON_ASSETS[name] for name in expected} == expected


def test_logs_icon_uses_logs_asset() -> None:
    assert SVG_ICON_ASSETS["logs"] == "common/help/logs.svg"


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


def test_object_list_sort_icons_use_sort_assets() -> None:
    sort_icons = {
        "object_list_sort": "common/sort/sort.svg",
        "object_list_sort_alpha": "common/sort/sort_by_alpha.svg",
        "object_list_sort_newest": "common/sort/timer_arrow_down.svg",
        "object_list_sort_oldest": "common/sort/timer_arrow_up_.svg",
    }

    assert {name: SVG_ICON_ASSETS[name] for name in sort_icons} == sort_icons


def test_object_list_property_icons_use_proper_assets() -> None:
    property_icons = {
        "object_list_lock": "common/actions/lock.svg",
        "object_list_unlock": "common/actions/unlock.svg",
        "object_list_visibility_off": "common/visibility/visibility_off.svg",
        "object_list_visibility_on": "common/visibility/visibility_on.svg",
    }

    assert {name: SVG_ICON_ASSETS[name] for name in property_icons} == property_icons


def test_object_list_context_icons_use_proper_assets() -> None:
    context_icons = {
        "object_list_copy": "common/file/file_copy.svg",
        "object_list_paste": "common/file/file_paste.svg",
        "object_list_duplicate": "common/file/duplicate.svg",
        "object_list_rename": "common/file/rename.svg",
        "object_list_delete": "common/file/delete.svg",
        "object_list_group": "common/actions/group.svg",
        "object_list_export": "common/file/file_export.svg",
        "object_list_explorer": "common/file/explorer.svg",
        "object_list_show_hide": "common/visibility/show_hide.svg",
        "object_list_boolean": "geometry/boolean.svg",
        "object_list_tags": "common/filter/tags.svg",
    }

    assert {name: SVG_ICON_ASSETS[name] for name in context_icons} == context_icons


def test_import_object_icons_use_widget_assets() -> None:
    import_object_icons = {
        "import_object_collapse_all": "common/widget/collapse_all.svg",
        "import_object_expand_all": "common/widget/expand_all.svg",
        "import_object_more": "common/widget/more_vert.svg",
        "import_object_search": "common/actions/search.svg",
    }

    assert {name: SVG_ICON_ASSETS[name] for name in import_object_icons} == import_object_icons
