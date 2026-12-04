"""Default metadata for the user-facing EditorCatalog."""

from __future__ import annotations

from typing import Final

from cranioz.ui.workspace.areas.placement import Placement

TOMOGRAPHY_EDITOR_ID: Final = "editor.tomography"
PROFESSIONAL_EDITOR_ID: Final = "editor.professional"
OBJECT_LIST_EDITOR_ID: Final = "editor.object_list"
PLACEHOLDER_EDITOR_ID: Final = "editor.placeholder.no_flow"
MESH_DEBUG_EDITOR_ID: Final = "editor.mesh_debug"

EDITOR_CATEGORIES: Final[dict[str, str]] = {
    TOMOGRAPHY_EDITOR_ID: "Visualization",
    PROFESSIONAL_EDITOR_ID: "Information",
    OBJECT_LIST_EDITOR_ID: "Information",
}

EDITOR_COMPATIBILITY: Final[dict[str, frozenset[Placement]]] = {
    TOMOGRAPHY_EDITOR_ID: frozenset({Placement.CENTRAL}),
    PROFESSIONAL_EDITOR_ID: frozenset({Placement.CENTRAL}),
    OBJECT_LIST_EDITOR_ID: frozenset({Placement.LEFT}),
    # Internal registrations remain available to the application but are
    # never candidates for user-facing Editor selection.
    PLACEHOLDER_EDITOR_ID: frozenset(),
    MESH_DEBUG_EDITOR_ID: frozenset(),
}

EDITOR_TITLES: Final[dict[str, str]] = {
    TOMOGRAPHY_EDITOR_ID: "Tomography",
    PROFESSIONAL_EDITOR_ID: "Professional",
    OBJECT_LIST_EDITOR_ID: "Objects",
}

EDITOR_DESCRIPTIONS: Final[dict[str, str]] = {
    TOMOGRAPHY_EDITOR_ID: "Inspect image volumes in axial, coronal, sagittal, and 3D views.",
    PROFESSIONAL_EDITOR_ID: "Manage the professional profile and preferences.",
    OBJECT_LIST_EDITOR_ID: "Browse and filter the objects in the active scene.",
}

EDITOR_TAGS: Final[dict[str, tuple[str, ...]]] = {
    TOMOGRAPHY_EDITOR_ID: ("imaging", "dicom", "mpr", "3d"),
    PROFESSIONAL_EDITOR_ID: ("profile", "settings"),
    OBJECT_LIST_EDITOR_ID: ("scene", "objects", "outliner", "left"),
}
