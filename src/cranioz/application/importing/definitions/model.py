"""Immutable models for import definitions.

A category groups subcategories. A subcategory declares the handler,
geometric type, accepted formats, source structure, and source types
required to enable an import option.

Identifiers are stable, lowercase, and independent of labels.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from cranioz.application.importing.contracts import (
    CategoryId,
    GeometricType,
    HandlerId,
    ImportOrigin,
    SourceStructure,
    SubcategoryId,
)


@dataclass(frozen=True, kw_only=True)
class ImportSubcategoryDefinition:
    """One selectable import option within a category."""

    id: SubcategoryId
    label: str
    enabled: bool
    handler: HandlerId
    geometric_type: GeometricType
    accepted_formats: tuple[str, ...]
    source_structure: SourceStructure
    source_types: tuple[str, ...] = field(default_factory=tuple)
    origins: tuple[ImportOrigin, ...] | None = None
    default_tags: tuple[str, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        if not self.id:
            raise ValueError("ImportSubcategoryDefinition.id must not be empty")
        if not self.label:
            raise ValueError("ImportSubcategoryDefinition.label must not be empty")
        if not self.handler:
            raise ValueError("ImportSubcategoryDefinition.handler must not be empty")
        if not self.accepted_formats:
            raise ValueError("ImportSubcategoryDefinition.accepted_formats must not be empty")
        if self.origins is not None:
            for origin in self.origins:
                if not isinstance(origin, ImportOrigin):
                    raise TypeError(
                        f"origins must contain ImportOrigin values, got {type(origin).__name__}"
                    )
        for tag in self.default_tags:
            if not isinstance(tag, str):
                raise TypeError(f"default_tags must contain strings, got {type(tag).__name__}")
            if not tag.strip():
                raise ValueError("default_tags must not contain empty or whitespace-only items")


@dataclass(frozen=True, kw_only=True)
class ImportCategoryDefinition:
    """A top-level import category."""

    id: CategoryId
    label: str
    subcategories: tuple[ImportSubcategoryDefinition, ...]

    def __post_init__(self) -> None:
        if not self.id:
            raise ValueError("ImportCategoryDefinition.id must not be empty")
        if not self.label:
            raise ValueError("ImportCategoryDefinition.label must not be empty")

    def subcategory(self, subcategory_id: str) -> ImportSubcategoryDefinition:
        for sub in self.subcategories:
            if sub.id == subcategory_id:
                return sub
        raise KeyError(f"subcategory not found: {subcategory_id!r}")
