"""Canonical SVG asset catalog for application icons."""

from __future__ import annotations

from pathlib import Path
from typing import Final

# Logical icon names are stable widget-facing identifiers. Paths are relative
# to ``assets/icons`` and may be reorganized without changing widget code.
SVG_ICON_ASSETS: Final[dict[str, str]] = {
    # Main window controls.
    "window_minimize": "common/window/minimize.svg",
    "window_maximize": "common/window/maximize.svg",
    "window_fullscreen": "common/window/fullscreen.svg",
    "window_restore": "common/window/restore.svg",
    "window_close": "common/window/close.svg",
    # Home page.
    "cranioz": "../logo/cranioz.svg",
    "sidebar_toggle": "home_page/top_bar/side_navigation.svg",
    "help": "home_page/top_bar/help.svg",
    "logs": "home_page/top_bar/logs.svg",
    "settings": "home_page/top_bar/settings_applications.svg",
    "community": "home_page/community/community.svg",
    "library": "home_page/community/library_objects.svg",
    "news": "home_page/community/news.svg",
    "feedback": "home_page/community/improve.svg",
    "contribute": "home_page/community/contribute.svg",
    "project_new": "home_page/projects/new_project.svg",
    "project_manage": "home_page/projects/edit_project.svg",
    "project_search": "home_page/projects/zoom.svg",
    "search": "home_page/projects/zoom.svg",
    "flow_manage": "home_page/flows/edit_flows.svg",
    "start": "home_page/botttom_bar/next.svg",
    "forward": "home_page/botttom_bar/next.svg",
    # Workspace shell.
    "toggle_left": "common/navigation/dock_to_left.svg",
    "menu": "common/actions/menu_home.svg",
    "home": "workspace/home_segment/home.svg",
    "more_options": "common/actions/more_options.svg",
    "toggle_bottom": "common/navigation/dock_to_bottom.svg",
    "toggle_right": "common/navigation/dock_to_right.svg",
    "new": "common/actions/add_module.svg",
    "close_module": "common/actions/close_module.svg",
    # Area Editor Tab Bar.
    "plus": "common/actions/plus.svg",
    "close": "common/actions/close_area.svg",
    "expand_content": "common/actions/expand_content.svg",
    "minimize": "common/actions/collapse_content.svg",
    "split_horizontal": "workspace/areas/view_column.svg",
    "split_vertical": "workspace/areas/horizontal_view.svg",
    # Right Area editor headers.
    "editor_header_collapse_all": "common/actions/collapse_all_editor.svg",
    "editor_header_expand_all": "common/actions/expand_all_editor.svg",
    "editor_header_more": "common/actions/more_vert_editor.svg",
    # Object-list editor.
    "object_list_collapse_all": "common/actions/collapse_all_objects.svg",
    "object_list_expand_all": "common/actions/expand_all_objects.svg",
    "object_list_focus": "common/actions/focus.svg",
    "object_list_import": "common/actions/import_object.svg",
    "object_list_more": "common/actions/more_vert_object.svg",
    "object_list_search": "common/actions/search_object.svg",
    "object_list_sort": "common/actions/sort.svg",
    "object_list_sort_alpha": "common/actions/sort_by_alpha_object.svg",
    "object_list_sort_oldest": "common/actions/timer_arrow_up_.svg",
    "object_list_sort_newest": "common/actions/timer_arrow_down.svg",
    "object_list_lock": "common/actions/lock_object.svg",
    "object_list_unlock": "common/actions/lock_open.svg",
    "object_list_visibility_off": "common/actions/visibility_off.svg",
    "object_list_visibility_on": "common/actions/visibility_on.svg",
    "object_list_copy": "common/actions/file_copy.svg",
    "object_list_paste": "common/actions/file_paste.svg",
    "object_list_duplicate": "common/actions/duplicate_menu.svg",
    "object_list_rename": "common/actions/rename.svg",
    "object_list_delete": "common/actions/delete_menu.svg",
    "object_list_group": "common/actions/group.svg",
    "object_list_export": "common/actions/file_export.svg",
    "object_list_explorer": "common/actions/explorer.svg",
    "object_list_show_hide": "common/actions/show_hide.svg",
    "object_list_lock_unlock": "common/actions/lock_unlock.svg",
    "object_list_boolean": "common/actions/boolean.svg",
    "object_list_tags": "common/actions/tags_menu.svg",
    "object_list_material": "editors/right/material/material.svg",
    "object_list_properties": "common/actions/properties.svg",
    # Dialog window controls.
    "dialog.close": "common/window/close.svg",
    "dialog.expand": "common/window/expand.svg",
    # Material editor.
    "material.close": "common/actions/close_material.svg",
    "material.delete": "common/actions/delete_material.svg",
    "material.duplicate": "common/actions/duplicate.svg",
    "material.export": "common/actions/export.svg",
    "material.filter": "common/actions/filter_material.svg",
    "material.import": "common/actions/import_material.svg",
    "material.open_in_window": "common/window/open_in_window_material.svg",
    "material.preview.cube": "editors/right/material/preview/cube.svg",
    "material.preview.cylinder": "editors/right/material/preview/cylinder.svg",
    "material.preview.sphere": "editors/right/material/preview/sphere.svg",
    "material.revert": "common/actions/revert.svg",
    "material.search": "common/actions/search_material.svg",
    "material.select": "common/actions/select_material.svg",
    # Unified Import Window.
    "import_object_collapse_all": "common/actions/collapse_all.svg",
    "import_object_expand_all": "common/actions/expand_all.svg",
    "import_object_more": "common/actions/more_vert.svg",
    "import_object_search": "common/actions/search.svg",
    # Shared widget affordances.
    "arrow_drop_down": "common/navigation/arrow_down.svg",
    "arrow_left": "common/navigation/arrow_left.svg",
    "arrow_right": "common/navigation/arrow_right.svg",
    "drag": "common/file/drag_file.svg",
    # File navigator.
    "file_navigator.arrow_back": "common/navigation/arrow_back.svg",
    "file_navigator.arrow_forward": "common/navigation/arrow_forward.svg",
    "file_navigator.arrow_up": "common/navigation/arrow_up_file.svg",
    "file_navigator.delete": "common/actions/delete_file.svg",
    "file_navigator.drag": "common/file/drag_file.svg",
    "file_navigator.favorite": "common/file/favorite_file.svg",
    "file_navigator.folder": "common/file/folder.svg",
    "file_navigator.folder_open": "common/file/folder_open.svg",
    "file_navigator.grid": "common/view/grid_file.svg",
    "file_navigator.hard_drive": "common/file/hard_drive.svg",
    "file_navigator.list": "common/view/list_file.svg",
    "file_navigator.new_folder": "common/file/new_folder_file.svg",
    "file_navigator.refresh": "common/actions/refresh.svg",
    "file_navigator.recent": "common/file/recent.svg",
    "file_navigator.save": "common/actions/save.svg",
    "file_navigator.search": "common/actions/search.svg",
    "file_navigator.settings": "common/settings/settings_file.svg",
    # Professional editor.
    "professional_profile": "editors/central/professional/professional.svg",
    "document_templates": "editors/central/professional/docs.svg",
    "budget": "editors/central/professional/wallet.svg",
    "schedule": "editors/central/professional/calendar.svg",
    "procedures": "editors/central/professional/procedures.svg",
    "professional_settings": "editors/central/professional/settings.svg",
}


def svg_icon_path(name: str, icons_root: Path) -> Path:
    """Resolve an icon name against the catalog.

    The flat ``<name>.svg`` lookup is retained for custom providers and
    incremental assets that have not yet been added to the catalog.
    """
    relative_path = SVG_ICON_ASSETS.get(name)
    if relative_path is not None:
        return icons_root / relative_path
    return icons_root / f"{name}.svg"
