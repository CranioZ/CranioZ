"""Tests for ImportObjectHandler compensation."""

import logging
from datetime import UTC, datetime
from unittest.mock import Mock

import pytest

from cranioz.application.importing.contracts import ImportMetadata, ObjectId
from cranioz.application.scene.commands.scene_commands import ImportObjectCommand
from cranioz.application.scene.handlers.scene_handlers import ImportObjectHandler
from cranioz.domain.scene.domain_object_store import (
    DomainObjectStore,
    ObjectAlreadyExists,
)
from cranioz.domain.scene.object_classification import ObjectClassification
from cranioz.domain.scene.scene import ObjectAlreadyInScene, Scene


def _metadata() -> ImportMetadata:
    return ImportMetadata(
        source_name="a.stl",
        source_format="stl",
        source_reference="a.stl",
        imported_at=datetime.now(UTC),
    )


def _command(**overrides: object) -> ImportObjectCommand:
    base: dict[str, object] = {
        "scene_id": "scene.default",
        "object_id": ObjectId("scans.arches.abc"),
        "display_name": "Arch 1",
        "payload": object(),
        "classification": ObjectClassification(category="scans", subcategory="arches"),
        "import_metadata": _metadata(),
    }
    base.update(overrides)
    return ImportObjectCommand.new(**base)  # type: ignore[arg-type]


def test_success_adds_to_store_and_scene() -> None:
    store = DomainObjectStore()
    scene = Scene()
    handler = ImportObjectHandler(scene, store)
    handler.handle(_command())
    assert store.contains("scans.arches.abc")
    assert scene.contains("scans.arches.abc")


def test_success_preserves_import_metadata() -> None:
    store = DomainObjectStore()
    scene = Scene()
    handler = ImportObjectHandler(scene, store)
    handler.handle(_command())
    record = store.get_record("scans.arches.abc")
    assert record.import_metadata is not None
    assert record.import_metadata.source_reference == "a.stl"
    assert record.import_metadata.source_name == "a.stl"
    assert record.import_metadata.source_format == "stl"


def test_success_logs_the_committed_object(
    caplog: pytest.LogCaptureFixture,
) -> None:
    store = DomainObjectStore()
    scene = Scene()
    handler = ImportObjectHandler(scene, store)

    with caplog.at_level(logging.INFO, logger="cranioz.application.scene.handlers.scene_handlers"):
        handler.handle(_command())

    assert any(
        "Imported object committed: scene_id=scene.default "
        "object_id=scans.arches.abc" in record.getMessage()
        for record in caplog.records
    )


def test_scene_failure_compensates_store() -> None:
    store = DomainObjectStore()
    scene = Mock(spec=Scene)
    scene.add_object.side_effect = ObjectAlreadyInScene("dup")
    handler = ImportObjectHandler(scene, store)
    with pytest.raises(ObjectAlreadyInScene):
        handler.handle(_command())
    assert not store.contains("scans.arches.abc")


def test_store_failure_does_not_touch_scene() -> None:
    store = DomainObjectStore()
    store.add("scans.arches.abc", object())
    scene = Mock(spec=Scene)
    handler = ImportObjectHandler(scene, store)
    with pytest.raises(ObjectAlreadyExists):
        handler.handle(_command())
    scene.add_object.assert_not_called()


def test_command_is_not_reversible() -> None:
    assert _command().is_reversible is False


def test_success_preserves_tags() -> None:
    store = DomainObjectStore()
    scene = Scene()
    cmd = _command(tags=("arch", "scan"))
    handler = ImportObjectHandler(scene, store)
    handler.handle(cmd)
    record = store.get_record("scans.arches.abc")
    assert record.tags == ("arch", "scan")


def test_success_defaults_tags_to_empty() -> None:
    store = DomainObjectStore()
    scene = Scene()
    handler = ImportObjectHandler(scene, store)
    handler.handle(_command())
    record = store.get_record("scans.arches.abc")
    assert record.tags == ()
