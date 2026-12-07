"""AreaEditorController.

Orchestrates attaching, detaching, and moving Editors between Areas
that already exist in the Workspace.

Contract (workspace.md §4.4, §5.5, §6.5; ADR-0001 §4.1):

- The Area hosts Editors directly (no EditorHost).
- Within a single Area, each editor_id is unique.
- Attaching moves an existing instance between Areas; it never
  duplicates an editor_id.
- Detaching never disposes the Editor. Disposal belongs to the
  Workspace teardown (``Workspace.clear()``).
- The EditorLayoutSpec is reconciled, not regenerated: existing
  SPLIT/STACK structure and direction are preserved. Only the
  leaves are added or removed.
- User interactions update the model; the renderer never silently
  alters structure (workspace.md §5.5).

The controller is UI-only. It depends on AreaManager and, optionally,
on EditorRegistry (for ``attach_by_id``) and EditorCatalog (for
``candidates_for``). It has no dependency on Workspace, Scene,
Commands, or Modules.
"""

from __future__ import annotations

import logging
from typing import Any

from cranioz.editors.core.editor.base_editor import Editor
from cranioz.editors.core.editor.editor_catalog import EditorCatalog, EditorDescriptor
from cranioz.editors.core.editor.editor_registry import EditorRegistry
from cranioz.ui.workspace.areas.area import Area, AreaError
from cranioz.ui.workspace.areas.area_manager import AreaManager
from cranioz.ui.workspace.areas.editor_layout_spec import (
    EditorLayoutSpec,
    EditorStackOrientation,
    LayoutType,
    SplitDirection,
)

_logger = logging.getLogger(__name__)


class AreaEditorControllerError(RuntimeError):
    """Raised when an Area editor operation cannot be completed."""


