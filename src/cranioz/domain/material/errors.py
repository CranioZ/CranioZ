"""Errors raised by the material domain."""


class MaterialDomainError(ValueError):
    """Base class for material domain invariant violations."""


class MaterialDefinitionAlreadyExists(MaterialDomainError):
    """Raised when a material identifier is already registered."""


class MaterialDefinitionNotFound(MaterialDomainError):
    """Raised when a material definition cannot be resolved."""


class MaterialRevisionConflict(MaterialDomainError):
    """Raised when an edit is based on a stale material revision."""


class MaterialDefinitionInUse(MaterialDomainError):
    """Raised when a definition is still referenced by a Domain Object."""

    def __init__(self, material_id: str, object_ids: tuple[str, ...]) -> None:
        self.material_id = material_id
        self.object_ids = object_ids
        joined = ", ".join(object_ids)
        super().__init__(f"material {material_id!r} is assigned to active objects: {joined}")


class BuiltInMaterialImmutable(MaterialDomainError):
    """Raised when a built-in material is targeted by a mutating operation."""


class InvalidMaterialAssignment(MaterialDomainError):
    """Raised when a material assignment references an unavailable entity."""
