"""Tests for import definition models."""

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


def test_valid_subcategory() -> None:
    s = _sub()
    assert s.id == "arches"


def test_empty_subcategory_id_raises() -> None:
    with pytest.raises(ValueError):
        _sub(id=SubcategoryId(""))


def test_empty_accepted_formats_raises() -> None:
    with pytest.raises(ValueError):
        _sub(accepted_formats=())


def test_category_lookup() -> None:
    cat = ImportCategoryDefinition(
        id=CategoryId("scans"),
        label="Scans",
        subcategories=(_sub(),),
    )
    assert cat.subcategory("arches").id == "arches"


def test_category_lookup_unknown_raises() -> None:
    cat = ImportCategoryDefinition(id=CategoryId("scans"), label="Scans", subcategories=(_sub(),))
    with pytest.raises(KeyError):
        cat.subcategory("unknown")
