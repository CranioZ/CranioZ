"""SceneBridge — synchronizes Scene state with the VTK renderer.

This module materializes the **RenderingAdapter** role defined in
ADR-0008 §2.4 and §5 (rule 6): a separate infrastructure component
that bridges committed Scene state to VTK. It is the only component
that observes ``Scene.revision`` and decides when the renderer must
re-synchronize.

Design constraints (see ADR-0008, implementation_plan.md §4A.3,
next_steps.md §7.4):

- The bridge observes; the renderer owns the VTK actors.
- Synchronization is synchronous on the GUI thread. No QTimer, no
  TaskManager, no lock: the payload is the Scene graph, not the
  voxel buffer.
- ``VTKSceneRenderer`` remains free of dirty-tracking logic. The
  bridge compares ``Scene.revision`` and only calls
  ``renderer.refresh()`` when the Scene actually changed.
- ``EventBus`` is accepted but not yet consumed. Event-driven
  synchronization (ObjectAdded, ObjectRemoved, ObjectTransformed)
  is future work; until then, ``sync_if_dirty()`` is the supported
  path. The parameter is kept to avoid churn on the composition
  root and on existing tests.

See scene.md §26, §51.
"""

from __future__ import annotations

from cranioz.application.event_bus import EventBus
from cranioz.domain.scene.scene import Scene
from cranioz.infrastructure.rendering.vtk_scene_renderer import (
    VTKSceneRenderer,
)


class SceneBridge:
    """Bridges Scene state to the VTK renderer (RenderingAdapter role)."""

    def __init__(
        self,
        renderer: VTKSceneRenderer,
        event_bus: EventBus,
    ) -> None:
        self._renderer = renderer
        self._event_bus = event_bus
        self._last_synced_revision: int | None = None

    # ----- Attachment -----------------------------------------------

    def attach_scene(self, scene: Scene) -> None:
        """Attach ``scene`` and perform the initial synchronization.

        The initial sync is unconditional: the renderer starts empty,
        so the first attach must populate it even if ``scene.revision``
        is 0 (the value a freshly loaded Scene has, per
        ``Scene.mark_clean()``).
        """
        self._renderer.attach_scene(scene)
        self._last_synced_revision = scene.revision

    def detach_scene(self) -> None:
        """Detach the current Scene and clear the dirty-tracking state."""
        self._renderer.detach_scene()
        self._last_synced_revision = None

    # ----- Synchronization ------------------------------------------

    def sync_if_dirty(self) -> bool:
        """Synchronize the renderer if the Scene changed since the last sync.

        Returns ``True`` when a refresh was performed, ``False`` when
        the Scene was unchanged (or no Scene is attached).

        This is the supported entry point for render-driven or
        timer-driven synchronization. It is idempotent: calling it
        twice in a row without a Scene mutation performs at most one
        refresh.
        """
        scene = self._renderer.scene
        if scene is None:
            return False
        if self._last_synced_revision == scene.revision:
            return False
        self._renderer.refresh()
        self._last_synced_revision = scene.revision
        return True

    def refresh(self) -> None:
        """Force a synchronization regardless of the revision.

        Kept for compatibility with callers that need to force a
        refresh (e.g. after a renderer-side change that does not
        mutate the Scene). Prefer ``sync_if_dirty()`` in normal use.
        """
        self._renderer.refresh()
        scene = self._renderer.scene
        self._last_synced_revision = scene.revision if scene is not None else None
