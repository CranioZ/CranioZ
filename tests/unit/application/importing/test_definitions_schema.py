"""Tests for import definition schema validation."""

import pytest

from cranioz.application.importing.contracts import (
    CategoryId,
    GeometricType,
    HandlerId,
    SourceStructure,
    SubcategoryId,
)
from cranioz.application.importing.definitions.model import (
    ImportCategoryDefinition,
    ImportSubcategoryDefinition,
)
from cranioz.application.importing.definitions.schema import (
    validate_category_definition,
)
from cranioz.application.importing.errors import ImportDefinitionError


def _sub(**overrides: object) -> ImportSubcategoryDefinition:
    base: dict[str, object] = {
        "id": SubcategoryId("arches"),
        "label": "Arches",
        "enabled": False,
        "handler": HandlerId("stl_mesh"),
        "geometric_type": GeometricType.MESH,
        "accepted_formats": ("stl",),
        "source_structure": SourceStructure.FILE,
    }
    base.update(overrides)
    return ImportSubcategoryDefinition(**base)  # type: ignore[arg-type]


def _cat(sub: ImportSubcategoryDefinition, category_id: str = "scans") -> ImportCategoryDefinition:
    return ImportCategoryDefinition(id=CategoryId(category_id), label="L", subcategories=(sub,))


def test_valid_category_passes() -> None:
    validate_category_definition(_cat(_sub()))


def test_uppercase_category_id_rejected() -> None:
    with pytest.raises(ImportDefinitionError):
        validate_category_definition(_cat(_sub(), category_id="Scans"))


def test_uppercase_subcategory_id_rejected() -> None:
    with pytest.raises(ImportDefinitionError):
        validate_category_definition(_cat(_sub(id=SubcategoryId("Arches"))))


def test_unknown_source_type_rejected() -> None:
    with pytest.raises(ImportDefinitionError):
        validate_category_definition(_cat(_sub(source_types=("nonsense",))))


def test_duplicate_subcategory_ids_rejected() -> None:
    cat = ImportCategoryDefinition(
        id=CategoryId("scans"),
        label="L",
        subcategories=(_sub(), _sub()),
    )
    with pytest.raises(ImportDefinitionError):
        validate_category_definition(cat)


def test_invalid_category_id_with_dash_rejected() -> None:
    with pytest.raises(ImportDefinitionError):
        validate_category_definition(_cat(_sub(), category_id="scan-s"))


def test_empty_id_rejected() -> None:
    with pytest.raises(ValueError):
        validate_category_definition(_cat(_sub(id=SubcategoryId(""))))


def test_unknown_source_structure_value_rejected() -> None:
    with pytest.raises(ValueError):
        # SourceStructure is a StrEnum, so an unknown value fails at construction.
        SourceStructure("nonsense")


def test_default_tags_empty_rejected() -> None:
    with pytest.raises(ValueError):
        validate_category_definition(_cat(_sub(default_tags=("a", "", "b"))))


def test_default_tags_whitespace_rejected() -> None:
    with pytest.raises(ValueError):
        validate_category_definition(_cat(_sub(default_tags=("a", "   ", "b"))))


def test_default_tags_not_deduplicated_rejected() -> None:
    with pytest.raises(ImportDefinitionError):
        validate_category_definition(_cat(_sub(default_tags=("a", "a", "b"))))


def test_default_tags_valid_passes() -> None:
    validate_category_definition(_cat(_sub(default_tags=("scan", "arch"))))
