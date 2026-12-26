"""Pure JSON-compatible serialization for Project material state."""

from __future__ import annotations

from typing import Any

from cranioz.domain.material.assignment import MaterialAssignment
from cranioz.domain.material.classification import MaterialClassification
from cranioz.domain.material.definition import (
    MaterialDefinition,
    MaterialOrigin,
    MaterialProvenance,
    MechanicalProperties,
    VisualProperties,
)

CURRENT_SCHEMA_VERSION = 1


class MaterialSerializationError(ValueError):
    """Raised when persisted material data is structurally invalid."""


def material_library_to_dict(
    definitions: tuple[MaterialDefinition, ...],
) -> dict[str, Any]:
    """Encode the Project Material Library."""
    return {
        "schema_version": CURRENT_SCHEMA_VERSION,
        "definitions": [_definition_to_dict(definition) for definition in definitions],
    }


def material_library_from_dict(
    data: dict[str, Any],
) -> tuple[MaterialDefinition, ...]:
    """Decode and validate the Project Material Library."""
    root = _require_mapping(data, "material library")
    _require_schema_version(root)
    raw_definitions = _require_list(root, "definitions", "material library")
    definitions = tuple(
        _definition_from_dict(_require_mapping(item, f"definitions[{index}]"))
        for index, item in enumerate(raw_definitions)
    )
    identifiers = [definition.id for definition in definitions]
    if len(set(identifiers)) != len(identifiers):
        raise MaterialSerializationError("material definitions contain duplicate identifiers")
    return definitions


def material_assignments_to_dict(
    assignments: tuple[MaterialAssignment, ...],
    recovery_snapshots: tuple[MaterialDefinition, ...] = (),
) -> dict[str, Any]:
    """Encode Domain Object material references."""
    if any(
        assignment.material_id is not None and assignment.material_version is None
        for assignment in assignments
    ):
        raise MaterialSerializationError(
            "persisted material assignments require an exact material version"
        )
    return {
        "schema_version": CURRENT_SCHEMA_VERSION,
        "assignments": [
            {
                "object_id": assignment.object_id,
                "material_id": assignment.material_id,
                "material_version": assignment.material_version,
            }
            for assignment in assignments
            if assignment.material_id is not None
        ],
        "recovery_snapshots": [
            _definition_to_dict(definition) for definition in recovery_snapshots
        ],
    }


def material_assignments_from_dict(
    data: dict[str, Any],
) -> tuple[
    tuple[MaterialAssignment, ...],
    tuple[MaterialDefinition, ...],
]:
    """Decode and validate Domain Object material references."""
    root = _require_mapping(data, "material assignments")
    _require_schema_version(root)
    raw_assignments = _require_list(root, "assignments", "material assignments")
    assignments: list[MaterialAssignment] = []
    object_ids: set[str] = set()
    for index, item in enumerate(raw_assignments):
        entry = _require_mapping(item, f"assignments[{index}]")
        object_id = _require_str(entry, "object_id", f"assignments[{index}]")
        material_id = _require_str(entry, "material_id", f"assignments[{index}]")
        material_version = _require_int(
            entry,
            "material_version",
            f"assignments[{index}]",
        )
        if object_id in object_ids:
            raise MaterialSerializationError(
                f"duplicate material assignment for object {object_id!r}"
            )
        object_ids.add(object_id)
        try:
            assignments.append(
                MaterialAssignment(
                    object_id=object_id,
                    material_id=material_id,
                    material_version=material_version,
                )
            )
        except ValueError as exc:
            raise MaterialSerializationError(str(exc)) from exc
    raw_snapshots = data.get("recovery_snapshots", [])
    if not isinstance(raw_snapshots, list):
        raise MaterialSerializationError("material assignments.recovery_snapshots must be a list")
    snapshots = tuple(
        _definition_from_dict(_require_mapping(item, f"recovery_snapshots[{index}]"))
        for index, item in enumerate(raw_snapshots)
    )
    snapshot_keys = [(definition.id, definition.version) for definition in snapshots]
    if len(set(snapshot_keys)) != len(snapshot_keys):
        raise MaterialSerializationError(
            "material recovery snapshots contain duplicate identifiers and versions"
        )
    if any(not definition.is_builtin for definition in snapshots):
        raise MaterialSerializationError(
            "material recovery snapshots must contain built-in definitions"
        )
    return tuple(assignments), snapshots


