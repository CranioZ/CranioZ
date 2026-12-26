"""Tests for material domain invariants."""

from dataclasses import replace

import pytest

from cranioz.domain.material.classification import MaterialClassification
from cranioz.domain.material.definition import (
    MaterialDefinition,
    MaterialOrigin,
    MaterialProvenance,
    MechanicalProperties,
    VisualProperties,
)
from cranioz.domain.material.errors import (
    MaterialDefinitionAlreadyExists,
    MaterialRevisionConflict,
)
from cranioz.domain.material.library import ProjectMaterialLibrary


def _definition(material_id: str = "material.custom") -> MaterialDefinition:
    return MaterialDefinition(
        id=material_id,
        name="Custom Material",
        description="Project-defined test material.",
        classification=MaterialClassification(("Polymer", "Custom")),
        visual_properties=VisualProperties(),
        provenance=MaterialProvenance(origin=MaterialOrigin.PROJECT),
    )


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"base_color": (1.1, 0.0, 0.0)}, "base_color"),
        ({"opacity": float("nan")}, "opacity"),
        ({"roughness": -0.1}, "roughness"),
        ({"metallic": 1.1}, "metallic"),
        ({"reflectivity": -0.1}, "reflectivity"),
        ({"reflectivity": float("inf")}, "reflectivity"),
    ],
)
def test_visual_properties_validate_ranges(
    kwargs: dict[str, object],
    message: str,
) -> None:
    with pytest.raises(ValueError, match=message):
        VisualProperties(**kwargs)


def test_mechanical_properties_reject_non_positive_engineering_values() -> None:
    with pytest.raises(ValueError, match="young_modulus"):
        MechanicalProperties(young_modulus=0.0)
    with pytest.raises(ValueError, match="density"):
        MechanicalProperties(density=-1.0)
    with pytest.raises(ValueError, match="poisson_ratio"):
        MechanicalProperties(poisson_ratio=0.6)


def test_classification_rejects_empty_or_blank_path() -> None:
    with pytest.raises(ValueError, match="must not be empty"):
        MaterialClassification(())
    with pytest.raises(ValueError, match="non-empty"):
        MaterialClassification(("Metallic", " "))


def test_library_tracks_mutations_and_rejects_duplicates() -> None:
    definition = _definition()
    library = ProjectMaterialLibrary()

    library.add(definition)

    assert library.revision == 1
    assert library.get(definition.id) == definition
    with pytest.raises(MaterialDefinitionAlreadyExists):
        library.add(definition)


def test_library_update_requires_next_revision() -> None:
    definition = _definition()
    library = ProjectMaterialLibrary((definition,))
    updated = replace(definition, name="Updated", revision=1)

    assert library.update(updated, expected_revision=0) == updated
    assert library.revision == 1
    with pytest.raises(MaterialRevisionConflict):
        library.update(replace(updated, revision=2), expected_revision=0)
