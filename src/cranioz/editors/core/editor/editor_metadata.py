"""Default metadata for the user-facing EditorCatalog."""

from __future__ import annotations

from typing import Final

from cranioz.ui.workspace.areas.placement import Placement

TOMOGRAPHY_EDITOR_ID: Final = "editor.tomography"
PROFESSIONAL_EDITOR_ID: Final = "editor.professional"
OBJECT_LIST_EDITOR_ID: Final = "editor.object_list"
OBJECT_PROPERTIES_EDITOR_ID: Final = "editor.object_properties"
MATERIAL_EDITOR_ID: Final = "editor.material"
PLACEHOLDER_EDITOR_ID: Final = "editor.placeholder.no_flow"
VIEWPORT_3D_EDITOR_ID: Final = "editor.viewport_3d"
SETTINGS_EDITOR_ID: Final = "editor.settings"

EDITOR_CATEGORIES: Final[dict[str, str]] = {
    TOMOGRAPHY_EDITOR_ID: "Volume",
    VIEWPORT_3D_EDITOR_ID: "Volume",
    PROFESSIONAL_EDITOR_ID: "Professional",
    OBJECT_LIST_EDITOR_ID: "Lists",
    OBJECT_PROPERTIES_EDITOR_ID: "Properties",
    MATERIAL_EDITOR_ID: "Materials",
    SETTINGS_EDITOR_ID: "General",
}

EDITOR_COMPATIBILITY: Final[dict[str, frozenset[Placement]]] = {
    TOMOGRAPHY_EDITOR_ID: frozenset({Placement.CENTRAL}),
    PROFESSIONAL_EDITOR_ID: frozenset({Placement.CENTRAL}),
    OBJECT_LIST_EDITOR_ID: frozenset({Placement.LEFT}),
    OBJECT_PROPERTIES_EDITOR_ID: frozenset({Placement.RIGHT}),
    MATERIAL_EDITOR_ID: frozenset(
        {
            Placement.LEFT,
            Placement.CENTRAL,
            Placement.RIGHT,
            Placement.BOTTOM,
        }
    ),
    SETTINGS_EDITOR_ID: frozenset({Placement.RIGHT}),
    # Internal registrations remain available to the application but are
    # never candidates for user-facing Editor selection.
    PLACEHOLDER_EDITOR_ID: frozenset(),
    VIEWPORT_3D_EDITOR_ID: frozenset(),
}

EDITOR_TITLES: Final[dict[str, str]] = {
    TOMOGRAPHY_EDITOR_ID: "Tomography",
    VIEWPORT_3D_EDITOR_ID: "3D Viewport",
    PROFESSIONAL_EDITOR_ID: "Professional",
    OBJECT_LIST_EDITOR_ID: "Objects",
    OBJECT_PROPERTIES_EDITOR_ID: "Properties",
    MATERIAL_EDITOR_ID: "Materials",
    SETTINGS_EDITOR_ID: "Settings",
}

EDITOR_DESCRIPTIONS: Final[dict[str, str]] = {
    TOMOGRAPHY_EDITOR_ID: "Inspect image volumes in axial, coronal, sagittal, and 3D views.",
    VIEWPORT_3D_EDITOR_ID: "Inspect scene volumes and meshes in a standalone 3D viewport.",
    PROFESSIONAL_EDITOR_ID: "Manage the professional profile and preferences.",
    OBJECT_LIST_EDITOR_ID: "Browse and filter the objects in the active scene.",
    OBJECT_PROPERTIES_EDITOR_ID: "Inspect and edit properties of the selected scene object.",
    MATERIAL_EDITOR_ID: "Create, inspect, and edit reusable material definitions.",
    SETTINGS_EDITOR_ID: "Configure application and Project settings.",
}

EDITOR_TAGS: Final[dict[str, tuple[str, ...]]] = {
    TOMOGRAPHY_EDITOR_ID: ("imaging", "dicom", "mpr", "3d"),
    VIEWPORT_3D_EDITOR_ID: ("imaging", "mesh", "3d", "viewport"),
    PROFESSIONAL_EDITOR_ID: ("profile", "settings"),
    OBJECT_LIST_EDITOR_ID: ("scene", "objects", "outliner", "left"),
    OBJECT_PROPERTIES_EDITOR_ID: ("scene", "objects", "properties", "inspector", "right"),
    MATERIAL_EDITOR_ID: ("material", "materials", "library", "properties", "inspector"),
    SETTINGS_EDITOR_ID: ("settings", "configuration", "preferences"),
}
