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

    def __str__(self) -> str:
        return " > ".join(self.path)
