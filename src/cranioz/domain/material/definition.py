"""Material Definition.

A reusable domain entity describing a material. Contains identity,
classification, visual properties, optional mechanical properties,
metadata, provenance, and version/revision information.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from math import isfinite

from cranioz.domain.material.classification import MaterialClassification


class MaterialOrigin(StrEnum):
    """Ownership and provenance origin of a material definition."""

    BUILT_IN = "built-in"
    PROJECT = "project"
    IMPORTED = "imported"
    DERIVED = "derived"


@dataclass(frozen=True)
class VisualProperties:
    """Renderer-independent visual properties of a material."""

    base_color: tuple[float, float, float] = (0.8, 0.8, 0.8)
    opacity: float = 1.0
    roughness: float = 0.5
    metallic: float = 0.0
    reflectivity: float = 0.5

    def __post_init__(self) -> None:
        if len(self.base_color) != 3:
            raise ValueError("base_color must contain three RGB components")
        if any(
            not isfinite(component) or not 0.0 <= component <= 1.0 for component in self.base_color
        ):
            raise ValueError("base_color components must be finite values between 0.0 and 1.0")
        if not isfinite(self.opacity) or not 0.0 <= self.opacity <= 1.0:
            raise ValueError("opacity must be between 0.0 and 1.0")
        if not isfinite(self.roughness) or not 0.0 <= self.roughness <= 1.0:
            raise ValueError("roughness must be between 0.0 and 1.0")
        if not isfinite(self.metallic) or not 0.0 <= self.metallic <= 1.0:
            raise ValueError("metallic must be between 0.0 and 1.0")
        if not isfinite(self.reflectivity) or not 0.0 <= self.reflectivity <= 1.0:
            raise ValueError("reflectivity must be between 0.0 and 1.0")


@dataclass(frozen=True)
class MechanicalProperties:
    """Optional mechanical properties of a material.

    Uses SI canonical units: Pa for modulus/stress, kg/m^3 for density,
    dimensionless for Poisson's ratio.
    """

    young_modulus: float | None = None  # Pa
    poisson_ratio: float | None = None
    density: float | None = None  # kg/m^3
    constitutive_model: str | None = None
    anisotropy: str | None = None

    def __post_init__(self) -> None:
        if self.young_modulus is not None and (
            not isfinite(self.young_modulus) or self.young_modulus <= 0.0
        ):
            raise ValueError("young_modulus must be a finite positive value")
        if self.density is not None and (not isfinite(self.density) or self.density <= 0.0):
            raise ValueError("density must be a finite positive value")
        if self.poisson_ratio is not None and (
            not isfinite(self.poisson_ratio) or not -1.0 <= self.poisson_ratio <= 0.5
        ):
            raise ValueError("poisson_ratio must be between -1.0 and 0.5")


@dataclass(frozen=True)
class MaterialProvenance:
    """Provenance information for a material definition.

    Distinguishes built-in, project-created, imported, and derived definitions.
    """

    origin: MaterialOrigin
    manufacturer: str | None = None
    supplier: str | None = None
    material_standard: str | None = None
    commercial_designation: str | None = None
    source_reference: str | None = None
    author: str | None = None
    notes: str | None = None
    derived_from: str | None = None  # source material id + version


@dataclass(frozen=True)
class MaterialDefinition:
    """A reusable material definition.

    Identity is stable and independent of the display name. Renaming a
    material must not invalidate existing assignments.
    """

    id: str
    name: str
    description: str
    classification: MaterialClassification
    visual_properties: VisualProperties
    mechanical_properties: MechanicalProperties | None = None
    provenance: MaterialProvenance | None = None
    version: int = 1
    revision: int = 0

    def __post_init__(self) -> None:
        if not isinstance(self.id, str) or not self.id.strip():
            raise ValueError("id must not be empty")
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("name must not be empty")
        if self.version < 1:
            raise ValueError("version must be >= 1")
        if self.revision < 0:
            raise ValueError("revision must be >= 0")

    @property
    def is_builtin(self) -> bool:
        """Return whether this definition belongs to the built-in catalog."""
        provenance = self.provenance
        return provenance is not None and provenance.origin is MaterialOrigin.BUILT_IN

    def with_revision(self, revision: int) -> MaterialDefinition:
        """Return a copy with a non-decreasing revision."""
        if revision < self.revision:
            raise ValueError("revision must not decrease")
        return MaterialDefinition(
            id=self.id,
            name=self.name,
            description=self.description,
            classification=self.classification,
            visual_properties=self.visual_properties,
            mechanical_properties=self.mechanical_properties,
            provenance=self.provenance,
            version=self.version,
            revision=revision,
        )
