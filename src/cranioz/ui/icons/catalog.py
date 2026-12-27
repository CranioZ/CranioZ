"""Canonical SVG asset catalog for application icons."""

from __future__ import annotations

from pathlib import Path
from typing import Final

# Logical icon names are stable widget-facing identifiers. Paths are relative
# to ``assets/icons`` and may be reorganized without changing widget code.
SVG_ICON_ASSETS: Final[dict[str, str]] = {
    # Main window controls.
    "window_minimize": "main_window/minimize.svg",
    "window_maximize": "main_window/maximize.svg",
    "window_fullscreen": "main_window/fullscreen.svg",
    "window_restore": "main_window/restore.svg",
    "window_close": "main_window/close.svg",
    # Home page.
    "cranioz": "home_page/cranioz/cranioz.svg",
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
    "toggle_left": "workspace/home_segment/dock_to_left.svg",
    "menu": "workspace/home_segment/menu.svg",
    "home": "workspace/home_segment/home.svg",
    "more_options": "workspace/extra_segment/more_options.svg",
    "toggle_bottom": "workspace/extra_segment/dock_to_bottom.svg",
    "toggle_right": "workspace/extra_segment/dock_to_right.svg",
    "new": "workspace/modules_segment/add_module.svg",
    "close_module": "workspace/modules_segment/close_module.svg",
    # Area Editor Tab Bar.
    "plus": "workspace/areas/plus.svg",
    "close": "workspace/areas/close.svg",
    "expand_content": "workspace/areas/expand_content.svg",
    "minimize": "workspace/areas/collapse_content.svg",
    "split_horizontal": "workspace/areas/view_column.svg",
    "split_vertical": "workspace/areas/horizontal_view.svg",
    # Right Area editor headers.
    "editor_header_collapse_all": "editors/collapse_all.svg",
    "editor_header_expand_all": "editors/expand_all.svg",
    "editor_header_more": "editors/more_vert.svg",
    # Object-list editor.
    "object_list_collapse_all": "editors/left/objects/collapse_all.svg",
    "object_list_expand_all": "editors/left/objects/expand_all.svg",
    "object_list_focus": "editors/left/objects/focus.svg",
    "object_list_import": "editors/left/objects/import.svg",
    "object_list_more": "editors/left/objects/more_vert.svg",
    "object_list_search": "editors/left/objects/search.svg",
    "object_list_sort": "editors/left/objects/sort.svg",
    "object_list_sort_alpha": "editors/left/objects/sort_by_alpha.svg",
    "object_list_sort_oldest": "editors/left/objects/timer_arrow_up_.svg",
    "object_list_sort_newest": "editors/left/objects/timer_arrow_down.svg",
    "object_list_lock": "editors/left/objects/lock.svg",
    "object_list_unlock": "editors/left/objects/lock_open.svg",
    "object_list_visibility_off": "editors/left/objects/visibility_off.svg",
    "object_list_visibility_on": "editors/left/objects/visibility_on.svg",
    "object_list_copy": "editors/left/objects/menu/file_copy.svg",
    "object_list_paste": "editors/left/objects/menu/file_paste.svg",
    "object_list_duplicate": "editors/left/objects/menu/duplicate.svg",
    "object_list_rename": "editors/left/objects/menu/rename.svg",
    "object_list_delete": "editors/left/objects/menu/delete.svg",
    "object_list_group": "editors/left/objects/menu/group.svg",
    "object_list_export": "editors/left/objects/menu/file_export.svg",
    "object_list_explorer": "editors/left/objects/menu/explorer.svg",
    "object_list_show_hide": "editors/left/objects/menu/show_hide.svg",
    "object_list_lock_unlock": "editors/left/objects/menu/lock_unlock.svg",
    "object_list_boolean": "editors/left/objects/menu/boolean.svg",
    "object_list_tags": "editors/left/objects/menu/tags.svg",
    "object_list_material": "editors/right/material/material.svg",
    "object_list_properties": "editors/left/objects/menu/properties.svg",
    # Dialog window controls.
    "dialog.close": "dialog/close.svg",
    "dialog.expand": "dialog/expand.svg",
    # Material editor.
    "material.close": "editors/right/material/close.svg",
    "material.delete": "editors/right/material/delete.svg",
    "material.duplicate": "editors/right/material/duplicate.svg",
    "material.export": "editors/right/material/export.svg",
    "material.filter": "editors/right/material/filter.svg",
    "material.import": "editors/right/material/import.svg",
    "material.open_in_window": "editors/right/material/open_in_window.svg",
    "material.preview.cube": "editors/right/material/preview/cube.svg",
    "material.preview.cylinder": "editors/right/material/preview/cylinder.svg",
    "material.preview.sphere": "editors/right/material/preview/sphere.svg",
    "material.revert": "editors/right/material/revert.svg",
    "material.search": "editors/right/material/search.svg",
    "material.select": "editors/right/material/select.svg",
    # Unified Import Window.
    "import_object_collapse_all": "import_object/collapse_all.svg",
    "import_object_expand_all": "import_object/expand_all.svg",
    "import_object_more": "import_object/more_vert.svg",
    "import_object_search": "import_object/search.svg",
    # Shared widget affordances.
    "arrow_drop_down": "widgets/arrow_drop_down.svg",
    "arrow_left": "widgets/arrow_left.svg",
    "arrow_right": "widgets/arrow_right.svg",
    "drag": "widgets/drag.svg",
    # File navigator.
    "file_navigator.arrow_back": "file_navigator/arrow_back.svg",
    "file_navigator.arrow_forward": "file_navigator/arrow_forward.svg",
    "file_navigator.arrow_up": "file_navigator/arrow_up.svg",
    "file_navigator.delete": "file_navigator/delete.svg",
    "file_navigator.drag": "file_navigator/drag.svg",
    "file_navigator.favorite": "file_navigator/favorite.svg",
    "file_navigator.folder": "file_navigator/folder.svg",
    "file_navigator.folder_open": "file_navigator/folder_open.svg",
    "file_navigator.grid": "file_navigator/grid.svg",
    "file_navigator.hard_drive": "file_navigator/hard_drive.svg",
    "file_navigator.list": "file_navigator/list.svg",
    "file_navigator.new_folder": "file_navigator/new_folder.svg",
    "file_navigator.refresh": "file_navigator/refresh.svg",
    "file_navigator.recent": "file_navigator/recent.svg",
    "file_navigator.save": "file_navigator/save.svg",
    "file_navigator.search": "file_navigator/search.svg",
    "file_navigator.settings": "file_navigator/settings.svg",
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
