"""Immutable application-owned catalog of built-in material definitions."""

from __future__ import annotations

from cranioz.domain.material.classification import MaterialClassification
from cranioz.domain.material.definition import (
    MaterialDefinition,
    MaterialOrigin,
    MaterialProvenance,
    MechanicalProperties,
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
    *,
    visual_properties: VisualProperties | None = None,
    mechanical_properties: MechanicalProperties | None = None,
) -> MaterialDefinition:
    return MaterialDefinition(
        id=material_id,
        name=name,
        description=description,
        classification=classification,
        visual_properties=visual_properties or VisualProperties(),
        provenance=MaterialProvenance(origin=MaterialOrigin.BUILT_IN),
        mechanical_properties=mechanical_properties,
    )


def builtin_material_catalog() -> BuiltinMaterialCatalog:
    """Build the initial immutable built-in catalog."""
    return BuiltinMaterialCatalog(
        (
            # ----- Biological materials -----
            _built_in(
                "builtin.material.bone",
                "Bone",
                MaterialClassification.biological_bone(),
                "Generic biological bone material.",
                visual_properties=VisualProperties(
                    base_color=(0.92, 0.86, 0.78),
                    opacity=1.0,
                    roughness=0.85,
                    metallic=0.05,
                ),
                mechanical_properties=MechanicalProperties(
                    young_modulus=17_000_000_000.0,
                    poisson_ratio=0.30,
                    density=1850.0,
                    constitutive_model="linear_elastic_isotropic",
                ),
            ),
            _built_in(
                "builtin.material.titanium_grade_4",
                "Titanium Grade 4",
                MaterialClassification.metallic_titanium_grade_4(),
                "Generic commercially pure titanium grade 4.",
                visual_properties=VisualProperties(
                    base_color=(0.78, 0.82, 0.85),
                    opacity=1.0,
                    roughness=0.30,
                    metallic=0.85,
                ),
                mechanical_properties=MechanicalProperties(
                    young_modulus=105_000_000_000.0,
                    poisson_ratio=0.34,
                    density=4510.0,
                    constitutive_model="linear_elastic_isotropic",
                ),
            ),
            _built_in(
                "builtin.material.titanium_grade_5",
                "Titanium Grade 5",
                MaterialClassification.metallic_titanium_grade_5(),
                "Generic titanium alloy grade 5.",
                visual_properties=VisualProperties(
                    base_color=(0.76, 0.80, 0.83),
                    opacity=1.0,
                    roughness=0.28,
                    metallic=0.88,
                ),
                mechanical_properties=MechanicalProperties(
                    young_modulus=113_000_000_000.0,
                    poisson_ratio=0.34,
                    density=4430.0,
                    constitutive_model="linear_elastic_isotropic",
                ),
            ),
            _built_in(
                "builtin.material.stainless_steel_316l",
                "Stainless Steel 316L",
                MaterialClassification.metallic_stainless_steel_316l(),
                "Generic surgical stainless steel 316L.",
                visual_properties=VisualProperties(
                    base_color=(0.82, 0.84, 0.86),
                    opacity=1.0,
                    roughness=0.25,
                    metallic=0.90,
                ),
                mechanical_properties=MechanicalProperties(
                    young_modulus=193_000_000_000.0,
                    poisson_ratio=0.30,
                    density=7990.0,
                    constitutive_model="linear_elastic_isotropic",
                ),
            ),
            _built_in(
                "builtin.material.peek",
                "PEEK",
                MaterialClassification.polymer_peek(),
                "Generic polyetheretherketone material.",
                visual_properties=VisualProperties(
                    base_color=(0.88, 0.88, 0.88),
                    opacity=1.0,
                    roughness=0.60,
                    metallic=0.0,
                ),
                mechanical_properties=MechanicalProperties(
                    young_modulus=3_600_000_000.0,
                    poisson_ratio=0.40,
                    density=1320.0,
                    constitutive_model="linear_elastic_isotropic",
                ),
            ),
            _built_in(
                "builtin.material.cfr_peek",
                "CFR-PEEK",
                MaterialClassification.polymer_cfr_peek(),
                "Generic carbon-fiber-reinforced PEEK material.",
                visual_properties=VisualProperties(
                    base_color=(0.80, 0.80, 0.82),
                    opacity=1.0,
                    roughness=0.55,
                    metallic=0.05,
                ),
                mechanical_properties=MechanicalProperties(
                    young_modulus=13_000_000_000.0,
                    poisson_ratio=0.32,
                    density=1380.0,
                    constitutive_model="linear_elastic_orthotropic",
                    anisotropy="carbon_fiber_reinforced",
                ),
            ),
            _built_in(
                "builtin.material.zirconia",
                "Zirconia",
                MaterialClassification.ceramic_zirconia(),
                "Generic dental zirconia material.",
                visual_properties=VisualProperties(
                    base_color=(0.94, 0.94, 0.96),
                    opacity=1.0,
                    roughness=0.20,
                    metallic=0.0,
                ),
                mechanical_properties=MechanicalProperties(
                    young_modulus=210_000_000_000.0,
                    poisson_ratio=0.30,
                    density=6050.0,
                    constitutive_model="linear_elastic_isotropic",
                ),
            ),
            # ----- New biological / anatomical materials -----
            _built_in(
                "builtin.material.enamel",
                "Enamel",
                MaterialClassification.biological_tooth_enamel(),
                "Dental enamel, the highly mineralized outer layer of the tooth crown.",
                visual_properties=VisualProperties(
                    base_color=(0.96, 0.96, 0.94),
                    opacity=1.0,
                    roughness=0.15,
                    metallic=0.0,
                ),
                mechanical_properties=MechanicalProperties(
                    young_modulus=84_000_000_000.0,
                    poisson_ratio=0.30,
                    density=2900.0,
                    constitutive_model="linear_elastic_isotropic",
                ),
            ),
            _built_in(
                "builtin.material.dentin",
                "Dentin",
                MaterialClassification.biological_tooth_dentin(),
                "Dentin, the mineralized tissue beneath the enamel.",
                visual_properties=VisualProperties(
                    base_color=(0.88, 0.80, 0.72),
                    opacity=1.0,
                    roughness=0.55,
                    metallic=0.0,
                ),
                mechanical_properties=MechanicalProperties(
                    young_modulus=18_000_000_000.0,
                    poisson_ratio=0.31,
                    density=2100.0,
                    constitutive_model="linear_elastic_isotropic",
                ),
            ),
            _built_in(
                "builtin.material.nerve",
                "Nerve",
                MaterialClassification.biological_nerve(),
                "Peripheral nerve tissue.",
                visual_properties=VisualProperties(
                    base_color=(0.94, 0.90, 0.86),
                    opacity=0.92,
                    roughness=0.70,
                    metallic=0.0,
                ),
                mechanical_properties=MechanicalProperties(
                    young_modulus=1_000_000.0,
                    poisson_ratio=0.45,
                    density=1040.0,
                    constitutive_model="neo_hookean",
                ),
            ),
            _built_in(
                "builtin.material.blood_vessel",
                "Blood Vessel",
                MaterialClassification.biological_blood_vessel(),
                "Blood vessel wall tissue.",
                visual_properties=VisualProperties(
                    base_color=(0.78, 0.30, 0.30),
                    opacity=0.85,
                    roughness=0.65,
                    metallic=0.0,
                ),
                mechanical_properties=MechanicalProperties(
                    young_modulus=600_000.0,
                    poisson_ratio=0.48,
                    density=1060.0,
                    constitutive_model="neo_hookean",
                ),
            ),
            _built_in(
                "builtin.material.muscle",
                "Muscle",
                MaterialClassification.biological_muscle(),
                "Skeletal muscle tissue.",
                visual_properties=VisualProperties(
                    base_color=(0.90, 0.35, 0.35),
                    opacity=1.0,
                    roughness=0.60,
                    metallic=0.0,
                ),
                mechanical_properties=MechanicalProperties(
                    young_modulus=15_000.0,
                    poisson_ratio=0.45,
                    density=1060.0,
                    constitutive_model="neo_hookean",
                    anisotropy="muscle_fiber",
                ),
            ),
            _built_in(
                "builtin.material.marrow_bone",
                "Marrow Bone",
                MaterialClassification.biological_marrow_bone(),
                "Bone marrow tissue.",
                visual_properties=VisualProperties(
                    base_color=(0.90, 0.70, 0.55),
                    opacity=0.95,
                    roughness=0.75,
                    metallic=0.0,
                ),
                mechanical_properties=MechanicalProperties(
                    young_modulus=70_000.0,
                    poisson_ratio=0.45,
                    density=1050.0,
                    constitutive_model="neo_hookean",
                ),
            ),
            _built_in(
                "builtin.material.cortical_bone",
                "Cortical Bone",
                MaterialClassification.biological_cortical_bone(),
                "Cortical (compact) bone tissue.",
                visual_properties=VisualProperties(
                    base_color=(0.94, 0.88, 0.80),
                    opacity=1.0,
                    roughness=0.80,
                    metallic=0.05,
                ),
                mechanical_properties=MechanicalProperties(
                    young_modulus=17_000_000_000.0,
                    poisson_ratio=0.30,
                    density=1900.0,
                    constitutive_model="linear_elastic_isotropic",
                ),
            ),
            _built_in(
                "builtin.material.skin",
                "Skin",
                MaterialClassification.biological_skin(),
                "Human skin tissue.",
                visual_properties=VisualProperties(
                    base_color=(0.92, 0.72, 0.62),
                    opacity=0.95,
                    roughness=0.70,
                    metallic=0.0,
                ),
                mechanical_properties=MechanicalProperties(
                    young_modulus=500_000.0,
                    poisson_ratio=0.48,
                    density=1100.0,
                    constitutive_model="neo_hookean",
                ),
            ),
            _built_in(
                "builtin.material.cartilage",
                "Cartilage",
                MaterialClassification.biological_cartilage(),
                "Articular cartilage tissue.",
                visual_properties=VisualProperties(
                    base_color=(0.92, 0.96, 0.94),
                    opacity=0.90,
                    roughness=0.65,
                    metallic=0.0,
                ),
                mechanical_properties=MechanicalProperties(
                    young_modulus=10_000_000.0,
                    poisson_ratio=0.40,
                    density=1100.0,
                    constitutive_model="neo_hookean",
                ),
            ),
            # ----- Non-biological / pathological materials -----
            _built_in(
                "builtin.material.air",
                "Air",
                MaterialClassification.gaseous_air(),
                "Air at standard conditions.",
                visual_properties=VisualProperties(
                    base_color=(1.0, 1.0, 1.0),
                    opacity=0.05,
                    roughness=0.0,
                    metallic=0.0,
                ),
                mechanical_properties=MechanicalProperties(
                    young_modulus=101_325.0,
                    poisson_ratio=0.0,
                    density=1.225,
                    constitutive_model="ideal_gas",
                ),
            ),
            _built_in(
                "builtin.material.tumor",
                "Tumor",
                MaterialClassification.pathological_tumor(),
                "Pathological tumor tissue (generic reference).",
                visual_properties=VisualProperties(
                    base_color=(0.88, 0.40, 0.40),
                    opacity=0.90,
                    roughness=0.60,
                    metallic=0.0,
                ),
                mechanical_properties=MechanicalProperties(
                    young_modulus=2_000_000.0,
                    poisson_ratio=0.45,
                    density=1050.0,
                    constitutive_model="neo_hookean",
                ),
            ),
            _built_in(
                "builtin.material.adipose_tissue",
                "Adipose Tissue",
                MaterialClassification.biological_adipose_tissue(),
                "Body fat / adipose tissue.",
                visual_properties=VisualProperties(
                    base_color=(0.98, 0.94, 0.88),
                    opacity=0.95,
                    roughness=0.70,
                    metallic=0.0,
                ),
                mechanical_properties=MechanicalProperties(
                    young_modulus=80_000.0,
                    poisson_ratio=0.48,
                    density=910.0,
                    constitutive_model="neo_hookean",
                ),
            ),
        )
    )
