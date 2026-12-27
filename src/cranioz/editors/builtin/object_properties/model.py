"""Declarative property model for the Object Properties Editor."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

from cranioz.domain.scene.object_classification import ObjectClassification

PropertyScope = Literal["object", "scene_instance", "viewport", "session"]
PropertyAvailability = Literal[
    "editable",
    "read_only",
    "restricted",
    "unavailable",
    "not_applicable",
]


class _MixedValue:
    """Sentinel representing divergent values across multi-selected objects."""

    def __repr__(self) -> str:
        return "<MIXED>"

    def __str__(self) -> str:
        return "Mixed"


MIXED_VALUE = _MixedValue()


def format_classification(classification: ObjectClassification | None) -> str:
    """Format an ObjectClassification as a human-readable identifier string."""
    if classification is None:
        return ""
    return f"{classification.category} / {classification.subcategory}"


@dataclass(frozen=True)
class PropertyDefinition:
    """Describes a property independently of its visual control."""

    id: str
    label: str
    description: str = ""
    data_type: str = "String"
    default: Any = None
    minimum: Any | None = None
    maximum: Any | None = None
    step: Any | None = None
    precision: int | None = None
    unit: str | None = None
    display_format: str | None = None
    dependencies: tuple[str, ...] = ()
    visibility_conditions: tuple[str, ...] = ()
    validation_rules: tuple[str, ...] = ()
    object_types: tuple[str, ...] = ()
    required_capabilities: tuple[str, ...] = ()
    restrictions: tuple[str, ...] = ()
    persistence_scope: PropertyScope = "object"
    editable: bool = True
    editor_hint: str | None = None


@dataclass(frozen=True)
class PropertyValue:
    """Actual value associated with a specific target or multi-selection."""

    definition_id: str
    value: Any
    scope: PropertyScope = "object"
    availability: PropertyAvailability = "editable"
    reason: str = ""
    options: tuple[str, ...] = ()
    """Optional enumeration of selectable values (e.g. available material ids)."""
    option_labels: tuple[str, ...] = ()
    """Optional display labels parallel to ``options``."""


@dataclass(frozen=True)
class PropertyGroup:
    """A contextual group of property definitions and resolved values."""

    id: str
    label: str
    definitions: tuple[PropertyDefinition, ...] = ()
    values: tuple[PropertyValue, ...] = ()
    available: bool = True
    reason: str = ""

    @property
    def editable_definitions(self) -> tuple[PropertyDefinition, ...]:
        """Return definitions marked editable in this group."""
        return tuple(d for d in self.definitions if d.editable)

    def value_for(self, definition_id: str) -> PropertyValue | None:
        """Return the resolved PropertyValue for ``definition_id``, if present."""
        for prop_value in self.values:
            if prop_value.definition_id == definition_id:
                return prop_value
        return None