class AreaEditorController:
    """Attach, detach, and move Editors between existing Areas."""

    def __init__(
        self,
        area_manager: AreaManager,
        editor_registry: EditorRegistry | None = None,
        editor_catalog: EditorCatalog | None = None,
    ) -> None:
        self._area_manager = area_manager
        self._editor_registry = editor_registry
        self._editor_catalog = editor_catalog
        self._available: tuple[Editor, ...] = ()

    # ----- Catalog candidates ---------------------------------------

    def candidates_for(self, area_id: str) -> tuple[EditorDescriptor, ...]:
        """Return Editor descriptors that can be attached to ``area_id``.

        Returns an empty tuple when no catalog was injected. Raises
        AreaEditorControllerError when the Area is unknown.
        """
        if self._editor_catalog is None:
            return ()

        area = self._area_manager.get(area_id)
        if area is None:
            raise AreaEditorControllerError(f"area_id not registered: {area_id}")
        return self._editor_catalog.editors_for_area(area)

    # ----- Available Editors (for the plus overlay) -----------------

    def set_available(self, editors: tuple[Editor, ...]) -> None:
        """Set the Editors offered by the plus overlay.

        The Workspace is the owner of the instances. The controller
        only exposes them; it never creates them implicitly.
        """
        self._available = tuple(editors)

    def available_editors(self) -> tuple[Editor, ...]:
        return self._available

    # ----- Attach / detach / move -----------------------------------

    def attach(self, editor: Editor, area_id: str) -> None:
        """Attach an Editor instance to an existing Area.

        If the same editor_id is hosted by another Area in the same
        AreaManager, the instance is moved (removed from the source,
        added to the target). If it is already hosted by the target
        Area, the operation is a no-op and a warning is logged.

        Raises AreaEditorControllerError if the target Area is unknown.
        """
        target = self._area_manager.get(area_id)
        if target is None:
            raise AreaEditorControllerError(f"area_id not registered: {area_id}")

        if target.contains(editor.editor_id):
            _logger.warning(
                "AreaEditorController: editor_id %r already hosted by area %r; attach ignored",
                editor.editor_id,
                area_id,
            )
            return

        source = self._find_hosting_area(editor.editor_id, exclude=area_id)
        if source is not None:
            self._detach_from(source, editor.editor_id)
            self._sync_spec(source)

        try:
            target.add_editor(editor)
        except AreaError as exc:
            _logger.warning(
                "AreaEditorController: add_editor rejected %r: %s",
                editor.editor_id,
                exc,
            )
            return

        self._sync_spec(target)
        if source is None:
            _logger.info(
                "AreaEditorController: attached editor_id=%r to area_id=%r",
                editor.editor_id,
                area_id,
            )
        else:
            _logger.info(
                "AreaEditorController: moved editor_id=%r from area_id=%r to area_id=%r",
                editor.editor_id,
                source.area_id,
                area_id,
            )

    def attach_by_id(self, editor_id: str, area_id: str, **kwargs: Any) -> Editor:
        """Create an Editor via EditorRegistry and attach it.

        Raises AreaEditorControllerError if no registry was injected
        or if the editor_id is not registered.
        """
        if self._editor_registry is None:
            raise AreaEditorControllerError(
                "attach_by_id requires an EditorRegistry; none was provided"
            )
        kwargs.setdefault("editor_id", editor_id)
        editor = self._editor_registry.create(editor_id, **kwargs)
        self.attach(editor, area_id)
        return editor

    def detach(self, editor_id: str, area_id: str) -> Editor | None:
        """Detach an Editor from an Area without disposing it.

        Returns the removed instance, or None if the Area does not
        host the editor_id or the Area is unknown.
        """
        area = self._area_manager.get(area_id)
        if area is None:
            _logger.info("AreaEditorController: detach from unknown area %r ignored", area_id)
            return None

        removed = self._detach_from(area, editor_id)
        if removed is None:
            _logger.info(
                "AreaEditorController: detach of %r from %r ignored (not hosted)",
                editor_id,
                area_id,
            )
            return None

        self._sync_spec(area)
        _logger.info(
            "AreaEditorController: detached editor_id=%r from area_id=%r",
            editor_id,
            area_id,
        )
        return removed

    def move(self, editor_id: str, from_area_id: str, to_area_id: str) -> Editor | None:
        """Move an Editor between two registered Areas.

        Returns the moved instance, or None if the source does not
        host it (nothing is done to the target in that case).
        """
        if from_area_id == to_area_id:
            return self._area_manager.require(from_area_id).get_editor(editor_id)

        source = self._area_manager.get(from_area_id)
        target = self._area_manager.get(to_area_id)
        if source is None or target is None:
            return None

        editor = source.get_editor(editor_id)
        if editor is None:
            return None

        self._detach_from(source, editor_id)
        try:
            target.add_editor(editor)
        except AreaError as exc:
            # Restore the source, since the target rejected the move.
            source.add_editor(editor)
            _logger.warning(
                "AreaEditorController: move of %r to %r rejected: %s",
                editor_id,
                to_area_id,
                exc,
            )
            return None

        self._sync_spec(source)
        self._sync_spec(target)
        _logger.info(
            "AreaEditorController: moved editor_id=%r from area_id=%r to area_id=%r",
            editor_id,
            from_area_id,
            to_area_id,
        )
        return editor

    def split_with_duplicate(
        self,
        area_id: str,
        source_editor_id: str,
        duplicate: Editor,
        direction: SplitDirection,
    ) -> tuple[Editor, ...]:
        """Add an independent duplicate and split its source pane."""
        area = self._area_manager.require(area_id)
        source = area.get_editor(source_editor_id)
        if source is None:
            raise AreaEditorControllerError(
                f"editor_id is not hosted by area {area_id!r}: {source_editor_id!r}"
            )
        if area.contains(duplicate.editor_id):
            raise AreaEditorControllerError(
                f"editor_id already hosted by area {area_id!r}: {duplicate.editor_id!r}"
            )

        current = area.editor_layout_spec or EditorLayoutSpec.leaf(source_editor_id)
        split_spec = self._split_spec_at_editor(
            current,
            source_editor_id,
            duplicate.editor_id,
            direction,
        )
        if split_spec is current:
            raise AreaEditorControllerError(
                f"source editor is not present in area layout: {source_editor_id!r}"
            )

        area.add_editor(duplicate)
        try:
            area.set_editor_layout_spec(split_spec)
        except Exception:
            area.remove_editor(duplicate.editor_id)
            raise
        _logger.info(
            "AreaEditorController: duplicated editor_id=%r as %r in area_id=%r",
            source_editor_id,
            duplicate.editor_id,
            area_id,
        )
        return area.editors()

    # ----- Internals ------------------------------------------------

    def _find_hosting_area(self, editor_id: str, *, exclude: str | None = None) -> Area | None:
        for area in self._area_manager.areas():
            if exclude is not None and area.area_id == exclude:
                continue
            if area.contains(editor_id):
                return area
        return None

    def _detach_from(self, area: Area, editor_id: str) -> Editor | None:
        return area.remove_editor(editor_id)

    # ----- Spec reconciliation --------------------------------------

    def _sync_spec(self, area: Area) -> None:
        """Reconcile the Area's EditorLayoutSpec with its Editors.

        Rules (workspace.md §5.5, §6.5):
        - Empty Area: the spec is cleared.
        - No existing spec: a flat LEAF/STACK spec is produced.
        - Existing LEAF with two Editors: converted to a HORIZONTAL
          STACK with the two leaves.
        - Existing SPLIT/STACK: the leaf is appended or removed; the
          direction and orientation are preserved.
        - When a SPLIT or STACK collapses to a single leaf, the node
          is replaced by that leaf.
        """
        editors = area.editors()
        if not editors:
            area.set_editor_layout_spec(None)
            return

        current = area.editor_layout_spec
        if current is None:
            area.set_editor_layout_spec(self._flat_spec(editors))
            return

        reconciled = self._reconcile(current, tuple(e.editor_id for e in editors))
        area.set_editor_layout_spec(reconciled)

    def _flat_spec(self, editors: tuple[Editor, ...]) -> EditorLayoutSpec:
        if len(editors) == 1:
            return EditorLayoutSpec.leaf(editors[0].editor_id)
        return EditorLayoutSpec.stack(
            children=tuple(EditorLayoutSpec.leaf(e.editor_id) for e in editors),
            direction=SplitDirection.HORIZONTAL,
            orientation=EditorStackOrientation.BOTTOM,
        )

    def _reconcile(
        self,
        spec: EditorLayoutSpec,
        editor_ids: tuple[str, ...],
    ) -> EditorLayoutSpec:
        if spec.type is LayoutType.LEAF:
            if len(editor_ids) == 1:
                return EditorLayoutSpec.leaf(editor_ids[0])
            return EditorLayoutSpec.stack(
                children=tuple(EditorLayoutSpec.leaf(eid) for eid in editor_ids),
                direction=SplitDirection.HORIZONTAL,
                orientation=EditorStackOrientation.BOTTOM,
            )

        # SPLIT: rebuild the leaves in the requested order, preserving
        # direction and (for STACK) orientation.
        children = tuple(EditorLayoutSpec.leaf(eid) for eid in editor_ids)
        if len(children) == 1:
            return children[0]
        if len(children) < 2:
            # Defensive: an empty children tuple cannot happen for a
            # non-empty Area, but be explicit.
            raise AreaEditorControllerError(
                "Cannot reconcile a SPLIT spec with fewer than two children"
            )

        if spec.stacked:
            orientation = spec.orientation or EditorStackOrientation.BOTTOM
            return EditorLayoutSpec.stack(
                children=children,
                direction=spec.direction or SplitDirection.HORIZONTAL,
                orientation=orientation,
            )

        return EditorLayoutSpec.split(
            direction=spec.direction or SplitDirection.HORIZONTAL,
            children=children,
        )

    def _split_spec_at_editor(
        self,
        node: EditorLayoutSpec,
        source_editor_id: str,
        duplicate_editor_id: str,
        direction: SplitDirection,
    ) -> EditorLayoutSpec:
        """Duplicate the pane containing the source editor."""
        if node.type is LayoutType.LEAF:
            if node.editor_id != source_editor_id:
                return node
            return EditorLayoutSpec.split(
                direction,
                (node, EditorLayoutSpec.leaf(duplicate_editor_id)),
            )

        if node.stacked and self._contains_editor(node, source_editor_id):
            return EditorLayoutSpec.split(
                direction,
                (node, EditorLayoutSpec.leaf(duplicate_editor_id)),
            )

        children: list[EditorLayoutSpec] = []
        changed = False
        for child in node.children:
            split_child = self._split_spec_at_editor(
                child,
                source_editor_id,
                duplicate_editor_id,
                direction,
            )
            children.append(split_child)
            changed = changed or split_child is not child

        if not changed:
            return node
        return EditorLayoutSpec.split(
            node.direction or SplitDirection.HORIZONTAL,
            tuple(children),
        )

    @staticmethod
    def _contains_editor(node: EditorLayoutSpec, editor_id: str) -> bool:
        if node.type is LayoutType.LEAF:
            return node.editor_id == editor_id
        return any(
            AreaEditorController._contains_editor(child, editor_id) for child in node.children
        )
