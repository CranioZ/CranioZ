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
        material_version: Exact definition version referenced by the object.
    """

    object_id: str
    material_id: str | None = None
    material_version: int | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.object_id, str) or not self.object_id.strip():
            raise ValueError("object_id must be a non-empty string")
        if self.material_id is not None and (
            not isinstance(self.material_id, str) or not self.material_id.strip()
        ):
            raise ValueError("material_id must be a non-empty string or None")
        if self.material_id is None and self.material_version is not None:
            raise ValueError("material_version must be None when material_id is None")
        if self.material_id is not None and self.material_version is None:
            raise ValueError("material_version is required when material_id is set")
        if self.material_version is not None and self.material_version < 1:
            raise ValueError("material_version must be >= 1")

    @property
    def is_assigned(self) -> bool:
        """Return True when a material is explicitly assigned."""
        return self.material_id is not None
