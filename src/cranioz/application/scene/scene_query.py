"""SceneQuery — read-only interface over the Scene (ADR-0008, ADR-0013).

An Editor accesses the Scene through SceneQuery. It never receives a
mutable reference. All mutations go through Commands (ADR-0007).

For the first version, this module defines the Protocol and a
reference in-memory implementation (`InMemorySceneQuery`). The
concrete adapter (backed by the real Scene) will be implemented in
Phase 4.

See editors.md §15, scene.md §24.
"""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable

from cranioz.domain.geometry.transform_composition import compose_transform_chain
from cranioz.domain.scene.transform import Transform


@runtime_checkable
class SceneQuery(Protocol):
    """Read-only interface over the Scene."""

    scene_id: str

    def get_object(self, object_id: str) -> Any | None:
        """Return the object with the given ID, or None."""
        ...

    def list_objects(self) -> tuple[str, ...]:
        """Return the IDs of all objects in the Scene."""
        ...

    def contains(self, object_id: str) -> bool:
        """Return True if the object is in the Scene."""
        ...

    def get_parent(self, object_id: str) -> str | None:
        """Return the parent ID of the object, or None if it is a root.

        Returns None when the object is not a member of the Scene.
        """
        ...

    def get_transform(self, object_id: str) -> Any | None:
        """Return the local transform of the object, or None."""
        ...

    def get_world_transform(self, object_id: str) -> Transform | None:
        """Return the composed world transform (root → object), or None.

        Composes local transforms along the Scene hierarchy from the root
        down to ``object_id``. Returns None when the object is not a member
        of the Scene.
        """
        ...


class InMemorySceneQuery:
    """Reference implementation of SceneQuery backed by a dict.

    Used by tests and by the early bootstrap before the real Scene
    is implemented. The dict is not mutated by the query; the caller
    provides it read-only.
    """

    def __init__(self, scene_id: str = "scene.default") -> None:
        self.scene_id = scene_id
        self._objects: dict[str, Any] = {}
        self._transforms: dict[str, Any] = {}
        self._parents: dict[str, str | None] = {}

    def _add(
        self,
        object_id: str,
        obj: Any,
        transform: Any = None,
    ) -> None:
        """Register an object for testing."""
        self._objects[object_id] = obj
        if transform is not None:
            self._transforms[object_id] = transform
        self._parents.setdefault(object_id, None)

    def _set_parent(self, child_id: str, parent_id: str | None) -> None:
        """Set the parent of an object for testing."""
        self._parents[child_id] = parent_id

    def get_object(self, object_id: str) -> Any | None:
        return self._objects.get(object_id)

    def list_objects(self) -> tuple[str, ...]:
        return tuple(self._objects.keys())

    def contains(self, object_id: str) -> bool:
        return object_id in self._objects

    def get_transform(self, object_id: str) -> Any | None:
        return self._transforms.get(object_id)

    def get_parent(self, object_id: str) -> str | None:
        return self._parents.get(object_id)

    def get_world_transform(self, object_id: str) -> Transform | None:
        """Return the composed world transform (root → object), or None."""
        if not self.contains(object_id):
            return None
        chain: list[Transform] = []
        current: str | None = object_id
        while current is not None:
            t = self._transforms.get(current)
            if t is not None:
                chain.append(t)
            current = self._parents.get(current)
        if not chain:
            return Transform.identity()
        # chain is leaf-to-root; compose root-to-leaf
        return compose_transform_chain(list(reversed(chain)))
