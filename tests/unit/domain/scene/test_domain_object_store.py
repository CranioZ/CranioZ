"""Tests for DomainObjectStore."""

import pytest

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
