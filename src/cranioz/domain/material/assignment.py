"""Material Assignment.

Associates a Domain Object with a Material Definition. Belongs to the
Domain Object, not to the Scene. The initial implementation supports one
material assignment per entire object.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class MaterialAssignment:
    """Explicit relationship between a Domain Object and a Material Definition.

    Attributes:
        object_id: The Domain Object identifier.
        material_id: The Material Definition identifier (or None when no
            assignment exists).
    """

    object_id: str
    material_id: str | None = None

    @property
    def is_assigned(self) -> bool:
        """Return True when a material is explicitly assigned."""
        return self.material_id is not None
