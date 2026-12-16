"""Tests for the application import contracts."""

from dataclasses import FrozenInstanceError
from datetime import UTC, datetime

import pytest

from cranioz.application.importing.contracts import (
    GeometricType,
    ImportContext,
    ImportedObject,
    ImportMetadata,
    ImportOptions,
    ImportOrigin,
    ImportRequest,
    ImportResult,
    ImportSource,
    ImportWarning,
    ObjectClassification,
    SourceStructure,
)


def _metadata() -> ImportMetadata:
    return ImportMetadata(
        source_name="a.stl",
        source_format="stl",
        source_reference="a.stl",
        imported_at=datetime.now(UTC),
    )


def test_geometric_type_values() -> None:
    assert GeometricType.MESH.value == "mesh"
    assert GeometricType.SCALAR_VOLUME.value == "scalar_volume"


def test_import_origin_from_file() -> None:
    assert ImportOrigin.FROM_FILE.value == "from_file"


def test_source_structure_values() -> None:
    assert {m.value for m in SourceStructure} == {
        "file",
        "files",
        "directory",
        "compound",
    }


def test_import_context_is_frozen() -> None:
    ctx = ImportContext(project_id="p", category="scans", subcategory="arches")
    with pytest.raises(FrozenInstanceError):
        ctx.category = "x"  # type: ignore[misc]


def test_import_request_is_frozen() -> None:
    req = ImportRequest(
        context=ImportContext(project_id="p", category="c", subcategory="s"),
        source=ImportSource(origin=ImportOrigin.FROM_FILE, structure=SourceStructure.FILE),
        options=ImportOptions(),
    )
    with pytest.raises(FrozenInstanceError):
        req.options = ImportOptions()  # type: ignore[misc]


def test_import_result_carries_classification_and_metadata() -> None:
    metadata = _metadata()
    imported_object = ImportedObject(
        object_id="scans.arches.abc",
        geometric_type=GeometricType.MESH,
        classification=ObjectClassification(category="scans", subcategory="arches"),
        metadata=metadata,
    )
    result = ImportResult(
        imported_objects=(imported_object,),
    )
    assert result.imported_objects[0].geometric_type is GeometricType.MESH
    assert result.warnings == ()


def test_import_warning_requires_code_and_message() -> None:
    w = ImportWarning(code="x", message="m")
    assert w.code == "x"


def test_metadata_source_hash_optional() -> None:
    m = _metadata()
    assert m.source_hash is None
    assert m.units is None


def test_source_paths_default_empty() -> None:
    s = ImportSource(origin=ImportOrigin.FROM_FILE, structure=SourceStructure.FILE)
    assert s.paths == ()


def test_import_options_is_empty() -> None:
    assert ImportOptions() == ImportOptions()
