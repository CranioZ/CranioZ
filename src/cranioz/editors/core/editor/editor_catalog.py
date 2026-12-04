"""EditorCatalog.

Filters registered Editor types by the context in which they can be used.
The Registry owns type resolution; the Catalog owns availability and
compatibility metadata.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from cranioz.editors.core.editor.editor_registry import EditorRegistry
    from cranioz.ui.workspace.areas.area import Area
    from cranioz.ui.workspace.areas.placement import Placement

DEFAULT_EDITOR_CATEGORY = "General"


@dataclass(frozen=True)
class EditorDescriptor:
    """User-facing metadata for a registered Editor type."""

    editor_id: str
    title: str
    category: str
    description: str = ""
    tags: tuple[str, ...] = ()
    enabled: bool = True
    reason: str = ""


class EditorCatalog:
    """Filter EditorRegistry entries for a user-facing selection context."""

    def __init__(
        self,
        registry: EditorRegistry,
        *,
        compatibility: Mapping[str, frozenset[Placement]] | None = None,
        categories: Mapping[str, str] | None = None,
        titles: Mapping[str, str] | None = None,
        descriptions: Mapping[str, str] | None = None,
        tags: Mapping[str, tuple[str, ...]] | None = None,
    ) -> None:
        self._registry = registry
        self._compatibility = dict(compatibility or {})
        self._categories = dict(categories or {})
        self._titles = dict(titles or {})
        self._descriptions = dict(descriptions or {})
        self._tags = dict(tags or {})

    @classmethod
    def empty(cls, registry: EditorRegistry) -> EditorCatalog:
        """Create a catalog that exposes every registered Editor with defaults."""
        return cls(registry)

    def descriptors(self) -> tuple[EditorDescriptor, ...]:
        """Return descriptors in EditorRegistry registration order."""
        return tuple(self._descriptor_for(editor_id) for editor_id in self._registry.identifiers())

    def editors_for_area(self, area: Area) -> tuple[EditorDescriptor, ...]:
        """Return compatible descriptors not already hosted by ``area``.

        An empty compatibility set marks an internal registration that must
        not be exposed for selection in any Area.
        """
        return tuple(
            descriptor
            for descriptor in self.descriptors()
            if self.is_compatible(descriptor.editor_id, area)
            and not area.contains(descriptor.editor_id)
        )

    def descriptor(self, editor_id: str) -> EditorDescriptor:
        """Return the descriptor for ``editor_id``.

        Raises KeyError when the Editor type is not registered.
        """
        self._registry.resolve(editor_id)
        return self._descriptor_for(editor_id)

    def is_compatible(self, editor_id: str, area: Area) -> bool:
        """Return whether a registered Editor can be hosted by ``area``.

        Missing compatibility metadata means compatible with every Placement.
        Raises KeyError when the Editor type is not registered.
        """
        self._registry.resolve(editor_id)
        placements = self._compatibility.get(editor_id)
        return placements is None or area.placement in placements

    def _descriptor_for(self, editor_id: str) -> EditorDescriptor:
        return EditorDescriptor(
            editor_id=editor_id,
            title=self._titles.get(editor_id, editor_id),
            category=self._categories.get(editor_id, DEFAULT_EDITOR_CATEGORY),
            description=self._descriptions.get(editor_id, ""),
            tags=self._tags.get(editor_id, ()),
        )
