"""Tests for ObjectClassification."""

import pytest

from cranioz.domain.scene.object_classification import ObjectClassification


def test_valid_classification() -> None:
    c = ObjectClassification(category="scans", subcategory="arches")
    assert c.category == "scans"
    assert c.subcategory == "arches"


def test_empty_category_raises() -> None:
    with pytest.raises(ValueError, match="category"):
        ObjectClassification(category="", subcategory="arches")


def test_empty_subcategory_raises() -> None:
    with pytest.raises(ValueError, match="subcategory"):
        ObjectClassification(category="scans", subcategory="")


def test_classification_is_hashable() -> None:
    c = ObjectClassification(category="scans", subcategory="arches")
    assert {c: 1}[ObjectClassification(category="scans", subcategory="arches")] == 1
