"""Tests for StoredObject."""

from dataclasses import FrozenInstanceError

import pytest

from cranioz.domain.scene.domain_object_store import StoredObject
from cranioz.domain.scene.object_classification import ObjectClassification


def test_stored_object_carries_display_name_and_payload() -> None:
    r = StoredObject(display_name="Arch 1", payload=object())
    assert r.display_name == "Arch 1"
    assert r.classification is None


def test_stored_object_carries_classification() -> None:
    c = ObjectClassification(category="scans", subcategory="arches")
    r = StoredObject(display_name="Arch 1", payload=object(), classification=c)
    assert r.classification == c


def test_stored_object_is_immutable() -> None:
    r = StoredObject(display_name="A", payload=1)
    with pytest.raises(FrozenInstanceError):
        r.display_name = "B"  # type: ignore[misc]


def test_stored_object_equality() -> None:
    a = StoredObject(display_name="A", payload=1)
    b = StoredObject(display_name="A", payload=1)
    assert a == b
