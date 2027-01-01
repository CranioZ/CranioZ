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
    "sidebar_toggle": "common/dock/side_navigation.svg",
    "help": "common/help/help.svg",
    "logs": "common/help/logs.svg",
    "settings": "common/settings/settings.svg",
    "community": "common/home/community.svg",
    "library": "common/home/library_objects.svg",
    "news": "common/home/news.svg",
    "feedback": "common/home/improve.svg",
    "contribute": "common/home/contribute.svg",
    "project_new": "common/file/new_folder.svg",
    "project_manage": "common/actions/edit.svg",
    "project_search": "common/actions/search.svg",
    "search": "common/actions/search.svg",
    "flow_manage": "common/actions/edit.svg",
    "start": "common/navigation/arrow_forward.svg",
    "forward": "common/navigation/arrow_forward.svg",
    # Workspace shell.
    "toggle_left": "common/dock/dock_to_left.svg",
    "menu": "views/menu_home.svg",
    "home": "common/home/home.svg",
    "more_options": "common/widget/more_vert.svg",
    "toggle_bottom": "common/dock/dock_to_bottom.svg",
    "toggle_right": "common/dock/dock_to_right.svg",
    "new": "common/actions/add_module.svg",
    "close_module": "common/window/close.svg",
    # Area Editor Tab Bar.
    "plus": "common/actions/add_module.svg",
    "close": "common/window/close.svg",
    "expand_content": "common/window/expand.svg",
    "minimize": "common/window/collapse_content.svg",
    "split_horizontal": "common/view/view_column.svg",
    "split_vertical": "common/view/horizontal_view.svg",
    # Right Area editor headers.
    "editor_header_collapse_all": "common/widget/collapse_all.svg",
    "editor_header_expand_all": "common/widget/expand_all.svg",
    "editor_header_more": "common/widget/more_vert.svg",
    # Object-list editor.
    "object_list_collapse_all": "common/widget/collapse_all.svg",
    "object_list_expand_all": "common/widget/expand_all.svg",
    "object_list_focus": "common/filter/focus.svg",
    "object_list_import": "editors/left/objects/import.svg",
    "object_list_more": "common/widget/more_vert.svg",
    "object_list_search": "common/actions/search.svg",
    "object_list_sort": "common/sort/sort.svg",
    "object_list_sort_alpha": "common/sort/sort_by_alpha.svg",
    "object_list_sort_oldest": "common/sort/timer_arrow_up_.svg",
    "object_list_sort_newest": "common/sort/timer_arrow_down.svg",
    "object_list_lock": "common/actions/lock.svg",
    "object_list_unlock": "common/actions/unlock.svg",
    "object_list_visibility_off": "common/visibility/visibility_off.svg",
    "object_list_visibility_on": "common/visibility/visibility_on.svg",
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
    "object_list_material": "editors/right/material/material.svg",
    "object_list_properties": "common/actions/properties.svg",
    # Dialog window controls.
    "dialog.close": "common/window/close.svg",
    "dialog.expand": "common/window/expand.svg",
    # Material editor.
    "material.close": "common/window/close.svg",
    "material.delete": "common/file/delete.svg",
    "material.duplicate": "common/file/duplicate.svg",
    "material.export": "common/file/export.svg",
    "material.filter": "common/filter/filter.svg",
    "material.import": "editors/left/objects/import.svg",
    "material.open_in_window": "common/window/expand.svg",
    "material.preview.cube": "editors/right/material/preview/cube.svg",
    "material.preview.cylinder": "editors/right/material/preview/cylinder.svg",
    "material.preview.sphere": "editors/right/material/preview/sphere.svg",
    "material.revert": "common/actions/revert.svg",
    "material.search": "common/actions/search.svg",
    "material.select": "common/actions/select_material.svg",
    # Unified Import Window.
    "import_object_collapse_all": "common/widget/collapse_all.svg",
    "import_object_expand_all": "common/widget/expand_all.svg",
    "import_object_more": "common/widget/more_vert.svg",
    "import_object_search": "common/actions/search.svg",
    # Shared widget affordances.
    "arrow_drop_down": "common/navigation/arrow_down.svg",
    "arrow_left": "common/navigation/arrow_left.svg",
    "arrow_right": "common/navigation/arrow_right.svg",
    "drag": "common/widget/drag_file.svg",
    # File navigator.
    "file_navigator.arrow_back": "common/navigation/arrow_back.svg",
    "file_navigator.arrow_forward": "common/navigation/arrow_forward.svg",
    "file_navigator.arrow_up": "common/navigation/arrow_up_file.svg",
    "file_navigator.delete": "common/file/delete.svg",
    "file_navigator.drag": "common/widget/drag_file.svg",
    "file_navigator.favorite": "common/file/favorite.svg",
    "file_navigator.folder": "common/file/folder.svg",
    "file_navigator.folder_open": "common/file/folder_open.svg",
    "file_navigator.grid": "common/view/view_grid.svg",
    "file_navigator.hard_drive": "common/file/hard_drive.svg",
    "file_navigator.list": "common/view/horizontal_view.svg",
    "file_navigator.new_folder": "common/file/new_folder.svg",
    "file_navigator.refresh": "common/actions/refresh.svg",
    "file_navigator.recent": "common/file/recent.svg",
    "file_navigator.save": "common/file/save.svg",
    "file_navigator.search": "common/actions/search.svg",
    "file_navigator.settings": "common/settings/settings.svg",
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
