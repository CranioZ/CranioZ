"""Material Classification.

Organizes material definitions according to their physical or engineering
nature. Classification is independent of Object Type, Clinical Classification,
and Tags.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class MaterialClassification:
    """A hierarchical material classification.

    The classification is a logical path such as
    ``Metallic > Titanium > Grade 5`` or ``Biological > Bone``.
    """

    path: tuple[str, ...]

    def __post_init__(self) -> None:
        if not self.path:
            raise ValueError("material classification path must not be empty")
        if any(not isinstance(part, str) or not part.strip() for part in self.path):
            raise ValueError("material classification path entries must be non-empty strings")

    @classmethod
    def biological_bone(cls) -> MaterialClassification:
        return cls(("Biological", "Bone"))

    @classmethod
    def metallic_titanium_grade_4(cls) -> MaterialClassification:
        return cls(("Metallic", "Titanium", "Grade 4"))

    @classmethod
    def metallic_titanium_grade_5(cls) -> MaterialClassification:
        return cls(("Metallic", "Titanium", "Grade 5"))

    @classmethod
    def metallic_stainless_steel_316l(cls) -> MaterialClassification:
        return cls(("Metallic", "Stainless Steel", "316L"))

    @classmethod
    def polymer_peek(cls) -> MaterialClassification:
        return cls(("Polymer", "PEEK"))

    @classmethod
    def polymer_cfr_peek(cls) -> MaterialClassification:
        return cls(("Polymer", "CFR-PEEK"))

    @classmethod
    def ceramic_zirconia(cls) -> MaterialClassification:
        return cls(("Ceramic", "Zirconia"))

    @classmethod
    def biological_tooth_enamel(cls) -> MaterialClassification:
        return cls(("Biological", "Tooth", "Enamel"))

    @classmethod
    def biological_tooth_dentin(cls) -> MaterialClassification:
        return cls(("Biological", "Tooth", "Dentin"))

    @classmethod
    def biological_nerve(cls) -> MaterialClassification:
        return cls(("Biological", "Nerve"))

    @classmethod
    def biological_blood_vessel(cls) -> MaterialClassification:
        return cls(("Biological", "Blood Vessel"))

    @classmethod
    def biological_muscle(cls) -> MaterialClassification:
        return cls(("Biological", "Muscle"))

    @classmethod
    def biological_marrow_bone(cls) -> MaterialClassification:
        return cls(("Biological", "Bone", "Marrow"))

    @classmethod
    def biological_cortical_bone(cls) -> MaterialClassification:
        return cls(("Biological", "Bone", "Cortical"))

    @classmethod
    def biological_skin(cls) -> MaterialClassification:
        return cls(("Biological", "Skin"))

    @classmethod
    def biological_cartilage(cls) -> MaterialClassification:
        return cls(("Biological", "Cartilage"))

    @classmethod
    def biological_adipose_tissue(cls) -> MaterialClassification:
        return cls(("Biological", "Adipose Tissue"))

    @classmethod
    def gaseous_air(cls) -> MaterialClassification:
        return cls(("Gaseous", "Air"))

    @classmethod
    def pathological_tumor(cls) -> MaterialClassification:
        return cls(("Pathological", "Tumor"))

    def __str__(self) -> str:
        return " > ".join(self.path)
