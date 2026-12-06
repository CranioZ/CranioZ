"""ObjectClassification — canonical classification of a stored object.

The classification is a value object derived exclusively from the
selected import category and subcategory. It is never inferred from
file extensions, payload classes, or ad-hoc attributes.

See import_objects.md §11, §12; objects.md.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, kw_only=True)
class ObjectClassification:
    """Classification of a stored object by category and subcategory.

    Both fields are stable identifiers, not user-facing labels. The
    labels are resolved by the presentation layer from the import
    definitions registry.
    """

    category: str
    subcategory: str

    def __post_init__(self) -> None:
        if not self.category:
            raise ValueError("ObjectClassification.category must not be empty")
        if not self.subcategory:
            raise ValueError("ObjectClassification.subcategory must not be empty")
