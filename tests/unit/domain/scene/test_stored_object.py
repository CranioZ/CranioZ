"""Tests for StoredObject."""

from dataclasses import FrozenInstanceError
from datetime import UTC, datetime

import pytest

from cranioz.application.importing.contracts import ImportMetadata
from cranioz.domain.scene.domain_object_store import (
    DomainObjectStore,
    StoredObject,
)
from cranioz.domain.scene.object_classification import ObjectClassification


def _metadata() -> ImportMetadata:
    return ImportMetadata(
        source_name="arch.stl",
        source_format="stl",
        source_reference="arch.stl",
        imported_at=datetime(2026, 12, 7, tzinfo=UTC),
    )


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


def test_stored_object_display_defaults() -> None:
    r = StoredObject(display_name="A", payload=1)
    assert r.visible is True
    assert r.color is None
    assert r.manipulation_locked is False
    assert r.opacity == 1.0
    assert r.tags == ()
    assert r.import_metadata is None


def test_stored_object_carries_display_properties() -> None:
    r = StoredObject(
        display_name="A",
        payload=1,
        visible=False,
        color="#FF0000FF",
        manipulation_locked=True,
        opacity=0.5,
        tags=("a", "b"),
    )
    assert r.visible is False
    assert r.color == "#FF0000FF"
    assert r.manipulation_locked is True
    assert r.opacity == 0.5
    assert r.tags == ("a", "b")


def test_stored_object_equality_includes_display_properties() -> None:
    a = StoredObject(display_name="A", payload=1, visible=False)
    b = StoredObject(display_name="A", payload=1, visible=True)
    assert a != b


def test_stored_object_equality_includes_provenance() -> None:
    meta = _metadata()
    a = StoredObject(display_name="A", payload=1, import_metadata=meta)
    b = StoredObject(display_name="A", payload=1, import_metadata=meta)
    assert a == b

    c = StoredObject(display_name="A", payload=1)
    assert a != c


def test_stored_object_carries_provenance() -> None:
    meta = _metadata()
    r = StoredObject(display_name="A", payload=1, import_metadata=meta)
    assert r.import_metadata is meta
    assert r.import_metadata.source_reference == "arch.stl"


def test_stored_object_display_fields_are_immutable() -> None:
    r = StoredObject(display_name="A", payload=1)
    with pytest.raises(FrozenInstanceError):
        r.visible = False  # type: ignore[misc]


def test_update_record_rejects_import_metadata() -> None:
    store = DomainObjectStore()
    store.add("obj.1", object(), display_name="Object 1")
    with pytest.raises(ValueError, match="cannot update fields"):
        store.update_record("obj.1", import_metadata=_metadata())