def _definition_to_dict(definition: MaterialDefinition) -> dict[str, Any]:
    return {
        "id": definition.id,
        "name": definition.name,
        "description": definition.description,
        "classification": {"path": list(definition.classification.path)},
        "visual_properties": {
            "base_color": list(definition.visual_properties.base_color),
            "opacity": definition.visual_properties.opacity,
            "roughness": definition.visual_properties.roughness,
            "metallic": definition.visual_properties.metallic,
            "reflectivity": definition.visual_properties.reflectivity,
        },
        "mechanical_properties": (
            _mechanical_to_dict(definition.mechanical_properties)
            if definition.mechanical_properties is not None
            else None
        ),
        "provenance": (
            _provenance_to_dict(definition.provenance)
            if definition.provenance is not None
            else None
        ),
        "version": definition.version,
        "revision": definition.revision,
    }


def _definition_from_dict(data: dict[str, Any]) -> MaterialDefinition:
    classification_data = _require_mapping(
        _require_key(data, "classification", "material definition"),
        "classification",
    )
    raw_path = _require_list(classification_data, "path", "classification")
    path = tuple(
        _require_string_value(item, f"classification.path[{index}]")
        for index, item in enumerate(raw_path)
    )
    visual_data = _require_mapping(
        _require_key(data, "visual_properties", "material definition"),
        "visual_properties",
    )
    raw_color = _require_list(visual_data, "base_color", "visual_properties")
    color = tuple(
        _require_number_value(item, f"visual_properties.base_color[{index}]")
        for index, item in enumerate(raw_color)
    )
    if len(color) != 3:
        raise MaterialSerializationError(
            "visual_properties.base_color must contain three RGB components"
        )
    try:
        raw_mechanical = _require_key(
            data,
            "mechanical_properties",
            "material definition",
        )
        mechanical = (
            None
            if raw_mechanical is None
            else _mechanical_from_dict(_require_mapping(raw_mechanical, "mechanical_properties"))
        )
        raw_provenance = _require_key(data, "provenance", "material definition")
        provenance = (
            None
            if raw_provenance is None
            else _provenance_from_dict(_require_mapping(raw_provenance, "provenance"))
        )
        return MaterialDefinition(
            id=_require_str(data, "id", "material definition"),
            name=_require_str(data, "name", "material definition"),
            description=_require_str(data, "description", "material definition"),
            classification=MaterialClassification(path=path),
            visual_properties=VisualProperties(
                base_color=(color[0], color[1], color[2]),
                opacity=_require_number(visual_data, "opacity", "visual_properties"),
                roughness=_require_number(visual_data, "roughness", "visual_properties"),
                metallic=_require_number(visual_data, "metallic", "visual_properties"),
                reflectivity=_reflectivity_from_dict(visual_data),
            ),
            mechanical_properties=mechanical,
            provenance=provenance,
            version=_require_int(data, "version", "material definition"),
            revision=_require_int(data, "revision", "material definition"),
        )
    except ValueError as exc:
        raise MaterialSerializationError(str(exc)) from exc


def _mechanical_to_dict(properties: MechanicalProperties) -> dict[str, Any]:
    return {
        "young_modulus": properties.young_modulus,
        "poisson_ratio": properties.poisson_ratio,
        "density": properties.density,
        "constitutive_model": properties.constitutive_model,
        "anisotropy": properties.anisotropy,
    }


def _reflectivity_from_dict(visual_data: dict[str, Any]) -> float:
    """Return reflectivity, defaulting to the domain neutral value when absent.

    Kept separate so mypy can infer the non-optional float return type.
    """
    if "reflectivity" not in visual_data:
        return 0.5
    value = _require_number_value(
        visual_data["reflectivity"], "visual_properties.reflectivity"
    )
    return value


