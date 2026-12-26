"""Tests for InMemoryConfigurationStore."""

from __future__ import annotations

import pytest

from cranioz.application.configuration.ports import ConfigurationDocument
from cranioz.infrastructure.configuration.in_memory_store import InMemoryConfigurationStore


def _document(
    owner_id: str = "cranioz.core", values: dict[str, object] | None = None
) -> ConfigurationDocument:
    return ConfigurationDocument(
        owner_id=owner_id,
        schema_version=1,
        values=values if values is not None else {"appearance.theme_mode": "dark"},
    )


def test_missing_owner_returns_none() -> None:
    store = InMemoryConfigurationStore()
    assert store.load("cranioz.core") is None


def test_save_and_load_round_trip() -> None:
    store = InMemoryConfigurationStore()
    store.save(_document())

    loaded = store.load("cranioz.core")
    assert loaded is not None
    assert loaded.owner_id == "cranioz.core"
    assert loaded.schema_version == 1
    assert loaded.values == {"appearance.theme_mode": "dark"}


def test_owners_are_isolated() -> None:
    store = InMemoryConfigurationStore()
    store.save(_document("core", {"a": 1}))
    store.save(_document("professional", {"b": 2}))

    assert store.load("core") == _document("core", {"a": 1})
    assert store.load("professional") == _document("professional", {"b": 2})


def test_save_and_load_use_defensive_copies() -> None:
    store = InMemoryConfigurationStore()
    document = _document(values={"nested": ["a"]})
    store.save(document)

    first = store.load("cranioz.core")
    assert first is not None
    first_values = dict(first.values)
    first_values["nested"].append("b")
    second = store.load("cranioz.core")
    assert second is not None
    assert second.values["nested"] == ["a"]


def test_delete_removes_document_and_missing_delete_is_noop() -> None:
    store = InMemoryConfigurationStore()
    store.save(_document())

    store.delete("cranioz.core")
    store.delete("cranioz.core")
    assert store.load("cranioz.core") is None


def test_save_rejects_non_document() -> None:
    store = InMemoryConfigurationStore()
    with pytest.raises(TypeError, match="ConfigurationDocument"):
        store.save("not a document")  # type: ignore[arg-type]
