"""Tests for DomainObjectStore."""

import pytest

from cranioz.domain.material.assignment import MaterialAssignment
from cranioz.domain.scene.domain_object_store import (
    DomainObjectStore,
    ObjectAlreadyExists,
    ObjectNotFound,
)
from cranioz.domain.scene.object_classification import ObjectClassification


def test_add_and_get() -> None:
    store = DomainObjectStore()
    obj = object()
    store.add("o-1", obj)
    assert store.get("o-1") is obj


def test_add_duplicate_raises() -> None:
    store = DomainObjectStore()
    store.add("o-1", object())
    with pytest.raises(ObjectAlreadyExists):
        store.add("o-1", object())


def test_get_unknown_raises() -> None:
    store = DomainObjectStore()
    with pytest.raises(ObjectNotFound):
        store.get("unknown")


def test_remove() -> None:
    store = DomainObjectStore()
    store.add("o-1", object())
    store.remove("o-1")
    assert not store.contains("o-1")


def test_remove_unknown_raises() -> None:
    store = DomainObjectStore()
    with pytest.raises(ObjectNotFound):
        store.remove("unknown")


def test_add_with_display_name_and_classification() -> None:
    store = DomainObjectStore()
    c = ObjectClassification(category="scans", subcategory="arches")
    store.add("o-1", object(), display_name="Arch 1", classification=c)
    record = store.get_record("o-1")
    assert record.display_name == "Arch 1"
    assert record.classification == c


def test_add_without_display_name_falls_back_to_id() -> None:
    store = DomainObjectStore()
    store.add("o-1", object())
    assert store.get_record("o-1").display_name == "o-1"


def test_get_returns_payload_not_record() -> None:
    store = DomainObjectStore()
    payload = object()
    store.add("o-1", payload, display_name="X")
    assert store.get("o-1") is payload


def test_get_record_unknown_raises() -> None:
    store = DomainObjectStore()
    with pytest.raises(ObjectNotFound):
        store.get_record("unknown")


def test_get_record_is_stored_object() -> None:
    store = DomainObjectStore()
    store.add("o-1", object(), display_name="X")
    record = store.get_record("o-1")
    assert record.display_name == "X"
    assert record.classification is None


def test_add_duplicate_still_raises_with_kwargs() -> None:
    store = DomainObjectStore()
    store.add("o-1", object(), display_name="A")
    with pytest.raises(ObjectAlreadyExists):
        store.add("o-1", object(), display_name="B")


def test_add_persists_display_properties() -> None:
    store = DomainObjectStore()
    store.add(
        "o-1",
        object(),
        visible=False,
        color="#FF0000FF",
        manipulation_locked=True,
        opacity=0.5,
        tags=("a", "b"),
    )
    r = store.get_record("o-1")
    assert r.visible is False
    assert r.color == "#FF0000FF"
    assert r.manipulation_locked is True
    assert r.opacity == 0.5
    assert r.tags == ("a", "b")


def test_add_without_display_properties_uses_defaults() -> None:
    store = DomainObjectStore()
    store.add("o-1", object())
    r = store.get_record("o-1")
    assert r.visible is True
    assert r.color is None
    assert r.manipulation_locked is False
    assert r.opacity == 1.0
    assert r.tags == ()


def test_update_record_replaces_and_returns() -> None:
    store = DomainObjectStore()
    store.add("o-1", object(), display_name="A")
    updated = store.update_record("o-1", visible=False, tags=("x",))
    assert updated.visible is False
    assert updated.tags == ("x",)
    assert store.get_record("o-1") is updated


def test_update_record_unknown_field_raises() -> None:
    store = DomainObjectStore()
    store.add("o-1", object())
    with pytest.raises(ValueError):
        store.update_record("o-1", unknown_field=True)


def test_update_record_unknown_id_raises() -> None:
    store = DomainObjectStore()
    with pytest.raises(ObjectNotFound):
        store.update_record("missing", visible=False)


def test_material_assignment_roundtrip_and_reference_queries() -> None:
    store = DomainObjectStore()
    store.add("o-1", object())

    store.set_material_assignment("o-1", "material.bone", 2)

    assert store.get_record("o-1").material_id == "material.bone"
    assert store.get_record("o-1").material_version == 2
    assert store.references_material("material.bone")
    assert store.material_reference_ids("material.bone") == ("o-1",)
    assert store.material_assignments() == (
        MaterialAssignment("o-1", "material.bone", material_version=2),
    )
    assert store.material_assignment_revision == 1


def test_pending_material_assignment_attaches_when_object_is_added() -> None:
    store = DomainObjectStore()
    store.replace_material_assignments(
        (MaterialAssignment("o-1", "material.bone", material_version=2),)
    )

    assert store.references_material("material.bone")
    assert store.material_assignment_revision == 0

    store.add("o-1", object())

    assert store.get_record("o-1").material_id == "material.bone"
    assert store.get_record("o-1").material_version == 2
    assert store.material_assignment_revision == 0
    assert store.material_reference_ids("material.bone") == ("o-1",)