def _mechanical_from_dict(data: dict[str, Any]) -> MechanicalProperties:
    return MechanicalProperties(
        young_modulus=_optional_number(data, "young_modulus", "mechanical_properties"),
        poisson_ratio=_optional_number(data, "poisson_ratio", "mechanical_properties"),
        density=_optional_number(data, "density", "mechanical_properties"),
        constitutive_model=_optional_str(
            data,
            "constitutive_model",
            "mechanical_properties",
        ),
        anisotropy=_optional_str(data, "anisotropy", "mechanical_properties"),
    )


def _provenance_to_dict(provenance: MaterialProvenance) -> dict[str, Any]:
    return {
        "origin": provenance.origin.value,
        "manufacturer": provenance.manufacturer,
        "supplier": provenance.supplier,
        "material_standard": provenance.material_standard,
        "commercial_designation": provenance.commercial_designation,
        "source_reference": provenance.source_reference,
        "author": provenance.author,
        "notes": provenance.notes,
        "derived_from": provenance.derived_from,
    }


def _provenance_from_dict(data: dict[str, Any]) -> MaterialProvenance:
    try:
        origin = MaterialOrigin(_require_str(data, "origin", "provenance"))
    except ValueError as exc:
        raise MaterialSerializationError(f"invalid material origin in provenance: {exc}") from exc
    return MaterialProvenance(
        origin=origin,
        manufacturer=_optional_str(data, "manufacturer", "provenance"),
        supplier=_optional_str(data, "supplier", "provenance"),
        material_standard=_optional_str(data, "material_standard", "provenance"),
        commercial_designation=_optional_str(
            data,
            "commercial_designation",
            "provenance",
        ),
        source_reference=_optional_str(data, "source_reference", "provenance"),
        author=_optional_str(data, "author", "provenance"),
        notes=_optional_str(data, "notes", "provenance"),
        derived_from=_optional_str(data, "derived_from", "provenance"),
    )


def _require_schema_version(data: dict[str, Any]) -> None:
    version = _require_int(data, "schema_version", "material root")
    if version != CURRENT_SCHEMA_VERSION:
        raise MaterialSerializationError(
            f"unsupported schema_version: {version} (expected {CURRENT_SCHEMA_VERSION})"
        )


def _require_key(data: dict[str, Any], key: str, context: str) -> Any:
    if key not in data:
        raise MaterialSerializationError(f"missing required key {key!r} in {context}")
    return data[key]


def _require_mapping(value: Any, context: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise MaterialSerializationError(f"{context} must be an object, got {type(value).__name__}")
    return value


def _require_list(data: dict[str, Any], key: str, context: str) -> list[Any]:
    value = _require_key(data, key, context)
    if not isinstance(value, list):
        raise MaterialSerializationError(f"{context}.{key} must be a list")
    return value


def _require_str(data: dict[str, Any], key: str, context: str) -> str:
    return _require_string_value(_require_key(data, key, context), f"{context}.{key}")


def _require_string_value(value: Any, context: str) -> str:
    if not isinstance(value, str):
        raise MaterialSerializationError(f"{context} must be a string, got {type(value).__name__}")
    return value


def _optional_str(data: dict[str, Any], key: str, context: str) -> str | None:
    value = data.get(key)
    if value is None:
        return None
    return _require_string_value(value, f"{context}.{key}")


def _require_int(data: dict[str, Any], key: str, context: str) -> int:
    value = _require_key(data, key, context)
    if not isinstance(value, int) or isinstance(value, bool):
        raise MaterialSerializationError(f"{context}.{key} must be an integer")
    return value


def _require_number(data: dict[str, Any], key: str, context: str) -> float:
    return _require_number_value(_require_key(data, key, context), f"{context}.{key}")


def _require_number_value(value: Any, context: str) -> float:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise MaterialSerializationError(f"{context} must be a number")
    return float(value)


def _optional_number(data: dict[str, Any], key: str, context: str) -> float | None:
    value = data.get(key)
    if value is None:
        return None
    return _require_number_value(value, f"{context}.{key}")
