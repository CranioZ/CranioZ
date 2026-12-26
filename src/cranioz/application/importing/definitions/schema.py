"""Validation rules for import definitions loaded from TOML.

The schema rejects invalid identifiers, unknown geometric types,
unknown source structures, and unknown enum values. It is invoked by
the loader after TOML parsing and before the registry is built.
"""

from __future__ import annotations

import re

from cranioz.application.importing.contracts import (
    GeometricType,
    ImportOrigin,
    SourceStructure,
)
from cranioz.application.importing.definitions.model import (
    ImportCategoryDefinition,
    ImportSubcategoryDefinition,
)
from cranioz.application.importing.errors import ImportDefinitionError

_ID_PATTERN = re.compile(r"^[a-z][a-z0-9_]*$")
_VALID_GEOMETRIC_TYPES = {member.value for member in GeometricType}
_VALID_SOURCE_STRUCTURES = {member.value for member in SourceStructure}
_VALID_SOURCE_TYPES = {"file", "files", "file_collection", "directory", "compound"}
_VALID_ORIGINS = {member.value for member in ImportOrigin}


def validate_category_definition(
    category: ImportCategoryDefinition,
) -> None:
    """Validate one category and all its subcategories."""
    _validate_id(category.id, "category")
    seen_subcategory_ids: set[str] = set()
    for sub in category.subcategories:
        _validate_subcategory(sub)
        if sub.id in seen_subcategory_ids:
            raise ImportDefinitionError(
                f"duplicate subcategory id {sub.id!r} in category {category.id!r}"
            )
        seen_subcategory_ids.add(sub.id)


def _validate_subcategory(sub: ImportSubcategoryDefinition) -> None:
    _validate_id(sub.id, "subcategory")
    if sub.geometric_type not in _VALID_GEOMETRIC_TYPES:
        raise ImportDefinitionError(
            f"unknown geometric_type {sub.geometric_type!r} in subcategory {sub.id!r}"
        )
    if sub.source_structure.value not in _VALID_SOURCE_STRUCTURES:
        raise ImportDefinitionError(
            f"unknown source_structure {sub.source_structure.value!r} in subcategory {sub.id!r}"
        )
    for source_type in sub.source_types:
        if source_type not in _VALID_SOURCE_TYPES:
            raise ImportDefinitionError(
                f"unknown source_type {source_type!r} in subcategory {sub.id!r}"
            )
    if sub.origins is not None:
        for origin in sub.origins:
            if origin.value not in _VALID_ORIGINS:
                raise ImportDefinitionError(
                    f"unknown origin {origin.value!r} in subcategory {sub.id!r}"
                )
    _validate_default_tags(sub)


def _validate_default_tags(sub: ImportSubcategoryDefinition) -> None:
    """Validate ``default_tags`` per the import tag validation policy (§3.2).

    Rejects non-list values and non-string items (handled by the model
    and loader), rejects empty/whitespace-only items, and confirms
    deduplication preserved order. Absence of ``default_tags`` yields ``()``.
    """
    for tag in sub.default_tags:
        if not isinstance(tag, str):
            raise ImportDefinitionError(
                f"default_tags items must be strings in subcategory {sub.id!r}"
            )
        if not tag.strip():
            raise ImportDefinitionError(
                f"default_tags must not contain empty or whitespace-only items "
                f"in subcategory {sub.id!r}"
            )
    deduplicated = tuple(dict.fromkeys(sub.default_tags))
    if deduplicated != sub.default_tags:
        raise ImportDefinitionError(
            f"default_tags must be deduplicated preserving order in subcategory {sub.id!r}"
        )


def _validate_id(value: str, kind: str) -> None:
    if not value:
        raise ImportDefinitionError(f"{kind} id must not be empty")
    if not _ID_PATTERN.match(value):
        raise ImportDefinitionError(
            f"invalid {kind} id {value!r}: must match {_ID_PATTERN.pattern}"
        )
