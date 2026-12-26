"""Immutable application-owned catalog of built-in material definitions."""

from __future__ import annotations

from cranioz.domain.material.classification import MaterialClassification
from cranioz.domain.material.definition import (
    MaterialDefinition,
    MaterialOrigin,
    MaterialProvenance,
    VisualProperties,
)


class BuiltinMaterialCatalog:
    """Read-only collection of material definitions distributed with CranioZ."""

    def __init__(self, definitions: tuple[MaterialDefinition, ...]) -> None:
        self._definitions = {definition.id: definition for definition in definitions}
        if len(self._definitions) != len(definitions):
            raise ValueError("built-in material identifiers must be unique")
        if any(not definition.is_builtin for definition in definitions):
            raise ValueError("built-in material definitions must declare built-in provenance")

    def get(self, material_id: str) -> MaterialDefinition | None:
        """Return a built-in definition, or None when it is unknown."""
        return self._definitions.get(material_id)

    def contains(self, material_id: str) -> bool:
        """Return whether an identifier belongs to the built-in catalog."""
        return material_id in self._definitions

    def list_definitions(self) -> tuple[MaterialDefinition, ...]:
        """Return built-in definitions in stable identifier order."""
        return tuple(self._definitions[key] for key in sorted(self._definitions))


def _built_in(
    material_id: str,
    name: str,
    classification: MaterialClassification,
    description: str,
) -> MaterialDefinition:
    return MaterialDefinition(
        id=material_id,
        name=name,
        description=description,
        classification=classification,
        visual_properties=VisualProperties(),
        provenance=MaterialProvenance(origin=MaterialOrigin.BUILT_IN),
    )


def builtin_material_catalog() -> BuiltinMaterialCatalog:
    """Build the initial immutable built-in catalog.

    Mechanical properties are deliberately omitted: the catalog must not
    invent grade-specific engineering values without an authoritative source.
    """
    return BuiltinMaterialCatalog(
        (
            _built_in(
                "builtin.material.bone",
                "Bone",
                MaterialClassification.biological_bone(),
                "Generic biological bone material.",
            ),
            _built_in(
                "builtin.material.titanium_grade_4",
                "Titanium Grade 4",
                MaterialClassification.metallic_titanium_grade_4(),
                "Generic commercially pure titanium grade 4.",
            ),
            _built_in(
                "builtin.material.titanium_grade_5",
                "Titanium Grade 5",
                MaterialClassification.metallic_titanium_grade_5(),
                "Generic titanium alloy grade 5.",
            ),
            _built_in(
                "builtin.material.stainless_steel_316l",
                "Stainless Steel 316L",
                MaterialClassification.metallic_stainless_steel_316l(),
                "Generic surgical stainless steel 316L.",
            ),
            _built_in(
                "builtin.material.peek",
                "PEEK",
                MaterialClassification.polymer_peek(),
                "Generic polyetheretherketone material.",
            ),
            _built_in(
                "builtin.material.cfr_peek",
                "CFR-PEEK",
                MaterialClassification.polymer_cfr_peek(),
                "Generic carbon-fiber-reinforced PEEK material.",
            ),
            _built_in(
                "builtin.material.zirconia",
                "Zirconia",
                MaterialClassification.ceramic_zirconia(),
                "Generic dental zirconia material.",
            ),
        )
    )
